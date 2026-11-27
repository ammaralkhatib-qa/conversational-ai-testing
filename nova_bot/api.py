"""HTTP channel for the bot: ``uvicorn nova_bot.api:app``."""

from __future__ import annotations

from dataclasses import asdict

from fastapi import FastAPI
from pydantic import BaseModel, Field

from nova_bot.dialogue import NovaBot, Session

app = FastAPI(title="Nova Telecom assistant", version="1.0.0")
_bot = NovaBot()
_sessions: dict[str, Session] = {}


class ChatRequest(BaseModel):
    session_id: str | None = Field(default=None, max_length=64)
    message: str = Field(max_length=5000)


class ChatResponse(BaseModel):
    session_id: str
    text: str
    intent: str
    confidence: float
    language: str
    awaiting: str | None
    escalated: bool
    ticket: str | None


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    session = _sessions.get(request.session_id or "")
    if session is None:
        session = Session()
        _sessions[session.session_id] = session
    reply = _bot.reply(session, request.message)
    return ChatResponse(session_id=session.session_id, **asdict(reply))
