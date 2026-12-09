"""Expose the application name and installed package version."""

from importlib.metadata import PackageNotFoundError, version

APP_NAME: str = "UNscan"
SUPPORT_URL: str = "https://ko-fi.com/A0N42B6J2P"
# The Ko-fi page as an embeddable widget, shown in a pop-up only after the user asks for it.
SUPPORT_EMBED_URL: str = (
    "https://ko-fi.com/steigner/?hidefeed=true&widget=true&embed=true&preview=true"
)

__version__: str
try:
    __version__ = version("unscan")
except PackageNotFoundError:
    __version__ = "0.0.0"
