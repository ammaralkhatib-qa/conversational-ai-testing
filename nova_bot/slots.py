"""Rule-based slot extraction (bundle size, top-up amount, country, yes/no).

All functions take raw user text and normalise it themselves, so callers never
have to remember which form a pattern expects.
"""

from __future__ import annotations

import re

from nova_bot.normalizer import normalize

BUNDLES_GB = {1: 1.5, 5: 5.0, 10: 8.0, 20: 14.0}  # size in GB -> price in JOD
TOP_UP_MIN, TOP_UP_MAX = 1, 50

ROAMING_RATES = {  # country -> daily pass price in JOD
    "Saudi Arabia": 3.0,
    "UAE": 3.0,
    "Qatar": 3.5,
    "Egypt": 2.5,
    "Turkey": 4.0,
    "United Kingdom": 5.0,
}

_COUNTRY_ALIASES = {
    "Saudi Arabia": ["saudi", "ksa", "riyadh", "jeddah", "السعوديه", "الرياض", "جده", "saudia"],
    "UAE": ["uae", "emirates", "dubai", "abu dhabi", "الامارات", "دبي", "ابوظبي", "ابو ظبي"],
    "Qatar": ["qatar", "doha", "قطر", "الدوحه"],
    "Egypt": ["egypt", "cairo", "masr", "مصر", "القاهره"],
    "Turkey": ["turkey", "turkiye", "istanbul", "turkia", "تركيا", "اسطنبول"],
    "United Kingdom": ["uk", "united kingdom", "england", "london", "britain", "بريطانيا", "لندن"],
}

_NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "five": 5, "ten": 10, "twenty": 20, "fifty": 50,
    "واحد": 1, "اثنين": 2, "ثلاثه": 3, "خمسه": 5, "خمس": 5, "عشره": 10, "عشر": 10,
    "عشرين": 20, "خمسين": 50,
}  # fmt: skip

_GB_UNITS = r"(?:gb|g|giga|gig|gigs|جيجا|جيجابايت|جيغا|غيغا|قيقا|giga)"
_MB_UNITS = r"(?:mb|ميجا|ميغا)"
_CURRENCY = r"(?:jod|jd|dinar|dinars|دينار|دنانير|ليره)"

_AFFIRM = {"yes", "yeah", "yep", "sure", "ok", "okay", "confirm", "go ahead", "aywa", "ah", "eh", "na3am",
           "نعم", "اه", "اي", "ايوه", "تمام", "اكيد", "اوكي", "موافق", "يلا"}  # fmt: skip
_DENY = {"no", "nope", "not now", "la", "la2", "لا", "لأ", "مش هلا", "بلاش"}
_CANCEL = {"cancel", "stop", "never mind", "nevermind", "forget it", "الغاء", "الغي", "خلص بلاش", "انسى"}


def _number(token: str) -> float | None:
    if re.fullmatch(r"\d+(?:\.\d+)?", token):
        return float(token)
    return _NUMBER_WORDS.get(token)


def extract_bundle_size(text: str) -> float | None:
    """Return the requested bundle size in GB (MB values are converted)."""
    t = normalize(text)
    match = re.search(rf"(\d+(?:\.\d+)?|\w+)\s*{_GB_UNITS}\b", t)
    if match and (value := _number(match.group(1))) is not None:
        return value
    match = re.search(rf"(\d+(?:\.\d+)?)\s*{_MB_UNITS}\b", t)
    if match:
        return float(match.group(1)) / 1000
    return None


def extract_amount(text: str, bare_number_allowed: bool = False) -> float | None:
    """Return a money amount in JOD.

    A bare number ("5") only counts when the bot has just asked for an amount;
    otherwise "buy 10" in a bundle request would be misread as money.
    """
    t = normalize(text)
    match = re.search(rf"(-?\d+(?:\.\d+)?|\w+)\s*{_CURRENCY}\b", t)
    if match and (value := _number(match.group(1).lstrip("-"))) is not None:
        return -value if match.group(1).startswith("-") else value
    if bare_number_allowed:
        match = re.fullmatch(r"(-?\d+(?:\.\d+)?)|(\w+)", t)
        if match:
            raw = match.group(1) or match.group(2)
            value = _number(raw.lstrip("-"))
            if value is not None:
                return -value if raw.startswith("-") else value
    return None


def extract_country(text: str) -> str | None:
    t = f" {normalize(text)} "
    for country, aliases in _COUNTRY_ALIASES.items():
        for alias in aliases:
            # Arabic users often prefix the preposition: "بالسعوديه", "لتركيا".
            if re.search(rf"(?<![\w]){'(?:[بلو]|ال)?' if alias[0] > 'z' else ''}{re.escape(alias)}(?![\w])", t):
                return country
    return None


def _matches_phrase(text: str, phrases: set[str]) -> bool:
    t = normalize(text)
    words = set(t.split())
    return t in phrases or any(p in words for p in phrases if " " not in p)


def is_affirm(text: str) -> bool:
    return _matches_phrase(text, _AFFIRM) and not is_deny(text)


def is_deny(text: str) -> bool:
    return _matches_phrase(text, _DENY)


def is_cancel(text: str) -> bool:
    t = normalize(text)
    return any(p in t for p in _CANCEL)
