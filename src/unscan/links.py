"""Parse user-supplied links and stream supported documents into temporary files."""

from __future__ import annotations

import http.client
from collections.abc import Callable
from dataclasses import dataclass, field
from email.message import Message
from io import BufferedReader, RawIOBase
from pathlib import Path
from socket import socket
from tempfile import NamedTemporaryFile
from threading import Event
from time import monotonic
from typing import IO
from urllib.error import HTTPError
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit
from urllib.request import (
    HTTPHandler,
    HTTPRedirectHandler,
    HTTPSHandler,
    Request,
    build_opener,
)

from . import __version__
from .convert import ConversionCancelled, ConversionError
from .link_addresses import connect_public, is_consent, is_non_public, non_public_error
from .link_addresses import request_url as _request_url
from .tls import tls_context

USER_AGENT = f"UNscan/{__version__} (+https://steigner.github.io/UNscan/)"
_ACCEPT = "text/html, application/xhtml+xml, application/pdf, image/*, */*;q=0.8"
_DOCUMENT_LIMIT = 200 * 1024 * 1024
_HTML_LIMIT = 20 * 1024 * 1024
_CHUNK = 64 * 1024
_HTML_TYPES = {"text/html", "application/xhtml+xml"}
_REDIRECTS = {301, 302, 303, 307, 308}
_REFUSALS = {401, 403, 429, 451}
_MAX_REDIRECTS = 10
_SOCKET_TIMEOUT = 2
_CONNECT_TIMEOUT = 30
_INACTIVITY_LIMIT = 30
_DOCUMENT_SECONDS = 10 * 60
_PAGE_SECONDS = 2 * 60
PICTURE_LIMIT = 10 * 1024 * 1024
_PICTURE_KINDS = {"PNG", "JPEG", "GIF", "WEBP"}
_DOCUMENT_SUFFIXES = (".pdf", ".png", ".jpg", ".jpeg", ".gif", ".webp")


@dataclass(frozen=True)
class Fetched:
    """A downloaded input with a byte-verified type and its response metadata."""

    path: Path
    kind: str
    final_url: str
    content_type: str
    charset: str | None = None
    allow_private: bool = False
    whole_page: bool = False  # captured in the browser: keep it all


@dataclass
class PictureBudget:
    """Remaining image payload bytes and decoded pixels for a single page."""

    remaining: int = 60 * 1024 * 1024
    remaining_pixels: int = 150_000_000


@dataclass
class _Transfer:
    """Cancellation, deadline and address permission shared across redirect hops."""

    cancel: Event | None
    started: float = field(default_factory=monotonic)
    seconds: float = _PAGE_SECONDS
    allow_private: bool = False

    def check(self) -> None:
        """Stop a cancelled transfer or one past its overall deadline."""
        _check_cancel(self.cancel)
        if monotonic() - self.started >= self.seconds:
            raise TimeoutError("Download exceeded its time limit.")


def is_web_url(url: str) -> bool:
    """Check that the URL has an HTTP(S) scheme, host and valid port."""
    try:
        parts = urlsplit(url)
        return (
            parts.scheme in {"http", "https"}
            and bool(parts.hostname)
            and parts.username is None
            and parts.port != 0
        )
    except ValueError:
        return False


def parse_links(text: str) -> list[str]:
    """Take HTTP(S) addresses from whitespace-separated text, trimming common wrappers."""
    urls: list[str] = []
    for token in text.split():
        url = token.lstrip("\"'(").rstrip(".,;)\"'")
        if url.startswith("<") and url.endswith(">"):
            url = url[1:-1]
        else:
            url = token.lstrip("<\"'(").rstrip(">.,;\"'")
            while url.endswith(")") and url.count(")") > url.count("("):
                url = url[:-1].rstrip(">.,;\"'")
        if is_web_url(url):
            urls.append(url)
    return urls


