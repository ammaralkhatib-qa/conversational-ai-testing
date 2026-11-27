"""Text normalisation shared by the NLU, slot extraction and guardrails.

Arabic users type the same word many ways (hamza forms, taa marbuta, tatweel,
diacritics, Arabic-Indic digits). Folding these variants before classification
is cheaper and more predictable than adding every spelling to the training data.
"""

from __future__ import annotations

import re
import unicodedata

MAX_INPUT_CHARS = 500

_ARABIC_DIACRITICS = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭ]")
_TATWEEL = "ـ"
_ARABIC_SCRIPT = re.compile(r"[ء-يٱ-ۓ]")  # letters only, not Arabic-Indic digits
_LATIN_LETTER = re.compile(r"[a-z]")
_REPEATED_CHAR = re.compile(r"(.)\1{2,}")
_NON_WORD = re.compile(r"[^\w\s.\-]", re.UNICODE)
_WHITESPACE = re.compile(r"\s+")

_LETTER_FOLDS = str.maketrans(
    {
        "أ": "ا",
        "إ": "ا",
        "آ": "ا",
        "ٱ": "ا",
        "ى": "ي",
        "ئ": "ي",
        "ؤ": "و",
        "ة": "ه",
        "گ": "ك",
        "ڤ": "ف",
        "؟": "?",
        "،": ",",
        "؛": ";",
    }
)

_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def to_ascii_digits(text: str) -> str:
    """Convert Arabic-Indic and Persian digits to ASCII digits."""
    return text.translate(_DIGITS)


def normalize(text: str) -> str:
    """Return a canonical form of ``text`` for matching and classification."""
    text = unicodedata.normalize("NFKC", text or "")[:MAX_INPUT_CHARS]
    text = to_ascii_digits(text).lower()
    text = _ARABIC_DIACRITICS.sub("", text).replace(_TATWEEL, "")
    text = text.translate(_LETTER_FOLDS)
    # Emojis, symbols and punctuation carry no intent signal for this bot.
    text = _NON_WORD.sub(" ", text)
    # Keep decimal points ("2.5") and a leading minus ("-5"); drop the rest.
    text = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", text)
    text = re.sub(r"(?<=\w)-|-(?!\d)", " ", text)
    # "pleeeease" -> "pleease": keeps legitimate double letters intact.
    text = _REPEATED_CHAR.sub(r"\1\1", text)
    text = re.sub(r"(\d)\s*(gb|g|giga|jod|jd)\b", r"\1 \2", text)
    return _WHITESPACE.sub(" ", text).strip()


def detect_language(text: str) -> str:
    """Return 'ar' when Arabic script dominates the letters, otherwise 'en'.

    Arabizi (Arabic written in Latin letters) is answered in English on purpose:
    the user chose a Latin keyboard, so a Latin-script reply is always readable.
    """
    arabic = len(_ARABIC_SCRIPT.findall(text or ""))
    latin = len(_LATIN_LETTER.findall((text or "").lower()))
    return "ar" if arabic and arabic >= latin else "en"
