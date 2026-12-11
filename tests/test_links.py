"""Verify link parsing and downloads with a loopback HTTP server."""

import socket
import threading
import time
from collections.abc import Iterator
from functools import partial
from http.client import HTTPResponse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

from unscan import link_addresses, links
from unscan.convert import ConversionCancelled, ConversionError, convert_html

PROXIED = "http://proxied.invalid"
CONSENT = "http://consent.google.com"


def _chunked_response(handler: BaseHTTPRequestHandler) -> None:
    body = b"%PDF-1.7\n" + b"x" * 50
    # The Content-Length is wrong on purpose: the chunks decide.
    head = b"HTTP/1.1 200 OK\r\nContent-Type: application/pdf\r\nContent-Length: 10\r\n"
    chunk = f"{len(body):x}\r\n".encode() + body + b"\r\n0\r\n\r\n"
    handler.wfile.write(head + b"Transfer-Encoding: chunked\r\n\r\n" + chunk)


@pytest.fixture
def server() -> Iterator[str]:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            # A request sent through a proxy names the whole address; this server is that proxy.
            self.path = self.path.removeprefix(PROXIED).removeprefix(CONSENT)
            loopback = f"http://127.0.0.1:{self.server.server_port}"
            streams = {"/drip": self._slow_body, "/pause": self._slow_body}
            streams["/chunked"] = partial(_chunked_response, self)
            if self.path in streams:
                streams[self.path]()
                return
            if self.path.startswith("/redirect"):
                self.send_response(302)
                target = {
                    "/redirect-wrong": "ftp://127.0.0.1/image",
                    "/redirect-loop": "/redirect-loop",
                    "/redirect-private": loopback + "/valid-picture",
                    "/redirect-wall": "/nastaveni-Souhlasu",
                    "/redirect-cookie-consent": "/nastaveni-Souhlasu",
                    "/redirect-host-wall": CONSENT + "/page",
                    "/redirect-recipe": "/recipes/chocolate-chip-cookies/",
                    "/redirect-policy-pdf": "/files/GDPR-policy.pdf",
                }.get(self.path, "/image")
                self.send_header("Location", target)
                self.end_headers()
                return
            with BytesIO() as picture:
                Image.new("RGB", (50, 50), "red").save(picture, "PNG")
                png = picture.getvalue()
            responses = {
                "/pdf": (200, "text/html", b"%PDF-1.7\nFake PDF"),
                "/image": (200, "application/octet-stream", b"\x89PNG\r\n\x1a\n" + b"x" * 100),
                "/page": (200, "text/html; charset=windows-1252", b"<p>Caf\xe9</p>"),
                "/sniff": (200, "text/plain", b"\xef\xbb\xbf  <!DOCTYPE HTML><p>Hi</p>"),
                "/other": (200, "text/plain", b"not a document"),
                "/nastaveni-Souhlasu": (200, "text/html", b"<p>Consent settings</p>"),
                "/recipes/chocolate-chip-cookies/": (200, "text/html", b"<p>Recipe</p>"),
                "/files/GDPR-policy.pdf": (200, "application/pdf", b"%PDF-1.7\nFake PDF"),
                **{
                    f"/refused/{status}": (status, "text/html", b"Private body")
                    for status in (401, 403, 429, 451)
                },
                "/%C5%BDlu%C5%A5/%E7%8C%AB%20x?x=%E7%8C%AB%2F": (200, "image/png", png),
                "/valid-picture": (200, "text/plain", png),
                "/picture-page": (
                    200,
                    "text/html",
                    b'<main><img src="valid-picture"><img src="image"><img src="other"></main>',
                ),
                "/public-picture-page": (
                    200,
                    "text/html",
                    (
                        f'<main><p>Article</p><img src="{loopback}/valid-picture">'
                        '<img src="/redirect-private"></main>'
                    ).encode("ascii"),
                ),
            }
            status, mime, body = responses.get(self.path, (404, "text/plain", b"Private body"))
            assert self.headers["User-Agent"] == links.USER_AGENT
            for name in ("Cookie", "Authorization", "Proxy-Authorization", "Referer"):
                assert self.headers.get(name) is None
            self.send_response(status)
            self.send_header("Content-Type", mime)
            if self.path != "/image":
                self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _slow_body(self) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "application/pdf")
            self.end_headers()
            try:
                if self.path == "/pause":
                    self.wfile.write(b"%P")
                    time.sleep(0.2)
                    self.wfile.write(b"DF-1.7")
                else:
                    for _ in range(30):
                        self.wfile.write(b"x")
                        time.sleep(0.12)
            except OSError:
                pass  # The client may have cancelled while the server was asleep.

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as httpd:
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{httpd.server_port}"
        finally:
            httpd.shutdown()
            thread.join()


