"""Tiny language detector for Russian vs English replies."""

from __future__ import annotations

from support_assistant.models import Language


def detect_language(text: str) -> Language:
    cyrillic = 0
    latin = 0
    for char in text.lower():
        if "а" <= char <= "я" or char == "ё":
            cyrillic += 1
        elif "a" <= char <= "z":
            latin += 1
    if cyrillic == 0 and latin == 0:
        return Language.EN
    return Language.RU if cyrillic >= latin else Language.EN
