"""The certificates the app's own HTTPS requests trust: the update check and the model list.

This module must not import any user-interface library.
"""

from __future__ import annotations

import ssl

import certifi


def tls_context() -> ssl.SSLContext:
    """Trust the system's certificates and certifi's bundle.

    The installed app runs its own OpenSSL, which may not find the system's certificates on
    macOS or on Linux systems that keep them elsewhere than Debian and Ubuntu do. Model
    downloads already rely on certifi (through requests and httpx), so this adds nothing new.
    """
    context = ssl.create_default_context()
    context.load_verify_locations(cafile=certifi.where())
    return context