def rewrite_share_link(url: str) -> str:
    """Turn a known file-viewer link into its download address."""
    parts = urlsplit(url)
    host = parts.hostname
    path = parts.path
    query = parse_qsl(parts.query, keep_blank_values=True)
    if host in {"www.dropbox.com", "dropbox.com"}:
        fields = [(name, value) for name, value in query if name != "dl"] + [("dl", "1")]
        return urlunsplit(parts._replace(query=urlencode(fields)))
    # Only a PDF or a picture: the raw copy of a README or of code is plain text, which UNscan
    # cannot read, while its page on GitHub is a web page it can.
    if host == "github.com" and path.lower().endswith(_DOCUMENT_SUFFIXES):
        segments = path.split("/", 4)
        if len(segments) == 5 and segments[3] == "blob" and segments[4]:
            return f"https://raw.githubusercontent.com/{segments[1]}/{segments[2]}/{segments[4]}"
    if host == "drive.google.com":
        fields = dict(query)
        file_id = _drive_id(path, fields)
        if file_id:
            download = {"export": "download", "id": file_id}
            if "resourcekey" in fields:
                download["resourcekey"] = fields["resourcekey"]
            return "https://drive.google.com/uc?" + urlencode(download)
    if host == "commons.wikimedia.org" and path.startswith("/wiki/File:"):
        return "https://commons.wikimedia.org/wiki/Special:FilePath/" + path.removeprefix(
            "/wiki/File:"
        )
    return url


def _drive_id(path: str, query: dict[str, str]) -> str:
    if path == "/open":
        return query.get("id", "")
    segments = path.split("/")
    if len(segments) >= 5 and segments[1:3] == ["file", "d"] and segments[4] == "view":
        return segments[3]
    return ""


def _binary_kind(head: bytes) -> str:
    for signature, kind in (
        (b"%PDF-", "PDF"),
        (b"\x89PNG\r\n\x1a\n", "PNG"),
        (b"\xff\xd8\xff", "JPEG"),
        (b"GIF87a", "GIF"),
        (b"GIF89a", "GIF"),
    ):
        if head.startswith(signature):
            return kind
    if head.startswith(b"RIFF") and head[8:12] == b"WEBP":
        return "WEBP"
    return ""


def _kind(head: bytes, mime: str) -> str:
    if kind := _binary_kind(head):
        return kind
    encoding = "utf-16" if head.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    if mime in _HTML_TYPES or head.decode(encoding, "replace").lstrip().lower().startswith(
        ("<!doctype html", "<html")
    ):
        return "HTML"
    raise ConversionError("error.link_unsupported", f"Received {mime}.")


def _check_cancel(cancel: Event | None) -> None:
    if cancel is not None and cancel.is_set():
        raise ConversionCancelled


class _SocketReader(RawIOBase):
    """Retry at the socket before a timeout can invalidate HTTP's buffered reader."""

    def __init__(self, sock: socket, transfer: _Transfer) -> None:
        """Hold the socket open while HTTPResponse reads it."""
        super().__init__()
        self._sock = sock
        self._transfer = transfer
        # HTTPConnection may close its end as soon as it hands off the response.
        self._keepalive = sock.makefile("rb", buffering=0)

    def makefile(self, mode: str) -> BufferedReader:
        """Supply the binary stream requested by HTTPResponse."""
        return BufferedReader(self)

    def readable(self) -> bool:
        """Report that the stream supports reading."""
        return True

    def readinto(self, buffer: memoryview) -> int:
        """Read available bytes, checking for cancellation between socket reads."""
        started = monotonic()
        while True:
            self._transfer.check()
            try:
                return self._sock.recv_into(buffer)
            except TimeoutError:
                if monotonic() - started >= _INACTIVITY_LIMIT:
                    raise TimeoutError("Download stopped sending data.") from None

    def close(self) -> None:
        """Release the socket when HTTPResponse closes the stream."""
        self._keepalive.close()
        super().close()


class _ShortReads:
    """Connect with the normal timeout, then read through ``_SocketReader`` in short waits.

    Mixed into urllib's connection classes, so the system or environment proxy still applies.
    """

    sock: socket
    transfer: _Transfer

    def connect(self) -> None:
        """Connect (through a proxy tunnel if one is set), then wake up often to see a cancel."""
        super().connect()  # type: ignore[misc]
        self.sock.settimeout(_SOCKET_TIMEOUT)

    def response_class(
        self, sock: socket, debuglevel: int = 0, method: str | None = None
    ) -> http.client.HTTPResponse:
        """Build the response on a reader that survives short socket timeouts."""
        return http.client.HTTPResponse(_SocketReader(sock, self.transfer), debuglevel, method)


class _HTTPConnection(_ShortReads, http.client.HTTPConnection):
    """Plain HTTP with short reads."""


class _HTTPSConnection(_ShortReads, http.client.HTTPSConnection):
    """HTTPS with short reads."""


