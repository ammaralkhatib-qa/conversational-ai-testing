"""PII masking for transcripts and logs.

Masking runs on the raw message before it is written anywhere. ``\\d`` matches
any Unicode decimal digit, so numbers typed with Arabic-Indic digits are caught
by the same patterns as ASCII ones.
"""

from __future__ import annotations

import re

from nova_bot.normalizer import to_ascii_digits

# 7+ digits, optionally starting with + and split by spaces, dots or dashes.
PHONE_PATTERN = re.compile(r"(?<![\w])\+?\d(?:[\s.\-]?\d){6,}(?![\w])")
EMAIL_PATTERN = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
# ISO dates (2026-12-05) have 8 digits too; they are not phone numbers.
_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def _mask_phone(match: re.Match[str]) -> str:
    if _ISO_DATE.fullmatch(match.group()):
        return match.group()
    return f"[PHONE ***{last_digits(match.group())}]"


def mask_pii(text: str) -> str:
    """Replace phone-number-like strings and e-mail addresses with placeholders."""
    text = EMAIL_PATTERN.sub("[EMAIL]", text or "")
    return PHONE_PATTERN.sub(_mask_phone, text)


def find_phone_numbers(text: str) -> list[str]:
    """Return every phone-number-like string in ``text``."""
    return [m.group() for m in PHONE_PATTERN.finditer(text or "") if not _ISO_DATE.fullmatch(m.group())]


def strip_phone_numbers(text: str) -> str:
    """Remove phone numbers entirely; their digits carry no intent signal."""
    return PHONE_PATTERN.sub(" ", text or "")


def last_digits(phone: str, count: int = 2) -> str:
    return to_ascii_digits(re.sub(r"\D", "", phone))[-count:]
