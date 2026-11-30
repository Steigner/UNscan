"""Provide localized interface text and format its named placeholders.

The web interface receives a whole language at once and formats numbers itself.
Python only needs ``t`` for the command line and for error messages.
"""

from ..settings import LANGUAGES as LANGUAGES
from .cs import TEXTS as _CS
from .de import TEXTS as _DE
from .en import TEXTS as _EN
from .es import TEXTS as _ES
from .fr import TEXTS as _FR
from .it import TEXTS as _IT
from .ja import TEXTS as _JA
from .pl import TEXTS as _PL
from .pt_br import TEXTS as _PT_BR
from .zh_cn import TEXTS as _ZH_CN

TEXTS: dict[str, dict[str, str]] = {
    "en": _EN,
    "cs": _CS,
    "de": _DE,
    "es": _ES,
    "fr": _FR,
    "it": _IT,
    "pl": _PL,
    "pt-BR": _PT_BR,
    "zh-CN": _ZH_CN,
    "ja": _JA,
}


def texts_for(language: str) -> dict[str, str]:
    """Return every message of a language, filling gaps and unknown languages from English.

    Args:
        language: Language code.

    Returns:
        A new dictionary with all message keys.
    """
    return {**TEXTS["en"], **TEXTS.get(language, {})}


def t(key: str, language: str, **values: object) -> str:
    """Look up a localized message and substitute any named placeholders.

    Args:
        key: Interface message identifier.
        language: Preferred language code, with English as the fallback.
        **values: Values for the message's named placeholders.

    Returns:
        The formatted message, or the original key if it is unknown.
    """
    message = TEXTS.get(language, TEXTS["en"]).get(key)
    return key if message is None else message.format(**values)
