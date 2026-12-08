"""Test the certificates the app's own HTTPS requests trust, without touching the network."""

import ssl

import pytest

from unscan import catalog, updates
from unscan.tls import tls_context


def test_context_verifies_with_certifi_certificates() -> None:
    """Check names and certificates, and know certifi's authorities even without system ones."""
    context = tls_context()
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname
    assert context.cert_store_stats()["x509_ca"] > 100


@pytest.mark.parametrize("module", [updates, catalog])
def test_requests_use_the_context(module, monkeypatch: pytest.MonkeyPatch) -> None:
    """Pass the context to every request of the update check and the model list."""
    seen: list[object] = []

    class Answer:
        def __enter__(self) -> "Answer":
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def read(self, size: int = -1) -> bytes:
            return b"{}"

    def fake_urlopen(request: object, **kwargs: object) -> Answer:
        seen.append(kwargs.get("context"))
        return Answer()

    monkeypatch.setattr(module, "urlopen", fake_urlopen)
    module._fetch("https://example.org/")
    assert len(seen) == 1
    assert isinstance(seen[0], ssl.SSLContext)
