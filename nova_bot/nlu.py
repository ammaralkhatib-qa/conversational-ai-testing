"""Intent classifier: TF-IDF features + logistic regression, fully offline.

Character n-grams make the model tolerant of typos and Arabizi spellings;
word n-grams keep it precise on clean input. A confidence threshold turns
low-certainty predictions into ``out_of_scope`` so the dialogue layer can
fall back instead of guessing.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline

from nova_bot.normalizer import normalize
from nova_bot.pii import strip_phone_numbers

TRAINING_FILE = Path(__file__).parent / "data" / "training.yaml"
OUT_OF_SCOPE = "out_of_scope"
CONFIDENCE_THRESHOLD = 0.30


@dataclass(frozen=True)
class Prediction:
    intent: str
    confidence: float
    top_intent: str  # best guess before the threshold was applied


def load_training_data(path: Path = TRAINING_FILE) -> tuple[list[str], list[str]]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    texts, labels = [], []
    for intent, phrases in data.items():
        for phrase in phrases:
            texts.append(normalize(phrase))
            labels.append(intent)
    return texts, labels


class IntentClassifier:
    def __init__(self, threshold: float = CONFIDENCE_THRESHOLD) -> None:
        self.threshold = threshold
        self.pipeline = Pipeline(
            [
                (
                    "features",
                    FeatureUnion(
                        [
                            ("chars", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True)),
                            ("words", TfidfVectorizer(analyzer="word", ngram_range=(1, 2), sublinear_tf=True)),
                        ]
                    ),
                ),
                ("model", LogisticRegression(C=20, max_iter=2000)),
            ]
        )

    def fit(self, texts: list[str], labels: list[str]) -> IntentClassifier:
        self.pipeline.fit(texts, labels)
        return self

    @property
    def intents(self) -> list[str]:
        return list(self.pipeline.classes_)

    def predict(self, text: str) -> Prediction:
        cleaned = normalize(strip_phone_numbers(text))
        if not cleaned:
            return Prediction(OUT_OF_SCOPE, 0.0, OUT_OF_SCOPE)
        probabilities = self.pipeline.predict_proba([cleaned])[0]
        best = int(probabilities.argmax())
        intent, confidence = str(self.pipeline.classes_[best]), float(probabilities[best])
        final = intent if confidence >= self.threshold else OUT_OF_SCOPE
        return Prediction(final, round(confidence, 4), intent)


@lru_cache(maxsize=1)
def default_classifier() -> IntentClassifier:
    """Train once per process; training takes well under a second."""
    return IntentClassifier().fit(*load_training_data())