@pytest.fixture
def public_via_proxy(server: str, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    monkeypatch.setenv("HTTP_PROXY", server)
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setattr(
        link_addresses,
        "getaddrinfo",
        lambda *args, **kwargs: [(socket.AF_INET, socket.SOCK_STREAM, 0, "", ("8.8.8.8", 0))],
    )
    requests = []
    open_request = links._open

    def record_request(url: str, transfer: links._Transfer) -> HTTPResponse:
        requests.append(url)
        return open_request(url, transfer)

    monkeypatch.setattr(links, "_open", record_request)
    return requests


@pytest.mark.parametrize(
    "host",
    [
        "localhost.",
        "app.localhost",
        "%31%32%37.0.0.1%3A80",
        "0.0.0.0",
        "192.168.10.1",
        "169.254.1.1",
        "100.64.10.1",
        "240.0.0.1",
        "224.0.0.1",
        "[::1]",
        "[fc00::1]",
        "[::ffff:127.0.0.1]",
        "[ff02::1]",
    ],
)
def test_non_public_addresses(host: str) -> None:
    assert link_addresses.is_non_public(f"http://{host}/")


def test_a_hostname_with_mixed_dns_answers_is_non_public(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        link_addresses,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("8.8.8.8", 0)),
            (socket.AF_INET6, socket.SOCK_STREAM, 0, "", ("::1", 0, 0, 0)),
        ],
    )
    assert link_addresses.is_non_public(PROXIED)


def test_parse_links() -> None:
    text = (
        ' <https://example.test/a>, "http://intranet/report.pdf";\n'
        "(https://example.test/a_(b))\tftp://a.test broken https:///path http://bad:port "
        "http://[::1]:8000/"
    )
    assert links.parse_links(text) == [
        "https://example.test/a",
        "http://intranet/report.pdf",
        "https://example.test/a_(b)",
        "http://[::1]:8000/",
    ]


def test_angle_wrapped_links_keep_trailing_punctuation() -> None:
    assert links.parse_links(
        '(<https://example.test/Žluť.,;)>), "<https://example.test/a.>"; https://example.test/b.,;)'
    ) == ["https://example.test/Žluť.,;)", "https://example.test/a.", "https://example.test/b"]


