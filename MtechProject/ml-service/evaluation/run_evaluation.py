"""
Evaluation harness for the dissertation's "Results and Analysis" section.

Compares three matching strategies on the held-out evaluation set
(evaluation/test_cases.csv), which is disjoint from the classifier's
training data (data/training_cases.csv) -- see data/generate_datasets.py
for how the two sets were generated:

  1. Baseline            - deterministic string-similarity threshold (difflib)
  2. Rule-based Hybrid    - the project's original hand-tuned formula
                            (similarity + country + amount, fixed thresholds)
  3. ML Hybrid (proposed) - embedding similarity + logistic regression
                            classifier trained on labeled examples

This script reuses the actual `app.services` modules (not a re-implementation),
so the evaluated behavior is guaranteed identical to what the running
/screen endpoint does -- no train/serve or eval/serve drift.

Run: python evaluation/run_evaluation.py
"""
from __future__ import annotations

import csv
import sys
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services.classifier import train_classifier  # noqa: E402
from app.services.embedding_backend import load_embedder  # noqa: E402
from app.services.features import extract_features, normalize_name  # noqa: E402
from app.services.ofac_loader import OfacEntry, load_ofac_seed  # noqa: E402

OFAC_SEED_PATH = ROOT / "data" / "ofac_seed.csv"
TRAINING_DATA_PATH = ROOT / "data" / "training_cases.csv"
TEST_CASES_PATH = Path(__file__).resolve().parent / "test_cases.csv"


@dataclass(frozen=True)
class TestCase:
    transaction_id: str
    receiver_name: str
    receiver_country: str
    amount: float
    expected_review: int


