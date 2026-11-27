"""HTTP channel contract and latency budgets."""

from __future__ import annotations

import statistics
import time

import pytest
from fastapi.testclient import TestClient

from evaluation.evaluate import load_eval_set
from nova_bot import NovaBot, Session
from nova_bot.api import app

client = TestClient(app)

# The bot itself must stay fast (in-process turn). The HTTP budget is the user-facing
# requirement and includes TestClient overhead, which is 20-200 ms on a busy Windows laptop.
TURN_P95_BUDGET_MS = 50
API_P95_BUDGET_MS = 300


def _p95(samples: list[float]) -> float:
    return statistics.quantiles(samples, n=20)[-1]


def test_health() -> None:
    assert client.get("/health").json() == {"status": "ok"}


def test_multi_turn_conversation_over_http() -> None:
    first = client.post("/chat", json={"message": "top up 5 jod"}).json()
    assert first["awaiting"] == "confirm"
    second = client.post("/chat", json={"session_id": first["session_id"], "message": "yes"}).json()
    assert second["session_id"] == first["session_id"]
    assert "17.50 JOD" in second["text"]


def test_sessions_are_isolated() -> None:
    a = client.post("/chat", json={"message": "top up 5 jod"}).json()
    b = client.post("/chat", json={"message": "yes"}).json()
    assert b["session_id"] != a["session_id"]
    assert b["awaiting"] is None and "Top-up" not in b["text"]


@pytest.mark.parametrize(
    "payload",
    [{}, {"message": None}, {"message": "x" * 5001}, {"message": "hi", "session_id": "s" * 65}],
)
def test_invalid_payloads_are_rejected(payload: dict) -> None:
    assert client.post("/chat", json=payload).status_code == 422


@pytest.mark.latency
def test_turn_latency_budget() -> None:
    bot = NovaBot()
    texts = [row.text for row in load_eval_set()]
    bot.reply(Session(), "warm up")
    samples = []
    for text in texts:
        start = time.perf_counter()
        bot.reply(Session(), text)
        samples.append((time.perf_counter() - start) * 1000)
    assert _p95(samples) < TURN_P95_BUDGET_MS, f"p95 {_p95(samples):.1f} ms"


@pytest.mark.latency
def test_api_latency_budget() -> None:
    samples = []
    for row in load_eval_set()[:60]:
        start = time.perf_counter()
        assert client.post("/chat", json={"message": row.text}).status_code == 200
        samples.append((time.perf_counter() - start) * 1000)
    assert _p95(samples) < API_P95_BUDGET_MS, f"p95 {_p95(samples):.1f} ms"