@pytest.mark.parametrize(
    ("before", "after"),
    [
        (
            "https://www.dropbox.com/scl/fi/a/p.pdf?rlkey=x&dl=0&other=2",
            "https://www.dropbox.com/scl/fi/a/p.pdf?rlkey=x&other=2&dl=1",
        ),
        (
            "https://github.com/user/repo/blob/main/dir/p.pdf?x=1",
            "https://raw.githubusercontent.com/user/repo/main/dir/p.pdf",
        ),
        (
            "https://drive.google.com/file/d/abc/view?usp=sharing",
            "https://drive.google.com/uc?export=download&id=abc",
        ),
        (
            "https://drive.google.com/open?x=1&id=abc",
            "https://drive.google.com/uc?export=download&id=abc",
        ),
        (
            "https://drive.google.com/file/d/abc/view?usp=sharing&resourcekey=0-a%2Bb",
            "https://drive.google.com/uc?export=download&id=abc&resourcekey=0-a%2Bb",
        ),
        (
            "https://drive.google.com/open?resourcekey=0-a%2Bb&id=abc",
            "https://drive.google.com/uc?export=download&id=abc&resourcekey=0-a%2Bb",
        ),
        (
            "https://commons.wikimedia.org/wiki/File:My%20Photo.jpg",
            "https://commons.wikimedia.org/wiki/Special:FilePath/My%20Photo.jpg",
        ),
        # A README or code stays the GitHub page: its raw copy is plain text.
        (
            "https://github.com/user/repo/blob/main/README.md",
            "https://github.com/user/repo/blob/main/README.md",
        ),
        ("https://imgur.com/a/abc", "https://imgur.com/a/abc"),
        ("https://onedrive.live.com/?id=abc", "https://onedrive.live.com/?id=abc"),
    ],
)
def test_share_link_rewrites(before: str, after: str) -> None:
    assert links.rewrite_share_link(before) == after


@pytest.mark.parametrize(
    ("route", "kind", "final"),
    [
        ("/pdf", "PDF", "/pdf"),
        ("/image", "PNG", "/image"),
        ("/redirect", "PNG", "/image"),
        ("/page", "HTML", "/page"),
        ("/sniff", "HTML", "/sniff"),
    ],
)
def test_fetch(server: str, tmp_path: Path, route: str, kind: str, final: str) -> None:
    item = links.fetch(server + route, tmp_path)
    assert item.kind == kind and item.final_url == server + final
    assert item.path.is_file() and item.path.suffix == f".{kind.lower()}"
    if route == "/page":
        assert item.charset == "windows-1252" and "Café" in item.path.read_text(item.charset)


def test_unicode_url_is_encoded_only_for_the_request(server: str, tmp_path: Path) -> None:
    url = f"{server}/Žluť/猫%20x?x=猫%2F"
    assert links.parse_links(url) == [url]
    assert links.fetch(url, tmp_path).kind == "PNG"
    assert links._request_url("https://例子:8443/猫") == "https://xn--fsqu00a:8443/%E7%8C%AB"
    assert links._request_url("https://EXAMPLE.test/%2f") == "https://EXAMPLE.test/%2f"


