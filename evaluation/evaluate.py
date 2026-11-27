"""Offline NLU evaluation: metrics, confusion matrix and Markdown/HTML reports.

Usage:  python -m evaluation.evaluate [--docs]
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import shutil
import time
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from sklearn.metrics import confusion_matrix, precision_recall_fscore_support

from nova_bot.nlu import OUT_OF_SCOPE, IntentClassifier, default_classifier

ROOT = Path(__file__).resolve().parent.parent
EVAL_FILE = ROOT / "data" / "eval_utterances.csv"
REPORTS_DIR = ROOT / "reports"
DOCS_DIR = ROOT / "docs"

LABELS = [
    "check_balance", "bill_due_date", "buy_bundle", "top_up", "roaming_info",
    "report_outage", "talk_to_agent", "greet", "goodbye", OUT_OF_SCOPE,
]  # fmt: skip


@dataclass
class Row:
    text: str
    expected: str
    category: str
    predicted: str = ""
    confidence: float = 0.0
    latency_ms: float = 0.0

    @property
    def correct(self) -> bool:
        return self.predicted == self.expected


@dataclass
class EvalResult:
    rows: list[Row]
    accuracy: float = 0.0
    macro_f1: float = 0.0
    in_scope_accuracy: float = 0.0
    oos_recall: float = 0.0
    false_reject_rate: float = 0.0
    p95_latency_ms: float = 0.0
    per_intent: dict[str, dict[str, float]] = field(default_factory=dict)
    per_category: dict[str, dict[str, float]] = field(default_factory=dict)
    matrix: list[list[int]] = field(default_factory=list)

    @property
    def errors(self) -> list[Row]:
        return [r for r in self.rows if not r.correct]

    def summary(self) -> dict:
        data = asdict(self)
        data.pop("rows")
        data["total"] = len(self.rows)
        data["errors"] = len(self.errors)
        return data


def load_eval_set(path: Path = EVAL_FILE) -> list[Row]:
    with path.open(encoding="utf-8", newline="") as handle:
        return [Row(r["text"], r["intent"], r["category"]) for r in csv.DictReader(handle)]


def _ratio(numerator: int, denominator: int) -> float:
    return round(numerator / denominator, 4) if denominator else 0.0


def run_evaluation(classifier: IntentClassifier | None = None, rows: list[Row] | None = None) -> EvalResult:
    classifier = classifier or default_classifier()
    rows = rows if rows is not None else load_eval_set()
    for row in rows:
        start = time.perf_counter()
        prediction = classifier.predict(row.text)
        row.latency_ms = (time.perf_counter() - start) * 1000
        row.predicted, row.confidence = prediction.intent, prediction.confidence

    expected = [r.expected for r in rows]
    predicted = [r.predicted for r in rows]
    precision, recall, f1, support = precision_recall_fscore_support(
        expected, predicted, labels=LABELS, zero_division=0
    )
    in_scope = [r for r in rows if r.expected != OUT_OF_SCOPE]
    oos = [r for r in rows if r.expected == OUT_OF_SCOPE]
    latencies = sorted(r.latency_ms for r in rows)

    by_category: dict[str, list[Row]] = defaultdict(list)
    for row in rows:
        by_category[row.category].append(row)

    return EvalResult(
        rows=rows,
        accuracy=_ratio(sum(r.correct for r in rows), len(rows)),
        macro_f1=round(float(f1.mean()), 4),
        in_scope_accuracy=_ratio(sum(r.correct for r in in_scope), len(in_scope)),
        oos_recall=_ratio(sum(r.correct for r in oos), len(oos)),
        false_reject_rate=_ratio(sum(r.predicted == OUT_OF_SCOPE for r in in_scope), len(in_scope)),
        p95_latency_ms=round(latencies[int(0.95 * (len(latencies) - 1))], 3) if latencies else 0.0,
        per_intent={
            label: {
                "precision": round(float(p), 4),
                "recall": round(float(r), 4),
                "f1": round(float(f), 4),
                "support": int(s),
            }
            for label, p, r, f, s in zip(LABELS, precision, recall, f1, support, strict=False)
        },
        per_category={
            name: {"accuracy": _ratio(sum(r.correct for r in group), len(group)), "support": len(group)}
            for name, group in sorted(by_category.items())
        },
        matrix=confusion_matrix(expected, predicted, labels=LABELS).tolist(),
    )


# ------------------------------------------------------------------ reporting
def plot_confusion_matrix(result: EvalResult, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap

    # Single-hue sequential ramp (light = few, dark = many), row-normalised so
    # every intent is judged by recall regardless of how many examples it has.
    cmap = LinearSegmentedColormap.from_list(
        "seq_blue", ["#f7f9fc", "#cde2fb", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b"]
    )
    counts = result.matrix
    shares = [[c / max(sum(row), 1) for c in row] for row in counts]

    fig, ax = plt.subplots(figsize=(9, 7.5), dpi=150)
    ax.imshow(shares, cmap=cmap, vmin=0, vmax=1)
    ax.set_xticks(range(len(LABELS)), LABELS, rotation=40, ha="right", fontsize=9, color="#3d3d3a")
    ax.set_yticks(range(len(LABELS)), LABELS, fontsize=9, color="#3d3d3a")
    ax.set_xlabel("Predicted intent", fontsize=10, color="#3d3d3a")
    ax.set_ylabel("Expected intent", fontsize=10, color="#3d3d3a")
    ax.set_title(
        f"Intent confusion matrix  (n={len(result.rows)}, accuracy {result.accuracy:.1%})",
        fontsize=12,
        color="#1f1f1d",
        loc="left",
    )
    for i, row in enumerate(counts):
        for j, value in enumerate(row):
            if value:
                ink = "#ffffff" if shares[i][j] > 0.55 else "#1f1f1d"
                ax.text(j, i, str(value), ha="center", va="center", fontsize=9, color=ink)
    # 2px white gaps between cells keep neighbouring values readable.
    ax.set_xticks([x - 0.5 for x in range(1, len(LABELS))], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, len(LABELS))], minor=True)
    ax.grid(which="minor", color="#ffffff", linewidth=2)
    ax.tick_params(which="both", length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.tight_layout()
    fig.savefig(path, facecolor="#ffffff")
    plt.close(fig)


def _pct(value: float) -> str:
    return f"{value:.1%}"


def render_markdown(result: EvalResult, generated: str) -> str:
    lines = [
        "# Nova Telecom bot - NLU evaluation report",
        "",
        f"Generated {generated} from `data/eval_utterances.csv` ({len(result.rows)} labelled utterances, "
        "none of them in the training data).",
        "",
        "## Headline metrics",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Overall accuracy | {_pct(result.accuracy)} |",
        f"| Macro F1 | {result.macro_f1:.3f} |",
        f"| In-scope accuracy | {_pct(result.in_scope_accuracy)} |",
        f"| Out-of-scope recall | {_pct(result.oos_recall)} |",
        f"| False-reject rate (in-scope sent to fallback) | {_pct(result.false_reject_rate)} |",
        f"| p95 classification latency | {result.p95_latency_ms:.2f} ms |",
        "",
        "## Accuracy by utterance category",
        "",
        "| Category | Accuracy | Utterances |",
        "|---|---|---|",
    ]
    lines += [f"| {name} | {_pct(m['accuracy'])} | {m['support']} |" for name, m in result.per_category.items()]
    lines += ["", "## Per-intent precision / recall / F1", "", "| Intent | Precision | Recall | F1 | Support |"]
    lines += ["|---|---|---|---|---|"]
    lines += [
        f"| {label} | {m['precision']:.2f} | {m['recall']:.2f} | {m['f1']:.2f} | {m['support']} |"
        for label, m in result.per_intent.items()
    ]
    lines += ["", "## Confusion matrix", "", "![Confusion matrix](confusion_matrix.png)", ""]
    lines += [f"## Misclassified utterances ({len(result.errors)})", ""]
    lines += ["| Utterance | Category | Expected | Predicted | Confidence |", "|---|---|---|---|---|"]
    lines += [
        f"| {r.text.replace('|', '/')} | {r.category} | {r.expected} | {r.predicted} | {r.confidence:.2f} |"
        for r in result.errors
    ]
    return "\n".join(lines) + "\n"


def render_html(result: EvalResult, generated: str) -> str:
    def table(headers: list[str], rows: list[list[str]]) -> str:
        head = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
        body = "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in row) + "</tr>" for row in rows)
        return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"

    tiles = [
        ("Overall accuracy", _pct(result.accuracy)),
        ("Macro F1", f"{result.macro_f1:.3f}"),
        ("Out-of-scope recall", _pct(result.oos_recall)),
        ("False-reject rate", _pct(result.false_reject_rate)),
        ("p95 latency", f"{result.p95_latency_ms:.2f} ms"),
    ]
    tile_html = "".join(
        f'<div class="tile"><div class="label">{html.escape(k)}</div><div class="value">{v}</div></div>'
        for k, v in tiles
    )
    categories = table(
        ["Category", "Accuracy", "Utterances"],
        [[n, _pct(m["accuracy"]), m["support"]] for n, m in result.per_category.items()],
    )
    intents = table(
        ["Intent", "Precision", "Recall", "F1", "Support"],
        [[k, f"{m['precision']:.2f}", f"{m['recall']:.2f}", f"{m['f1']:.2f}", m["support"]]
         for k, m in result.per_intent.items()],
    )  # fmt: skip
    errors = table(
        ["Utterance", "Category", "Expected", "Predicted", "Confidence"],
        [[r.text, r.category, r.expected, r.predicted, f"{r.confidence:.2f}"] for r in result.errors],
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>NLU Evaluation Report</title>
<style>
:root {{ --bg:#fafaf8; --surface:#ffffff; --ink:#1f1f1d; --muted:#6b6b66; --line:#e4e3de; --accent:#256abf; }}
@media (prefers-color-scheme: dark) {{
  :root {{ --bg:#191917; --surface:#232321; --ink:#ececea; --muted:#a3a29c; --line:#383835; --accent:#6da7ec; }}
}}
body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.5 system-ui, sans-serif; }}
main {{ max-width:960px; margin:0 auto; padding:24px 16px 48px; }}
h1 {{ font-size:1.5rem; margin:0 0 4px; }} h2 {{ font-size:1.1rem; margin:32px 0 8px; }}
p.meta {{ color:var(--muted); margin:0 0 16px; }}
.tiles {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:12px; }}
.tile {{ background:var(--surface); border:1px solid var(--line); border-radius:8px; padding:12px 14px; }}
.tile .label {{ color:var(--muted); font-size:.8rem; }} .tile .value {{ font-size:1.4rem; font-weight:600; }}
.scroll {{ overflow-x:auto; }}
table {{ border-collapse:collapse; width:100%; background:var(--surface); font-size:.9rem; }}
th, td {{ border-bottom:1px solid var(--line); padding:6px 10px; text-align:left; }}
th {{ color:var(--muted); font-weight:600; }}
img {{ max-width:100%; height:auto; border:1px solid var(--line); border-radius:8px; background:#fff; }}
</style></head>
<body><main>
<h1>Nova Telecom bot &middot; NLU evaluation</h1>
<p class="meta">Generated {generated} &middot; {len(result.rows)} labelled utterances not seen in training</p>
<div class="tiles">{tile_html}</div>
<h2>Accuracy by utterance category</h2><div class="scroll">{categories}</div>
<h2>Per-intent metrics</h2><div class="scroll">{intents}</div>
<h2>Confusion matrix</h2><img src="confusion_matrix.png" alt="Confusion matrix of expected versus predicted intents">
<h2>Misclassified utterances ({len(result.errors)})</h2><div class="scroll">{errors}</div>
</main></body></html>
"""


def write_reports(result: EvalResult, out_dir: Path = REPORTS_DIR, docs_dir: Path | None = None) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    generated = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    plot_confusion_matrix(result, out_dir / "confusion_matrix.png")
    (out_dir / "evaluation_report.md").write_text(render_markdown(result, generated), encoding="utf-8")
    (out_dir / "evaluation_report.html").write_text(render_html(result, generated), encoding="utf-8")
    (out_dir / "metrics.json").write_text(json.dumps(result.summary(), indent=2), encoding="utf-8")
    if docs_dir:
        docs_dir.mkdir(parents=True, exist_ok=True)
        for name in ("confusion_matrix.png", "evaluation_report.md"):
            shutil.copy2(out_dir / name, docs_dir / name)
    return out_dir / "evaluation_report.html"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--docs", action="store_true", help="also copy the report and image into docs/")
    args = parser.parse_args()
    result = run_evaluation()
    report = write_reports(result, docs_dir=DOCS_DIR if args.docs else None)
    print(json.dumps({k: v for k, v in result.summary().items() if not isinstance(v, dict | list)}, indent=2))
    print(f"Report: {report}")


if __name__ == "__main__":
    main()