class _HTTPHandler(HTTPHandler):
    """Open plain HTTP with short reads."""

    def __init__(self, transfer: _Transfer) -> None:
        """Remember the transfer the connections check."""
        super().__init__()
        self.transfer = transfer

    def http_open(self, req: Request) -> http.client.HTTPResponse:
        """Open the request on a short-read connection."""
        return self.do_open(_connection(_HTTPConnection, self.transfer, req), req)


class _HTTPSHandler(HTTPSHandler):
    """Open HTTPS with short reads and the app's certificates."""

    def __init__(self, transfer: _Transfer) -> None:
        """Remember the transfer the connections check."""
        super().__init__(context=tls_context())
        self.transfer = transfer

    def https_open(self, req: Request) -> http.client.HTTPResponse:
        """Open the request on a short-read connection."""
        connection = _connection(_HTTPSConnection, self.transfer, req)
        return self.do_open(connection, req, context=self._context)


def _connection(
    kind: type[_ShortReads], transfer: _Transfer, req: Request
) -> Callable[..., _ShortReads]:
    def build(*args: object, **kwargs: object) -> _ShortReads:
        connection = kind(*args, **kwargs)
        connection.transfer = transfer
        if not (transfer.allow_private or req.has_proxy() or req._tunnel_host):
            # Check the TCP peer before HTTPSConnection starts the TLS handshake.
            connection._create_connection = connect_public
        return connection

    return build


class _NoRedirects(HTTPRedirectHandler):
    """Return redirects to ``fetch``, which checks every hop itself."""

    def http_error_302(
        self, req: Request, fp: IO[bytes], code: int, msg: str, headers: Message
    ) -> IO[bytes]:
        """Return the response before urllib follows it."""
        return fp

    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302


def _open(url: str, transfer: _Transfer) -> http.client.HTTPResponse:
    """Send one GET without cookies or credentials; proxies come from the system as usual."""
    opener = build_opener(_NoRedirects(), _HTTPHandler(transfer), _HTTPSHandler(transfer))
    headers = {"User-Agent": USER_AGENT, "Accept": _ACCEPT, "Connection": "close"}
    transfer.check()
    return opener.open(Request(url, headers=headers), timeout=_CONNECT_TIMEOUT)


def _read(
    response: http.client.HTTPResponse,
    size: int,
    transfer: _Transfer,
    budget: PictureBudget | None,
) -> bytes:
    transfer.check()
    chunk = response.read1(size)
    if budget is not None:
        budget.remaining = max(0, budget.remaining - len(chunk))
    transfer.check()
    return chunk


def _sniff(
    response: http.client.HTTPResponse,
    mime: str,
    transfer: _Transfer,
    budget: PictureBudget | None,
) -> tuple[bytes, str]:
    head = bytearray()
    limit = min(1024, budget.remaining + 1, PICTURE_LIMIT + 1) if budget else 1024
    while len(head) < limit:
        chunk = _read(response, limit - len(head), transfer, budget)
        head.extend(chunk)
        if not chunk:
            break
        # Once the signature is known, there is no need to wait for the full head.
        if kind := _binary_kind(bytes(head)):
            return bytes(head), kind
    sample = bytes(head)
    return sample, _kind(sample, mime)


def _store(
    response: http.client.HTTPResponse,
    url: str,
    folder: Path,
    transfer: _Transfer,
    share_link: bool,
    budget: PictureBudget | None,
    consent_source: str | None = None,
) -> Fetched:
    transfer.check()
    headers = response.headers
    if headers.get("cf-mitigated", "").lower() == "challenge":
        raise ConversionError("error.link_failed", "The site returned a bot challenge.")
    content_type = headers.get("Content-Type", "application/octet-stream")
    mime = headers.get_content_type() if "Content-Type" in headers else content_type
    picture_limit = min(PICTURE_LIMIT, budget.remaining) if budget else 0
    head, kind = _sniff(response, mime, transfer, budget)
    if kind == "HTML":  # a PDF or picture may well have "gdpr" in its address
        _check_consent_redirect(consent_source, url)
    if share_link and kind == "HTML":
        raise ConversionError("error.link_unsupported", f"The download link returned {mime} HTML.")
    if budget is not None and kind not in _PICTURE_KINDS:
        raise ConversionError("error.link_unsupported", f"Received {kind} instead of a picture.")
    limit = _HTML_LIMIT if kind == "HTML" else _DOCUMENT_LIMIT
    if budget is not None:
        limit = picture_limit
    elif kind != "HTML":
        transfer.seconds = _DOCUMENT_SECONDS
    length = headers.get("Content-Length", "")
    # A chunked body ends by itself; a stray Content-Length next to it says nothing.
    sized = length.isascii() and length.isdecimal() and not response.chunked
    expected = int(length) if sized else None
    if expected is not None and expected > limit:
        raise ConversionError("error.link_too_big", f"Download exceeds {limit:,} bytes.")
    path = _save_body(response, folder, kind, transfer, budget, head, limit, expected)
    return Fetched(
        path, kind, url, content_type, headers.get_content_charset(), transfer.allow_private
    )