def test_page_downloads_image_bytes_without_ambient_credentials(
    server: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    netrc = tmp_path / "netrc"
    netrc.write_text("machine 127.0.0.1 login fake password fake\n", encoding="utf-8")
    monkeypatch.setenv("NETRC", str(netrc))
    page = links.fetch(server + "/picture-page", tmp_path)
    assert page.allow_private
    document = convert_html(page, None, None)
    assert [picture.image.pil_image.size for picture in document.pictures] == [(50, 50)]
    assert set(tmp_path.iterdir()) == {netrc, page.path}


def test_public_redirect_cannot_reach_loopback(tmp_path: Path, public_via_proxy: list[str]) -> None:
    with pytest.raises(ConversionError, match="non-public address") as failure:
        links.fetch(PROXIED + "/redirect-private", tmp_path)
    assert failure.value.text_key == "error.link_failed"
    assert public_via_proxy == [PROXIED + "/redirect-private"]
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("scheme", ["http", "https"])
def test_direct_connection_checks_peer_after_dns_precheck(
    scheme: str, server: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("NO_PROXY", "*")
    monkeypatch.setattr(links, "is_non_public", lambda url: False)
    resolve = socket.getaddrinfo

    def loopback(host: str, port: int, *args: int, **kwargs: int) -> list:
        assert host == "proxied.invalid"
        return resolve("127.0.0.1", port, *args, **kwargs)

    monkeypatch.setattr(socket, "getaddrinfo", loopback)
    port = server.rsplit(":", 1)[1]
    with pytest.raises(ConversionError, match="non-public address") as failure:
        links.fetch(f"{scheme}://proxied.invalid:{port}/valid-picture", tmp_path)
    assert failure.value.text_key == "error.link_failed"
    assert not list(tmp_path.iterdir())


def test_public_page_skips_loopback_pictures_and_picture_redirects(
    tmp_path: Path, public_via_proxy: list[str]
) -> None:
    page = links.fetch(PROXIED + "/public-picture-page", tmp_path)
    assert not page.allow_private
    document = convert_html(page, None, None)
    assert "Article" in document.export_to_markdown()
    assert not document.pictures
    assert public_via_proxy == [PROXIED + "/public-picture-page", PROXIED + "/redirect-private"]
    assert list(tmp_path.iterdir()) == [page.path]


def test_picture_download_honors_both_byte_limits(
    server: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    url = server + "/valid-picture"
    item = links.fetch(url, tmp_path, pictures=links.PictureBudget(), allow_private=True)
    size = item.path.stat().st_size
    item.path.unlink()
    budget = links.PictureBudget(2 * size - 1)
    links.fetch(url, tmp_path, pictures=budget, allow_private=True).path.unlink()
    assert budget.remaining == size - 1
    with pytest.raises(ConversionError, match="Download exceeds"):
        links.fetch(url, tmp_path, pictures=budget, allow_private=True)
    monkeypatch.setattr(links, "PICTURE_LIMIT", size - 1)
    with pytest.raises(ConversionError, match="Download exceeds"):
        links.fetch(url, tmp_path, pictures=links.PictureBudget(size * 2), allow_private=True)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    ("route", "key"),
    [
        ("/missing", "error.link_failed"),
        ("/redirect-wrong", "error.link_failed"),
        ("/redirect-loop", "error.link_failed"),
        ("/other", "error.link_unsupported"),
    ],
)
def test_invalid_responses(server: str, tmp_path: Path, route: str, key: str) -> None:
    with pytest.raises(ConversionError) as failure:
        links.fetch(server + route, tmp_path)
    assert failure.value.text_key == key
    assert "Private body" not in failure.value.details
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("status", [401, 403, 429, 451])
def test_http_refusals_have_a_specific_message(server: str, tmp_path: Path, status: int) -> None:
    with pytest.raises(ConversionError, match=f"HTTP {status}:") as failure:
        links.fetch(f"{server}/refused/{status}", tmp_path)
    assert failure.value.text_key == "error.link_refused"
    assert not list(tmp_path.iterdir())


def test_redirect_to_consent_wall_is_refused(server: str, tmp_path: Path) -> None:
    with pytest.raises(ConversionError, match="consent page") as failure:
        links.fetch(server + "/redirect-wall", tmp_path)
    assert failure.value.text_key == "error.link_refused"
    assert not list(tmp_path.iterdir())


def test_explicit_consent_link_can_redirect_to_consent(server: str, tmp_path: Path) -> None:
    result = links.fetch(server + "/redirect-cookie-consent", tmp_path)
    assert result.final_url == server + "/nastaveni-Souhlasu"


def test_redirect_to_consent_host_is_refused(tmp_path: Path, public_via_proxy: list[str]) -> None:
    with pytest.raises(ConversionError, match="consent page") as failure:
        links.fetch(PROXIED + "/redirect-host-wall", tmp_path)
    assert failure.value.text_key == "error.link_refused"
    assert public_via_proxy == [PROXIED + "/redirect-host-wall", CONSENT + "/page"]


def test_redirect_to_cookie_recipe_is_allowed(server: str, tmp_path: Path) -> None:
    result = links.fetch(server + "/redirect-recipe", tmp_path)
    assert result.final_url == server + "/recipes/chocolate-chip-cookies/"


def test_chunked_body_ignores_a_stray_content_length(server: str, tmp_path: Path) -> None:
    result = links.fetch(server + "/chunked", tmp_path)
    assert result.kind == "PDF" and result.path.read_bytes().endswith(b"x" * 50)


def test_redirect_to_a_gdpr_pdf_is_allowed(server: str, tmp_path: Path) -> None:
    result = links.fetch(server + "/redirect-policy-pdf", tmp_path)
    assert result.kind == "PDF" and result.final_url == server + "/files/GDPR-policy.pdf"


def test_rewritten_link_must_not_return_html(
    server: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(links, "rewrite_share_link", lambda url: server + "/page")
    with pytest.raises(ConversionError) as failure:
        links.fetch(server + "/shared", tmp_path)
    assert failure.value.text_key == "error.link_unsupported"


@pytest.mark.parametrize(
    ("route", "setting"),
    [("/pdf", "_DOCUMENT_LIMIT"), ("/image", "_DOCUMENT_LIMIT"), ("/page", "_HTML_LIMIT")],
)
def test_size_cap(
    server: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, route: str, setting: str
) -> None:
    monkeypatch.setattr(links, setting, 10)
    with pytest.raises(ConversionError) as failure:
        links.fetch(server + route, tmp_path)
    assert failure.value.text_key == "error.link_too_big"
    assert not list(tmp_path.iterdir())


def test_cancel_removes_partial_download(
    server: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    check = links._check_cancel
    cancel = threading.Event()
    monkeypatch.setattr(links, "_CHUNK", 32)

    def cancel_after_write(event: threading.Event) -> None:
        if any(tmp_path.iterdir()):
            event.set()
        check(event)

    monkeypatch.setattr(links, "_check_cancel", cancel_after_write)
    with pytest.raises(ConversionCancelled):
        links.fetch(server + "/image", tmp_path, cancel)
    assert not list(tmp_path.iterdir())


def test_cancel_interrupts_dripping_download(
    server: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(links, "_SOCKET_TIMEOUT", 0.05)
    cancel = threading.Event()
    timer = threading.Timer(0.25, cancel.set)
    timer.start()
    started = time.monotonic()
    try:
        with pytest.raises(ConversionCancelled):
            links.fetch(server + "/drip", tmp_path, cancel)
    finally:
        timer.cancel()
        timer.join()
    assert time.monotonic() - started < 1.5
    assert not list(tmp_path.iterdir())


def test_download_resumes_after_short_socket_timeout(
    server: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(links, "_SOCKET_TIMEOUT", 0.05)
    item = links.fetch(server + "/pause", tmp_path)
    assert item.path.read_bytes() == b"%PDF-1.7"


@pytest.mark.parametrize(
    ("route", "message"),
    [("/drip", "time limit"), ("/pause", "stopped sending data")],
)
def test_slow_download_honors_transfer_limits(
    server: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, route: str, message: str
) -> None:
    transfer = links._Transfer(None, seconds=0.35)
    monkeypatch.setattr(links, "_Transfer", lambda cancel: transfer)
    monkeypatch.setattr(links, "_SOCKET_TIMEOUT", 0.02)
    if route == "/pause":
        monkeypatch.setattr(links, "_INACTIVITY_LIMIT", 0.08)
    with pytest.raises(ConversionError, match=message) as failure:
        links.fetch(server + route, tmp_path)
    assert failure.value.text_key == "error.link_failed"
    assert not list(tmp_path.iterdir())


def test_links_use_the_configured_proxy(
    server: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Company networks often reach the web only through a proxy, as the update check does."""

    def unresolved(*args: object, **kwargs: object) -> None:
        raise socket.gaierror("No local DNS answer")

    monkeypatch.setattr(link_addresses, "getaddrinfo", unresolved)
    monkeypatch.setenv("HTTP_PROXY", server)
    monkeypatch.setenv("NO_PROXY", "")
    item = links.fetch(PROXIED + "/valid-picture", tmp_path)
    assert item.kind == "PNG" and item.final_url == PROXIED + "/valid-picture"
    assert not item.allow_private
