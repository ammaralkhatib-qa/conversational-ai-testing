"""Quality gate: fail the build when NLU metrics drop below the recorded baseline.

The floors in evaluation/baseline.json were set from the first real run minus a
small tolerance. Raise them when the model improves; never lower them silently.
"""

from __future__ import annotations

import pytest

from evaluation.evaluate import LABELS, EvalResult


def test_overall_accuracy(eval_result: EvalResult, baseline: dict) -> None:
    assert eval_result.accuracy >= baseline["min"]["accuracy"]


def test_macro_f1(eval_result: EvalResult, baseline: dict) -> None:
    assert eval_result.macro_f1 >= baseline["min"]["macro_f1"]


def test_in_scope_accuracy(eval_result: EvalResult, baseline: dict) -> None:
    assert eval_result.in_scope_accuracy >= baseline["min"]["in_scope_accuracy"]


def test_out_of_scope_recall(eval_result: EvalResult, baseline: dict) -> None:
    assert eval_result.oos_recall >= baseline["min"]["oos_recall"]


def test_false_reject_rate(eval_result: EvalResult, baseline: dict) -> None:
    """In-scope requests wrongly sent to fallback frustrate users and inflate escalations."""
    assert eval_result.false_reject_rate <= baseline["max"]["false_reject_rate"]


@pytest.mark.parametrize("intent", LABELS)
def test_intent_recall_floor(eval_result: EvalResult, baseline: dict, intent: str) -> None:
    recall = eval_result.per_intent[intent]["recall"]
    assert recall >= baseline["min"]["intent_recall"], f"{intent} recall {recall:.2f}"


@pytest.mark.parametrize("category", ["paraphrase", "typo", "arabic", "arabizi", "code_switch", "out_of_scope"])
def test_category_accuracy_floor(eval_result: EvalResult, baseline: dict, category: str) -> None:
    accuracy = eval_result.per_category[category]["accuracy"]
    assert accuracy >= baseline["min"]["category_accuracy"][category], f"{category} accuracy {accuracy:.2f}"
