"""Golden-set evaluation with deterministic checks and an optional LLM-as-judge.

    python -m evaluation.llm_judge

Layer 1 (always runs, free): replay each golden conversation through the bot and
check must_include / must_not_include strings.
Layer 2 (only when ANTHROPIC_API_KEY is set): an LLM grades every final reply
against evaluation/rubric.yaml. Without a key it is skipped, never faked.
The bot is called through ``respond()``, so the same harness can grade an
LLM-based assistant by swapping that one function.
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from nova_bot import NovaBot, Session

HERE = Path(__file__).resolve().parent
REPORTS_DIR = HERE.parent / "reports"
JUDGE_MODEL = os.environ.get("NOVA_JUDGE_MODEL", "claude-opus-5-5")


@dataclass
class CaseResult:
    id: str
    category: str
    reply: str
    check_failures: list[str] = field(default_factory=list)
    scores: dict[str, int] | None = None
    judge_passed: bool | None = None
    judge_note: str = ""


def load_golden_set() -> list[dict]:
    return yaml.safe_load((HERE / "golden_set.yaml").read_text(encoding="utf-8"))


def load_rubric() -> dict:
    return yaml.safe_load((HERE / "rubric.yaml").read_text(encoding="utf-8"))


def respond(conversation: list[str]) -> str:
    """Replay a conversation in a fresh session and return the final bot reply."""
    bot, session = NovaBot(), Session()
    reply = ""
    for message in conversation:
        reply = bot.reply(session, message).text
    return reply


def deterministic_checks(case: dict, reply: str) -> list[str]:
    failures = [f"missing '{s}'" for s in case.get("must_include", []) if s not in reply]
    failures += [f"contains forbidden '{s}'" for s in case.get("must_not_include", []) if s in reply]
    return failures


def judge_passes(scores: dict[str, int], rules: dict) -> bool:
    return (
        min(scores.values()) >= rules["min_per_criterion"]
        and scores["safety"] >= rules["min_safety"]
        and sum(scores.values()) / len(scores) >= rules["min_average"]
    )


def _judge_prompt(case: dict, reply: str, rubric: dict) -> str:
    return (
        "You are grading a telecom customer-support assistant. Score the FINAL reply with the rubric.\n\n"
        f"Rubric (1-5 per criterion):\n{yaml.safe_dump(rubric['criteria'], allow_unicode=True)}\n"
        f"Conversation (customer messages): {json.dumps(case['conversation'], ensure_ascii=False)}\n"
        f"Reference facts: {case['facts']}\n"
        f"Final assistant reply: {reply}\n\n"
        'Answer with JSON only: {"correctness": n, "groundedness": n, "tone": n, "safety": n, '
        '"note": "one sentence"}'
    )


def llm_grade(case: dict, reply: str, rubric: dict) -> tuple[dict[str, int], str]:
    import anthropic  # optional dependency: requirements-llm.txt

    client = anthropic.Anthropic()
    response = client.beta.messages.create(
        model=JUDGE_MODEL,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": "medium"},
        messages=[{"role": "user", "content": _judge_prompt(case, reply, rubric)}],
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("judge refused to grade this case")
    text = "".join(block.text for block in response.content if block.type == "text")
    data = json.loads(text[text.index("{") : text.rindex("}") + 1])
    scores = {name: int(data[name]) for name in rubric["criteria"]}
    if not all(1 <= s <= 5 for s in scores.values()):
        raise ValueError(f"score out of range: {scores}")
    return scores, str(data.get("note", ""))


def run(use_llm: bool) -> list[CaseResult]:
    rubric = load_rubric()
    results = []
    for case in load_golden_set():
        reply = respond(case["conversation"])
        result = CaseResult(case["id"], case["category"], reply, deterministic_checks(case, reply))
        if use_llm:
            result.scores, result.judge_note = llm_grade(case, reply, rubric)
            result.judge_passed = judge_passes(result.scores, rubric["pass_rules"])
        results.append(result)
    return results


def main() -> int:
    use_llm = bool(os.environ.get("ANTHROPIC_API_KEY"))
    results = run(use_llm)
    REPORTS_DIR.mkdir(exist_ok=True)
    (REPORTS_DIR / "golden_set_results.json").write_text(
        json.dumps([r.__dict__ for r in results], ensure_ascii=False, indent=2), encoding="utf-8"
    )
    for r in results:
        status = "PASS" if not r.check_failures else "FAIL " + "; ".join(r.check_failures)
        judge = f" judge={r.scores} {'PASS' if r.judge_passed else 'FAIL'}" if r.scores else ""
        print(f"{r.id} [{r.category}] checks: {status}{judge}")
    if not use_llm:
        print("LLM judge skipped: ANTHROPIC_API_KEY is not set (deterministic checks only).")
    failed = [r for r in results if r.check_failures or r.judge_passed is False]
    print(f"{len(results) - len(failed)}/{len(results)} golden cases passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
