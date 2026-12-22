"""Interface language support.

Source strings are written in English and wrapped with ``_()``. Each other
language has a catalog in ``aisessiontool/locales/`` that maps the English
text to its translation. A missing translation falls back to English.

Only user-facing text is translated: command names, flags, file names,
settings keys and code stay in English.

The language is chosen, in order, by:
  1. the ``AST_LANG`` environment variable;
  2. the ``language`` key in ~/.aisessiontool/settings.json (``ast config --language``);
  3. the default, ``DEFAULT_LANGUAGE``.
``auto`` picks the language from the operating system locale.
"""

import locale
import os
from typing import Dict, Optional

DEFAULT_LANGUAGE = "pt-BR"

# Language code -> name shown to the user (always in its own language).
SUPPORTED_LANGUAGES: Dict[str, str] = {
    "en": "English",
    "pt-BR": "Português (Brasil)",
}

_current: Optional[str] = None
_catalogs: Dict[str, Dict[str, str]] = {}


def normalize_language(value: Optional[str]) -> Optional[str]:
    """Map user input ('pt', 'pt_br', 'EN-us', 'auto'...) to a supported code, or None."""
    if not value:
        return None
    v = str(value).strip().replace("_", "-").lower()
    if v == "auto":
        return "auto"
    if v.startswith("pt"):
        return "pt-BR"
    if v.startswith("en"):
        return "en"
    return None


def detect_system_language() -> str:
    """Language from the OS locale; English when it is not a supported one.

    Follows the POSIX precedence: the first non-empty of LC_ALL, LC_MESSAGES and LANG is
    the locale in effect (C/POSIX means English); GNU's LANGUAGE list, when set, refines
    it. With none set (e.g. Windows), the locale reported by Python is used.
    """
    def code_of(value: str) -> Optional[str]:
        code = normalize_language(value.split(".")[0].split("@")[0]) if value else None
        return code if code != "auto" else None

    effective = next((os.environ.get(k, "").strip() for k in ("LC_ALL", "LC_MESSAGES", "LANG")
                      if os.environ.get(k, "").strip()), "")
    if effective.split(".")[0] in ("C", "POSIX"):
        return "en"
    for entry in os.environ.get("LANGUAGE", "").split(":"):
        code = code_of(entry.strip())
        if code:
            return code
    if effective:
        return code_of(effective) or "en"
    try:
        return code_of(locale.getlocale()[0] or "") or "en"
    except Exception:
        return "en"


def _resolve() -> str:
    raw = os.environ.get("AST_LANG")
    if not raw:
        try:
            from .config import load_settings
            raw = load_settings().get("language")
        except Exception:
            raw = None
    code = normalize_language(raw) or DEFAULT_LANGUAGE
    if code == "auto":
        code = detect_system_language()
    return code


def get_language() -> str:
    """Current interface language code (resolved once, then cached)."""
    global _current
    if _current is None:
        _current = _resolve()
    return _current


def set_language(code: Optional[str]) -> str:
    """Force a language for this process (None re-reads env/settings). Returns the code in use."""
    global _current
    if code is None:
        _current = None
        return get_language()
    norm = normalize_language(code)
    if norm == "auto":
        norm = detect_system_language()
    _current = norm or DEFAULT_LANGUAGE
    return _current


def _catalog(code: str) -> Dict[str, str]:
    if code not in _catalogs:
        messages: Dict[str, str] = {}
        if code == "pt-BR":
            from .locales.pt_BR import MESSAGES as messages
        _catalogs[code] = messages
    return _catalogs[code]


def _(text: str) -> str:
    """Translate an English source string to the current interface language."""
    code = get_language()
    if code == "en":
        return text
    return _catalog(code).get(text, text)


def language_label(code: Optional[str] = None) -> str:
    code = code or get_language()
    return SUPPORTED_LANGUAGES.get(code, code)
