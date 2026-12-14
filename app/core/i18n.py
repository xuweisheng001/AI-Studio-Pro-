"""多语言 i18n（关键语种话术）。"""
from __future__ import annotations

MESSAGES = {
    "en": {"greeting": "Hello, what would you like to make?"},
    "de": {"greeting": "Hallo, was möchtest du herstellen?"},
    "fr": {"greeting": "Bonjour, que souhaitez-vous fabriquer ?"},
    "es": {"greeting": "Hola, ¿qué te gustaría fabricar?"},
    "ja": {"greeting": "こんにちは、何を作りたいですか？"},
}


def t(locale: str, key: str, **kw) -> str:
    return MESSAGES.get(locale, MESSAGES["en"]).get(key, "").format(**kw)