def load_test_cases(path: Path) -> list[TestCase]:
    cases: list[TestCase] = []
    with path.open(mode="r", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            cases.append(
                TestCase(
                    transaction_id=(row.get("transactionId") or "").strip(),
                    receiver_name=(row.get("receiverName") or "").strip(),
                    receiver_country=(row.get("receiverCountry") or "").strip(),
                    amount=float(row.get("amount") or 0),
                    expected_review=int(row.get("expectedReview") or 0),
                )
            )
    return cases


def top_similarity_baseline(receiver_name: str, entries: list[OfacEntry]) -> float:
    """Original difflib-only baseline (kept standalone/unchanged as the
    fixed reference point so historical comparisons stay valid)."""
    receiver = normalize_name(receiver_name)
    best = 0.0
    for entry in entries:
        best_entry_score = SequenceMatcher(None, receiver, normalize_name(entry.name)).ratio() * 100
        for alias in entry.aliases:
            alias_score = SequenceMatcher(None, receiver, normalize_name(alias)).ratio() * 100
            best_entry_score = max(best_entry_score, alias_score)
        best = max(best, best_entry_score)
    return best


def country_risk_boost(country: str) -> float:
    elevated = {"IR", "IRAN", "SY", "SYRIA", "KP", "NORTH KOREA", "RU", "RUSSIA"}
    return 25.0 if country.strip().upper() in elevated else 0.0


def baseline_predict(case: TestCase, entries: list[OfacEntry]) -> int:
    similarity = top_similarity_baseline(case.receiver_name, entries)
    return 1 if similarity >= 80.0 else 0


def rule_based_hybrid_predict(case: TestCase, entries: list[OfacEntry]) -> int:
    """The project's original hand-tuned formula, kept as a second
    reference point to show why a learned model was needed."""
    similarity = top_similarity_baseline(case.receiver_name, entries)
    amount_boost = 10.0 if case.amount >= 10000 else 0.0
    score = min(99.0, (0.65 * similarity) + country_risk_boost(case.receiver_country) + amount_boost)
    return 1 if score >= 45.0 else 0


def metrics(expected: list[int], predicted: list[int]) -> dict[str, float]:
    tp = sum(1 for e, p in zip(expected, predicted) if e == 1 and p == 1)
    fp = sum(1 for e, p in zip(expected, predicted) if e == 0 and p == 1)
    tn = sum(1 for e, p in zip(expected, predicted) if e == 0 and p == 0)
    fn = sum(1 for e, p in zip(expected, predicted) if e == 1 and p == 0)

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    accuracy = (tp + tn) / len(expected) if expected else 0.0
    false_positive_rate = fp / (fp + tn) if (fp + tn) else 0.0
    review_rate = (tp + fp) / len(expected) if expected else 0.0

    return {
        "tp": float(tp), "fp": float(fp), "tn": float(tn), "fn": float(fn),
        "precision": precision, "recall": recall, "f1": f1, "accuracy": accuracy,
        "false_positive_rate": false_positive_rate, "review_rate": review_rate,
    }


def print_report(name: str, result: dict[str, float]) -> None:
    print(f"\n{name}")
    print("-" * len(name))
    print(f"TP={int(result['tp'])} FP={int(result['fp'])} TN={int(result['tn'])} FN={int(result['fn'])}")
    print(f"Precision: {result['precision']:.3f}")
    print(f"Recall: {result['recall']:.3f}")
    print(f"F1 Score: {result['f1']:.3f}")
    print(f"Accuracy: {result['accuracy']:.3f}")
    print(f"False Positive Rate: {result['false_positive_rate']:.3f}")
    print(f"Review Rate: {result['review_rate']:.3f}")


def main() -> None:
    entries = load_ofac_seed(OFAC_SEED_PATH)
    cases = load_test_cases(TEST_CASES_PATH)
    expected = [case.expected_review for case in cases]

    print("OFAC Screening Evaluation")
    print("========================")
    print(f"Watchlist size: {len(entries)}")
    print(f"Held-out evaluation set size: {len(cases)}")

    # --- 1. Baseline ---------------------------------------------------
    baseline = [baseline_predict(case, entries) for case in cases]
    baseline_result = metrics(expected, baseline)
    print_report("1. Baseline (difflib similarity >= 80)", baseline_result)

    # --- 2. Rule-based hybrid (original formula) ------------------------
    rule_hybrid = [rule_based_hybrid_predict(case, entries) for case in cases]
    rule_hybrid_result = metrics(expected, rule_hybrid)
    print_report("2. Rule-based Hybrid (similarity + country + amount, fixed weights)", rule_hybrid_result)

    # --- 3. ML hybrid (embedding + trained classifier) -------------------
    corpus = [name for entry in entries for name in [entry.name, *entry.aliases]]
    embedder = load_embedder(corpus)
    print(f"\nEmbedding backend in use: {embedder.backend_name}")

    classifier = train_classifier(TRAINING_DATA_PATH, entries, embedder)
    print(f"Classifier trained on {classifier.training_size} labeled examples.")
    print("Learned coefficients:", {k: round(v, 3) for k, v in classifier.coefficients.items()})

    ml_hybrid_predictions: list[int] = []
    for case in cases:
        result = extract_features(case.receiver_name, case.receiver_country, case.amount, entries, embedder)
        probability = classifier.predict_proba(result.as_vector())
        ml_hybrid_predictions.append(1 if probability >= 0.40 else 0)  # ESCALATE_THRESHOLD or above

    ml_hybrid_result = metrics(expected, ml_hybrid_predictions)
    print_report("3. ML Hybrid - proposed (embedding similarity + logistic regression)", ml_hybrid_result)

    # --- Comparison summary ---------------------------------------------
    print("\nComparison Summary (ML Hybrid vs. Baseline)")
    print("--------------------------------------------")
    print(f"F1 delta:                 {ml_hybrid_result['f1'] - baseline_result['f1']:+.3f}")
    print(f"False positive rate delta:{ml_hybrid_result['false_positive_rate'] - baseline_result['false_positive_rate']:+.3f}"
          " (negative = improvement)")
    print(f"Recall delta:             {ml_hybrid_result['recall'] - baseline_result['recall']:+.3f}")

    print("\nComparison Summary (ML Hybrid vs. Rule-based Hybrid)")
    print("------------------------------------------------------")
    print(f"F1 delta:                 {ml_hybrid_result['f1'] - rule_hybrid_result['f1']:+.3f}")
    print(f"False positive rate delta:{ml_hybrid_result['false_positive_rate'] - rule_hybrid_result['false_positive_rate']:+.3f}"
          " (negative = improvement)")


if __name__ == "__main__":
    main()
