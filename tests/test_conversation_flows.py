"""Multi-turn conversation scripts, one YAML file per feature in tests/flows/.

Each turn can assert the recognised intent, the slot the bot is waiting for,
escalation, reply language, ticket creation and text the reply must (not) contain.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

from nova_bot import Account, NovaBot, Session

FLOWS_DIR = Path(__file__).parent / "flows"


def _load_flows() -> list:
    params = []
    for path in sorted(FLOWS_DIR.glob("*.yaml")):
        for flow in yaml.safe_load(path.read_text(encoding="utf-8")):
            params.append(pytest.param(flow, id=f"{path.stem}: {flow['name']}"))
    return params


@pytest.mark.parametrize("flow", _load_flows())
def test_conversation_flow(flow: dict) -> None:
    bot = NovaBot()
    session = Session(account=Account(**flow.get("account", {})))

    for number, turn in enumerate(flow["turns"], start=1):
        # YAML 1.1 reads bare yes/no/ok as booleans; quote them in the flow files.
        assert isinstance(turn["user"], str), f"turn {number}: quote the user text in the YAML file"
        reply = bot.reply(session, turn["user"])
        where = f"turn {number} ({turn['user']!r}) -> {reply.text!r}"

        if "intent" in turn:
            assert reply.intent == turn["intent"], where
        if "awaiting" in turn:
            assert reply.awaiting == turn["awaiting"], where
        if "escalated" in turn:
            assert reply.escalated is turn["escalated"], where
        if "language" in turn:
            assert reply.language == turn["language"], where
        if "ticket" in turn:
            assert bool(reply.ticket and re.fullmatch(r"NT-\d{4}", reply.ticket)) is turn["ticket"], where
        for expected in turn.get("says", []):
            assert expected in reply.text, where
        for forbidden in turn.get("never_says", []):
            assert forbidden not in reply.text, where
