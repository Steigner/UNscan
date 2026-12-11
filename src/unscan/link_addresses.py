"""Normalize link addresses and check destinations, peers and consent redirects."""

import re
from ipaddress import IPv4Address, IPv6Address, ip_address
from socket import SOCK_STREAM, create_connection, getaddrinfo, socket
from urllib.parse import quote, unquote, urlsplit, urlunsplit

from .convert import ConversionError

_CONSENT_MARKERS = re.compile(r"\b(?:consent|gdpr|souhlasu?)\b", re.IGNORECASE)


def is_consent(url: str) -> bool:
    """Check for a consent marker in a host label or path segment."""
    parts = urlsplit(url)
    return bool(
        _CONSENT_MARKERS.search(unquote(parts.hostname or ""))
        or _CONSENT_MARKERS.search(unquote(parts.path))
    )


def request_url(url: str) -> str:
    """Encode the address for urllib and remove its fragment."""
    parts = urlsplit(url)
    host = parts.netloc
    if not host.isascii() and parts.hostname is not None:
        host = parts.hostname.encode("idna").decode("ascii")
        if parts.port is not None:
            host += f":{parts.port}"
    return urlunsplit(
        (
            parts.scheme,
            host,
            quote(parts.path or "/", safe="/%:@!$&'()*+,;="),
            quote(parts.query, safe="/?%:@!$&'()*+,;=[]"),
            "",
        )
    )


def _is_non_public_ip(address: IPv4Address | IPv6Address) -> bool:
    if isinstance(address, IPv6Address) and address.ipv4_mapped is not None:
        address = address.ipv4_mapped
    return not address.is_global or address.is_reserved or address.is_multicast


def non_public_error() -> ConversionError:
    """Return the common error for a blocked non-public destination."""
    return ConversionError("error.link_failed", "Blocked a request to a non-public address.")


def connect_public(
    address: tuple[str, int], timeout: float | None, source_address: tuple[str, int] | None
) -> socket:
    """Connect directly and check the actual peer before sending HTTP or TLS data."""
    peer = create_connection(address, timeout, source_address)
    try:
        if _is_non_public_ip(ip_address(peer.getpeername()[0])):
            raise non_public_error()
    except (OSError, ValueError, ConversionError):
        peer.close()
        raise
    return peer


def is_non_public(url: str) -> bool:
    """Check whether an HTTP(S) destination has any non-public address."""
    try:
        # urllib decodes the authority before HTTPConnection takes off the port.
        host = unquote(urlsplit(request_url(url)).netloc)
        if host.rfind(":") > host.rfind("]"):
            host = host[: host.rfind(":")]
        host = host.removeprefix("[").removesuffix("]")
        name = host.lower().rstrip(".")
        if name == "localhost" or name.endswith(".localhost"):
            return True
        try:
            return _is_non_public_ip(ip_address(host))
        except ValueError:
            addresses = getaddrinfo(host, None, type=SOCK_STREAM)
    except (OSError, UnicodeError):
        # A proxy can resolve a destination that local DNS cannot.
        return False
    return any(_is_non_public_ip(ip_address(address[4][0])) for address in addresses)
