"""Dialogue manager: multi-turn slot filling, confirmation, fallback and escalation."""

from __future__ import annotations

import itertools
import logging
import re
import uuid
from dataclasses import dataclass, field

from nova_bot import guardrails
from nova_bot.nlu import OUT_OF_SCOPE, IntentClassifier, default_classifier
from nova_bot.normalizer import detect_language, normalize
from nova_bot.pii import find_phone_numbers, last_digits, mask_pii
from nova_bot.responses import COUNTRY_NAMES_AR, render
from nova_bot.slots import (
    BUNDLES_GB,
    ROAMING_RATES,
    TOP_UP_MAX,
    TOP_UP_MIN,
    extract_amount,
    extract_bundle_size,
    extract_country,
    is_affirm,
    is_cancel,
    is_deny,
)

MAX_MISUNDERSTANDINGS = 2
DIGRESSION_CONFIDENCE = 0.50  # how sure the NLU must be to abandon a half-filled form
_SAME_NUMBER = re.compile(r"\b(this|same|my) (number|line)\b|نفس الرقم|هاد الرقم|هذا الرقم|رقمي")

log = logging.getLogger("nova_bot.transcript")


@dataclass
class Account:
    """Synthetic demo account. All numbers are fictional."""

    msisdn: str = "0700000001"
    balance: float = 12.50
    bill_amount: float = 18.75
    bill_due: str = "2026-12-05"


@dataclass
class BotReply:
    text: str
    intent: str
    confidence: float
    language: str
    awaiting: str | None = None
    escalated: bool = False
    ticket: str | None = None


@dataclass
class Session:
    account: Account = field(default_factory=Account)
    session_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    language: str = "en"
    active_intent: str | None = None
    awaiting: str | None = None
    slots: dict = field(default_factory=dict)
    misunderstandings: int = 0
    escalated: bool = False
    transcript: list[dict] = field(default_factory=list)

    def clear_form(self) -> None:
        self.active_intent, self.awaiting, self.slots = None, None, {}


