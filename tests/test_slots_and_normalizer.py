"""Unit tests for normalisation and slot extraction (equivalence classes and boundaries)."""

from __future__ import annotations

import pytest

from nova_bot.normalizer import MAX_INPUT_CHARS, detect_language, normalize
from nova_bot.slots import extract_amount, extract_bundle_size, extract_country, is_affirm, is_deny


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("  What's   MY Balance?? ", "what s my balance"),
        ("أريد إشتراك آخر", "اريد اشتراك اخر"),  # hamza forms folded
        ("فاتورة مستحقة", "فاتوره مستحقه"),  # taa marbuta folded
        ("مـــرحـبا", "مرحبا"),  # tatweel removed
        ("باقة ١٠ جيجا", "باقه 10 جيجا"),  # Arabic-Indic digits
        ("10GB please", "10 gb please"),
        ("pleeeeease", "pleease"),
        ("top up -5 jod", "top up -5 jod"),
        ("2.5 dinars.", "2.5 dinars"),
    ],
)
def test_normalize(raw: str, expected: str) -> None:
    assert normalize(raw) == expected


def test_normalize_truncates_long_input() -> None:
    assert len(normalize("a" * 10_000)) <= MAX_INPUT_CHARS


@pytest.mark.parametrize(
    ("text", "language"),
    [("what is my balance", "en"), ("كم رصيدي", "ar"), ("shu rasidi", "en"), ("بدي اعرف رصيدي please", "ar")],
)
def test_detect_language(text: str, language: str) -> None:
    assert detect_language(text) == language


@pytest.mark.parametrize(
    ("text", "size"),
    [
        ("buy 10GB", 10),
        ("buy 10 gb", 10),
        ("twenty gigs please", 20),
        ("باقة خمسة جيجا", 5),
        ("٢٠ جيجا", 20),
        ("500 MB bundle", 0.5),
        ("buy a bundle", None),
    ],
)
def test_extract_bundle_size(text: str, size: float | None) -> None:
    assert extract_bundle_size(text) == size


@pytest.mark.parametrize(
    ("text", "bare", "amount"),
    [
        ("top up 5 jod", False, 5),
        ("recharge 10 dinars", False, 10),
        ("اشحن ٥ دنانير", False, 5),
        ("top up -5 jod", False, -5),
        ("2.5 jd", False, 2.5),
        ("buy 10", False, None),  # a bare number is ambiguous outside the amount prompt
        ("10", True, 10),
        ("fifty", True, 50),
    ],
)
def test_extract_amount(text: str, bare: bool, amount: float | None) -> None:
    assert extract_amount(text, bare_number_allowed=bare) == amount


@pytest.mark.parametrize("amount", ["0", "51", "2.5", "-5 jod", "100"])
def test_top_up_amount_outside_range_is_rejected(chat, amount: str) -> None:
    chat("I want to top up")
    reply = chat(amount)
    assert reply.awaiting == "amount" and "from 1 to 50" in reply.text


@pytest.mark.parametrize("amount", ["1", "2", "49", "50"])
def test_top_up_amount_inside_range_is_accepted(chat, amount: str) -> None:
    chat("I want to top up")
    assert chat(amount).awaiting == "confirm"


@pytest.mark.parametrize(
    ("text", "country"),
    [
        ("roaming in dubai", "UAE"),
        ("travelling to KSA", "Saudi Arabia"),
        ("رايح على لندن", "United Kingdom"),
        ("التجوال بتركيا", "Turkey"),
        ("going to japan", None),
    ],
)
def test_extract_country(text: str, country: str | None) -> None:
    assert extract_country(text) == country


@pytest.mark.parametrize("text", ["yes", "Yes please", "ok", "اه", "نعم", "aywa"])
def test_affirm(text: str) -> None:
    assert is_affirm(text) and not is_deny(text)


@pytest.mark.parametrize("text", ["no", "No thanks", "لا", "la2"])
def test_deny(text: str) -> None:
    assert is_deny(text) and not is_affirm(text)
