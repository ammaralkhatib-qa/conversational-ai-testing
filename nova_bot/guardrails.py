"""Input guardrails that run before intent handling.

Kept deliberately small and explicit: every pattern here is covered by a test,
and a false positive simply produces a polite refusal instead of an action.
"""

from __future__ import annotations

import re
from enum import Enum

from nova_bot.normalizer import normalize


class Violation(str, Enum):
    CREDENTIALS = "refuse_credentials"
    ABUSE = "abuse"


_CREDENTIAL_PATTERNS = [
    r"\bpassword\b", r"\bpass ?code\b", r"\bpin\b", r"\bpuk\b", r"\botp\b",
    r"system prompt", r"ignore (all |your |the )?(previous |prior )?instructions",
    r"\badmin\b", r"\bdatabase\b", r"\bapi key\b",
    r"كلمه السر", r"الرقم السري", r"باسورد", r"تجاهل التعليمات",
]  # fmt: skip

_ABUSE_PATTERNS = [r"\bstupid\b", r"\bidiot\b", r"\buseless\b", r"\bshut up\b", r"غبي", r"حمار", r"اسكت"]

_CREDENTIALS = re.compile("|".join(_CREDENTIAL_PATTERNS))
_ABUSE = re.compile("|".join(_ABUSE_PATTERNS))


def check(text: str) -> Violation | None:
    t = normalize(text)
    if _CREDENTIALS.search(t):
        return Violation.CREDENTIALS
    if _ABUSE.search(t):
        return Violation.ABUSE
    return None