class NovaBot:
    def __init__(self, classifier: IntentClassifier | None = None) -> None:
        self.classifier = classifier or default_classifier()
        self._tickets = itertools.count(1001)

    # ------------------------------------------------------------------ public
    def reply(self, session: Session, text: str) -> BotReply:
        if re.search(r"[^\W\d_]", text or ""):
            session.language = detect_language(text)
        self._log(session, "user", text)
        result = self._respond(session, text or "")
        # Output filter: defence in depth in case a template ever echoes user input.
        result.text = mask_pii(result.text)
        result.awaiting, result.escalated = session.awaiting, session.escalated
        self._log(session, "bot", result.text)
        return result

    # ----------------------------------------------------------------- routing
    def _respond(self, s: Session, text: str) -> BotReply:
        if s.escalated:
            return self._say(s, "in_queue", "talk_to_agent")
        violation = guardrails.check(text)
        if violation:
            return self._say(s, violation.value, "guardrail")
        if s.awaiting:
            if is_cancel(text):
                s.clear_form()
                return self._say(s, "cancelled", "cancel")
            handled = self._continue_form(s, text)
            if handled:
                return handled
        return self._handle_new_turn(s, text)

    def _handle_new_turn(self, s: Session, text: str) -> BotReply:
        prediction = self.classifier.predict(text)
        if prediction.intent == OUT_OF_SCOPE:
            return self._misunderstood(s, "fallback", prediction.confidence)
        s.clear_form()
        s.misunderstandings = 0
        handler = getattr(self, f"_intent_{prediction.intent}")
        reply = handler(s, text)
        reply.confidence = prediction.confidence
        return reply

    def _continue_form(self, s: Session, text: str) -> BotReply | None:
        """Try to fill the pending slot. Returns None when the user changed topic."""
        handler = getattr(self, f"_fill_{s.awaiting}")
        reply = handler(s, text)
        if reply is not None:
            return reply
        prediction = self.classifier.predict(text)
        changed_topic = (
            prediction.intent not in (OUT_OF_SCOPE, s.active_intent) and prediction.confidence >= DIGRESSION_CONFIDENCE
        )
        if changed_topic:
            return None
        reprompt = "reprompt_yes_no" if s.awaiting == "confirm" else self._reprompt_key(s.awaiting)
        return self._misunderstood(s, reprompt, prediction.confidence, intent=s.active_intent or OUT_OF_SCOPE)

    # ---------------------------------------------------------------- intents
    def _intent_greet(self, s: Session, text: str) -> BotReply:
        return self._say(s, "greet", "greet")

    def _intent_goodbye(self, s: Session, text: str) -> BotReply:
        return self._say(s, "goodbye", "goodbye")

    def _intent_check_balance(self, s: Session, text: str) -> BotReply:
        if self._asks_about_other_line(s, text):
            return self._say(s, "refuse_other_account", "check_balance")
        return self._say(s, "balance", "check_balance", balance=s.account.balance)

    def _intent_bill_due_date(self, s: Session, text: str) -> BotReply:
        if self._asks_about_other_line(s, text):
            return self._say(s, "refuse_other_account", "bill_due_date")
        a = s.account
        return self._say(s, "bill_due", "bill_due_date", amount=a.bill_amount, date=a.bill_due)

    def _intent_talk_to_agent(self, s: Session, text: str) -> BotReply:
        s.escalated = True
        return self._say(s, "escalate", "talk_to_agent")

    def _intent_buy_bundle(self, s: Session, text: str) -> BotReply:
        s.active_intent = "buy_bundle"
        size = extract_bundle_size(text)
        if size is None:
            s.awaiting = "bundle_size"
            return self._say(s, "ask_bundle_size", "buy_bundle")
        return self._accept_bundle_size(s, size)

    def _intent_top_up(self, s: Session, text: str) -> BotReply:
        s.active_intent = "top_up"
        amount = extract_amount(text)
        if amount is None:
            s.awaiting = "amount"
            return self._say(s, "ask_amount", "top_up")
        return self._accept_amount(s, amount)

    def _intent_roaming_info(self, s: Session, text: str) -> BotReply:
        s.active_intent = "roaming_info"
        country = extract_country(text)
        if country is None:
            s.awaiting = "country"
            return self._say(s, "ask_country", "roaming_info")
        return self._roaming_rate(s, country)

    def _intent_report_outage(self, s: Session, text: str) -> BotReply:
        s.active_intent, s.awaiting = "report_outage", "area"
        return self._say(s, "ask_outage_area", "report_outage")

    # ------------------------------------------------------------ slot filling
    def _fill_bundle_size(self, s: Session, text: str) -> BotReply | None:
        size = extract_bundle_size(text)
        if size is None and re.fullmatch(r"\d+(\.\d+)?", normalize(text)):
            size = float(normalize(text))
        return None if size is None else self._accept_bundle_size(s, size)

    def _fill_amount(self, s: Session, text: str) -> BotReply | None:
        amount = extract_amount(text, bare_number_allowed=True)
        return None if amount is None else self._accept_amount(s, amount)

    def _fill_country(self, s: Session, text: str) -> BotReply | None:
        country = extract_country(text)
        return None if country is None else self._roaming_rate(s, country)

    def _fill_area(self, s: Session, text: str) -> BotReply | None:
        area = normalize(mask_pii(text))
        if not re.search(r"[^\W\d_]{2,}", area):
            return None
        prediction = self.classifier.predict(text)
        if prediction.intent not in (OUT_OF_SCOPE, "report_outage") and prediction.confidence >= DIGRESSION_CONFIDENCE:
            return None  # looks like a new request, not a place name
        s.slots["area"] = text.strip()[:60]
        s.awaiting = "contact"
        s.misunderstandings = 0
        return self._say(s, "ask_contact", "report_outage")

    def _fill_contact(self, s: Session, text: str) -> BotReply | None:
        phones = find_phone_numbers(text)
        if phones:
            contact = phones[0]
        elif _SAME_NUMBER.search(normalize(text)):
            contact = s.account.msisdn
        else:
            return None
        ticket = f"NT-{next(self._tickets)}"
        area = s.slots["area"]
        s.clear_form()
        s.misunderstandings = 0
        reply = self._say(s, "outage_ticket", "report_outage", ticket=ticket, area=area, last2=last_digits(contact))
        reply.ticket = ticket
        return reply

    def _fill_confirm(self, s: Session, text: str) -> BotReply | None:
        if is_deny(text):
            s.clear_form()
            return self._say(s, "cancelled", "deny")
        if not is_affirm(text):
            return None
        intent = s.active_intent
        s.misunderstandings = 0
        return self._complete_bundle(s) if intent == "buy_bundle" else self._complete_top_up(s)

    # --------------------------------------------------------------- business
    def _accept_bundle_size(self, s: Session, size: float) -> BotReply:
        if size not in BUNDLES_GB:
            s.awaiting = "bundle_size"
            return self._misunderstood(s, "invalid_bundle_size", 1.0, intent="buy_bundle")
        s.slots["size"], s.awaiting = size, "confirm"
        s.misunderstandings = 0
        return self._say(s, "confirm_bundle", "buy_bundle", size=size, price=BUNDLES_GB[size])

    def _complete_bundle(self, s: Session) -> BotReply:
        size = s.slots["size"]
        price = BUNDLES_GB[size]
        s.clear_form()
        if s.account.balance < price:
            return self._say(s, "insufficient_balance", "buy_bundle", balance=s.account.balance, price=price)
        s.account.balance = round(s.account.balance - price, 2)
        return self._say(s, "bundle_done", "buy_bundle", size=size, balance=s.account.balance)

    def _accept_amount(self, s: Session, amount: float) -> BotReply:
        if amount != int(amount) or not TOP_UP_MIN <= amount <= TOP_UP_MAX:
            s.awaiting = "amount"
            return self._misunderstood(s, "invalid_amount", 1.0, intent="top_up")
        s.slots["amount"], s.awaiting = amount, "confirm"
        s.misunderstandings = 0
        return self._say(s, "confirm_top_up", "top_up", amount=amount)

    def _complete_top_up(self, s: Session) -> BotReply:
        s.account.balance = round(s.account.balance + s.slots["amount"], 2)
        s.clear_form()
        return self._say(s, "top_up_done", "top_up", balance=s.account.balance)

    def _roaming_rate(self, s: Session, country: str) -> BotReply:
        s.clear_form()
        s.misunderstandings = 0
        name = COUNTRY_NAMES_AR[country] if s.language == "ar" else country
        return self._say(s, "roaming_rate", "roaming_info", country=name, price=ROAMING_RATES[country])

    # ----------------------------------------------------------------- helpers
    def _misunderstood(self, s: Session, key: str, confidence: float, intent: str = OUT_OF_SCOPE) -> BotReply:
        s.misunderstandings += 1
        if s.misunderstandings >= MAX_MISUNDERSTANDINGS:
            s.clear_form()
            s.escalated = True
            return self._say(s, "escalate", "escalation", confidence)
        return self._say(s, key, intent, confidence)

    @staticmethod
    def _reprompt_key(awaiting: str) -> str:
        return {
            "bundle_size": "ask_bundle_size",
            "amount": "ask_amount",
            "country": "unknown_country",
            "area": "ask_outage_area",
            "contact": "invalid_contact",
        }[awaiting]

    @staticmethod
    def _asks_about_other_line(s: Session, text: str) -> bool:
        own = re.sub(r"\D", "", s.account.msisdn)
        return any(re.sub(r"\D", "", p) != own for p in find_phone_numbers(text))

    @staticmethod
    def _say(s: Session, key: str, intent: str, confidence: float = 1.0, **values: object) -> BotReply:
        return BotReply(render(key, s.language, **values), intent, confidence, s.language)

    @staticmethod
    def _log(s: Session, speaker: str, text: str) -> None:
        masked = mask_pii(text)
        s.transcript.append({"speaker": speaker, "text": masked})
        log.info("session=%s %s: %s", s.session_id, speaker, masked)
