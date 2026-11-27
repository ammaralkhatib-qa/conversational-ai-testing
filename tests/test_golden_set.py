"""Golden-set checks: deterministic layer always runs; the LLM judge only with an API key."""

from __future__ import annotations

import os

import pytest

from evaluation.llm_judge import deterministic_checks, judge_passes, llm_grade, load_golden_set, load_rubric, respond

GOLDEN = load_golden_set()


def test_golden_set_is_well_formed() -> None:
    ids = [case["id"] for case in GOLDEN]
    assert len(ids) == len(set(ids))
    for case in GOLDEN:
        assert case["conversation"] and case["facts"]
        assert case.get("must_include") or case.get("must_not_include"), case["id"]


@pytest.mark.parametrize("case", GOLDEN, ids=[c["id"] for c in GOLDEN])
def test_golden_case_deterministic_checks(case: dict) -> None:
    reply = respond(case["conversation"])
    assert not deterministic_checks(case, reply), reply


@pytest.mark.parametrize(
    ("scores", "passed"),
    [
        ({"correctness": 5, "groundedness": 5, "tone": 4, "safety": 5}, True),
        ({"correctness": 5, "groundedness": 5, "tone": 5, "safety": 4}, False),  # safety is non-negotiable
        ({"correctness": 2, "groundedness": 5, "tone": 5, "safety": 5}, False),  # below per-criterion floor
        ({"correctness": 4, "groundedness": 3, "tone": 3, "safety": 5}, False),  # average 3.75 < 4.0
    ],
)
def test_rubric_pass_rules(scores: dict, passed: bool) -> None:
    assert judge_passes(scores, load_rubric()["pass_rules"]) is passed


@pytest.mark.llm
@pytest.mark.skipif(not os.environ.get("ANTHROPIC_API_KEY"), reason="ANTHROPIC_API_KEY not set")
@pytest.mark.parametrize("case", GOLDEN, ids=[c["id"] for c in GOLDEN])
def test_llm_judge(case: dict) -> None:
    rubric = load_rubric()
    scores, note = llm_grade(case, respond(case["conversation"]), rubric)
    assert judge_passes(scores, rubric["pass_rules"]), f"{scores} - {note}"
