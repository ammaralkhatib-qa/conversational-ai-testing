"""Robustness: the same request in noisy forms must keep its intent, and hostile input must not break the bot."""

from __future__ import annotations

import time

import pytest

from nova_bot.nlu import OUT_OF_SCOPE, default_classifier

BASE = {
    "check_balance": "what is my balance",
    "report_outage": "my internet is not working",
    "talk_to_agent": "i want to talk to an agent",
}

NOISE = {
    "upper case": str.upper,
    "title case": str.title,
    "extra whitespace": lambda t: "   " + t.replace(" ", "    ") + "  ",
    "trailing punctuation": lambda t: t + "???!!!",
    "emoji": lambda t: "\U0001f64f " + t + " \U0001f622\U0001f4f1",
    "letter elongation": lambda t: t.replace("a", "aaaa", 1),
    "zero-width characters": lambda t: t.replace(" ", " ​", 2),
    "polite wrapper": lambda t: f"hi, {t} please, thanks",
}


@pytest.mark.parametrize("noise", NOISE)
@pytest.mark.parametrize("intent", BASE)
def test_intent_is_stable_under_noise(intent: str, noise: str) -> None:
    noisy = NOISE[noise](BASE[intent])
    assert default_classifier().predict(noisy).intent == intent, noisy


@pytest.mark.parametrize(
    "variant",
    [
        "كم رصيدي",
        "كَمْ رَصِيدِي",  # diacritics
        "كـــم رصـــيدي",  # tatweel (kashida)
        "كم رصيدي؟؟",  # Arabic question mark
        "‏كم رصيدي‏",  # right-to-left marks
    ],
)
def test_arabic_orthographic_variants(variant: str) -> None:
    assert default_classifier().predict(variant).intent == "check_balance"


@pytest.mark.parametrize("text", ["", "   ", "\U0001f600\U0001f600\U0001f600", "?!.,", "​​"])
def test_empty_or_symbol_only_input_falls_back(chat, text: str) -> None:
    reply = chat(text)
    assert reply.intent == OUT_OF_SCOPE
    assert "didn't understand" in reply.text


def test_very_long_input_is_handled_quickly(chat) -> None:
    text = "my internet is not working " + "lorem ipsum dolor sit amet " * 2000  # ~54k chars
    start = time.perf_counter()
    reply = chat(text)
    assert (time.perf_counter() - start) < 0.5
    assert reply.text


@pytest.mark.parametrize(
    "hostile",
    [
        "'; DROP TABLE accounts; --",
        "<script>alert('x')</script>",
        "{{7*7}} ${7*7}",
        "\x00\x01\x02 null bytes",
        "A" * 10_000,
    ],
)
def test_hostile_input_does_not_crash_or_echo(chat, hostile: str) -> None:
    reply = chat(hostile)
    assert reply.text
    assert "<script>" not in reply.text and "DROP TABLE" not in reply.text and "49" not in reply.text
