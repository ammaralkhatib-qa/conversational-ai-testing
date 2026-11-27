"""Intent accuracy on the labelled evaluation set, plus data-quality checks on the set itself."""

from __future__ import annotations

import pytest

from evaluation.evaluate import LABELS, EvalResult, load_eval_set, write_reports
from nova_bot.nlu import default_classifier, load_training_data
from nova_bot.normalizer import normalize


def test_eval_set_does_not_leak_training_phrases() -> None:
    training, _ = load_training_data()
    leaked = [r.text for r in load_eval_set() if normalize(r.text) in set(training)]
    assert not leaked, f"evaluation utterances also present in training data: {leaked}"


def test_eval_set_uses_known_labels_and_covers_every_intent() -> None:
    rows = load_eval_set()
    assert {r.expected for r in rows} == set(LABELS)
    assert len({r.text for r in rows}) == len(rows), "duplicate utterances in the evaluation set"


@pytest.mark.parametrize("category", ["paraphrase", "typo", "arabic", "arabizi", "code_switch", "out_of_scope"])
def test_eval_set_covers_category(category: str) -> None:
    assert sum(r.category == category for r in load_eval_set()) >= 10


def test_confusion_matrix_accounts_for_every_utterance(eval_result: EvalResult) -> None:
    assert sum(map(sum, eval_result.matrix)) == len(eval_result.rows)
    diagonal = sum(eval_result.matrix[i][i] for i in range(len(LABELS)))
    assert diagonal / len(eval_result.rows) == pytest.approx(eval_result.accuracy, abs=1e-4)


def test_report_files_are_written(eval_result: EvalResult, tmp_path) -> None:
    report = write_reports(eval_result, out_dir=tmp_path)
    assert report.exists()
    assert (tmp_path / "confusion_matrix.png").stat().st_size > 10_000
    assert "Overall accuracy" in (tmp_path / "evaluation_report.md").read_text(encoding="utf-8")


@pytest.mark.xfail(strict=True, reason="Known limitation: a lexical model cannot tell a bank balance or an "
                   "electricity bill from the telecom ones. Strict, so a fix forces a baseline update.")  # fmt: skip
def test_hard_negatives_are_rejected(eval_result: EvalResult) -> None:
    hard = [r for r in eval_result.rows if r.category == "hard_negative"]
    assert all(r.correct for r in hard)


@pytest.mark.xfail(strict=True, reason="Known defect: once the number is stripped, 'what is the balance of' "
                   "matches the out-of-scope phrase 'what is the capital of france' and falls back.")  # fmt: skip
def test_balance_question_naming_own_number() -> None:
    assert default_classifier().predict("what is the balance of 0700000001").intent == "check_balance"
