from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

import pytest

from evaluation.evaluate import EvalResult, run_evaluation
from nova_bot import BotReply, NovaBot, Session

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def bot() -> NovaBot:
    return NovaBot()


@pytest.fixture
def session() -> Session:
    return Session()


@pytest.fixture
def chat(bot: NovaBot, session: Session) -> Callable[[str], BotReply]:
    """Send one user message in a fresh conversation and return the bot reply."""
    return lambda text: bot.reply(session, text)


@pytest.fixture(scope="session")
def eval_result() -> EvalResult:
    return run_evaluation()


@pytest.fixture(scope="session")
def baseline() -> dict:
    return json.loads((ROOT / "evaluation" / "baseline.json").read_text(encoding="utf-8"))