def _save_body(
    response: http.client.HTTPResponse,
    folder: Path,
    kind: str,
    transfer: _Transfer,
    budget: PictureBudget | None,
    head: bytes,
    limit: int,
    expected: int | None,
) -> Path:
    with NamedTemporaryFile(dir=folder, suffix=f".{kind.lower()}", delete=False) as output:
        path = Path(output.name)
    try:
        with path.open("wb") as output:
            total = 0
            chunk = head
            while chunk:
                total += len(chunk)
                if total > limit:
                    raise ConversionError(
                        "error.link_too_big", f"Download exceeds {limit:,} bytes."
                    )
                output.write(chunk)
                chunk = _read(response, min(_CHUNK, limit - total + 1), transfer, budget)
        if expected is not None and total != expected:
            raise ConversionError(
                "error.link_failed", "The response ended before the full download."
            )
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return path


def _check_destination(url: str, allow_private: bool) -> None:
    if not allow_private and is_non_public(url):
        raise non_public_error()


def _check_consent_redirect(source: str | None, target: str) -> None:
    if source is None or source == target:
        return

    if is_consent(target) and not is_consent(source):
        raise ConversionError("error.link_refused", "The website redirected to a consent page.")


def _response_error(status: int, reason: str) -> ConversionError:
    key = "error.link_refused" if status in _REFUSALS else "error.link_failed"
    return ConversionError(key, f"HTTP {status}: {reason}")


def fetch(
    url: str,
    folder: Path,
    cancel: Event | None = None,
    *,
    pictures: PictureBudget | None = None,
    allow_private: bool | None = None,
    original_url: str | None = None,
) -> Fetched:
    """Fetch an HTTP(S) link into an existing temporary directory.

    When a picture budget is supplied, use the actual image URL and accept only
    supported image bytes within its per-picture and remaining page limits.
    For a picture or a checked meta-refresh destination, pass the permission
    derived from the user's original link. For a meta refresh, also pass that
    original URL so the consent check uses the link the user chose.

    Raises:
        ConversionError: The address, response type, size or transfer is invalid.
        ConversionCancelled: The caller cancelled the transfer.
    """
    _check_cancel(cancel)
    if not is_web_url(url):
        raise ConversionError("error.link_invalid")
    target = url if pictures is not None else rewrite_share_link(url)
    consent_source = None if pictures is not None else original_url or url
    # Dropbox links with dl=1 are already download addresses.
    share_link = pictures is None and (
        target != url or urlsplit(url).hostname in {"dropbox.com", "www.dropbox.com"}
    )
    transfer = _Transfer(cancel)
    try:
        if allow_private is None:
            allow_private = pictures is None and is_non_public(url)
        transfer.allow_private = allow_private
        if pictures is not None or target != url:
            _check_destination(target, allow_private)
        for _ in range(_MAX_REDIRECTS + 1):
            target = _request_url(target)
            with _open(target, transfer) as response:
                if response.status not in _REDIRECTS:
                    if not 200 <= response.status < 300:
                        raise _response_error(response.status, response.reason)
                    return _store(
                        response, target, folder, transfer, share_link, pictures, consent_source
                    )
                location = response.headers.get("Location")
            if not location or not is_web_url(target := urljoin(target, location)):
                raise OSError("Redirect destination must be an HTTP(S) address.")
            transfer.check()
            _check_destination(target, allow_private)
        raise OSError("Too many redirects.")
    except HTTPError as exc:
        exc.close()  # the error page is never read: it is not sent on
        raise _response_error(exc.code, exc.reason) from exc
    except (OSError, ValueError, http.client.HTTPException) as exc:
        raise ConversionError("error.link_failed", str(exc)) from exc
