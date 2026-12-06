"""
Supervised layer of the hybrid matcher.

Rather than a hand-picked linear formula with fixed thresholds, this trains
a logistic regression classifier on labeled examples (true sanctions
matches vs. clean transactions) using the shared feature extractor in
`features.py`. Logistic regression is used deliberately over a black-box
model: its coefficients are directly inspectable, which matters for the
audit/explainability requirement -- an analyst or regulator can see how
much each feature (name similarity, jurisdiction, amount) contributed to
a decision.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression

from app.services.embedding_backend import NameEmbedder
from app.services.features import FEATURE_NAMES, extract_features
from app.services.ofac_loader import OfacEntry


@dataclass(frozen=True)
class TrainingExample:
    receiver_name: str
    receiver_country: str
    amount: float
    label: int  # 1 = true match / should review, 0 = clean


@dataclass
class TrainedClassifier:
    model: LogisticRegression
    feature_names: list[str]
    coefficients: dict[str, float]
    intercept: float
    training_size: int

    def predict_proba(self, feature_vector: list[float]) -> float:
        probability = self.model.predict_proba([feature_vector])[0][1]
        return float(probability)

    def contributions(self, feature_vector: list[float]) -> dict[str, float]:
        """Per-feature contribution to the decision, in log-odds
        (coefficient x feature value). Together with the intercept these sum
        exactly to the model's logit, so the explanation is faithful rather
        than approximate."""
        return {
            name: float(self.coefficients[name] * value)
            for name, value in zip(self.feature_names, feature_vector)
        }


def new_logistic_model() -> LogisticRegression:
    """Single place that defines the model hyper-parameters (used by serving,
    evaluation and the ablation study)."""
    return LogisticRegression(max_iter=1000, class_weight="balanced")


def load_training_examples(csv_path: Path) -> list[TrainingExample]:
    examples: list[TrainingExample] = []
    if not csv_path.exists():
        return examples

    with csv_path.open(mode="r", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            examples.append(
                TrainingExample(
                    receiver_name=row["receiverName"],
                    receiver_country=row["receiverCountry"],
                    amount=float(row["amount"]),
                    label=int(row["label"]),
                )
            )
    return examples


def build_feature_matrix(
    examples: list[TrainingExample],
    entries: list[OfacEntry],
    embedder: NameEmbedder,
) -> tuple[np.ndarray, np.ndarray]:
    rows: list[list[float]] = []
    labels: list[int] = []

    for example in examples:
        result = extract_features(
            example.receiver_name, example.receiver_country, example.amount, entries, embedder
        )
        rows.append(result.as_vector())
        labels.append(example.label)

    return np.array(rows, dtype=np.float32), np.array(labels, dtype=np.int32)


def train_classifier(
    training_csv_path: Path,
    entries: list[OfacEntry],
    embedder: NameEmbedder,
) -> TrainedClassifier:
    examples = load_training_examples(training_csv_path)
    if len(examples) < 4 or len(set(example.label for example in examples)) < 2:
        raise ValueError(
            "Training dataset is too small or not both classes are represented; "
            "cannot train a supervised classifier."
        )

    X, y = build_feature_matrix(examples, entries, embedder)
    model = new_logistic_model()
    model.fit(X, y)

    coefficients = dict(zip(FEATURE_NAMES, model.coef_[0].tolist()))
    return TrainedClassifier(
        model=model,
        feature_names=FEATURE_NAMES,
        coefficients=coefficients,
        intercept=float(model.intercept_[0]),
        training_size=len(examples),
    )
