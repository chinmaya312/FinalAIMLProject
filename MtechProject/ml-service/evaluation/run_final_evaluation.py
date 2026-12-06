"""
Final-dissertation evaluation harness.

Extends run_evaluation.py (single 80-case run) into a statistically more
defensible experiment:

  * Multiple random seeds, larger test sets (a fresh train / validation /
    test draw per seed) -> mean and standard deviation instead of one number.
  * Separate generalisation slices: word-reordering and partial-name variants
    (never seen in training) versus character-level variants (seen types).
  * Decision thresholds chosen on a VALIDATION split (not by inspection), for
    all three methods, reported next to the original fixed thresholds.
  * Pooled bootstrap 95% confidence intervals and paired bootstrap differences
    (ML hybrid minus baseline / rule-based hybrid).
  * Feature ablation for the ML hybrid.
  * Precision-recall curves and average precision.
  * Runs per embedding backend (sentence-transformers and the offline TF-IDF
    fallback) so the contribution of the embedding itself can be shown.

All data are synthetic. Results are internal-validity checks on matching
behaviour, NOT validated performance on real OFAC cases.

Run (from ml-service/):
    python evaluation/run_final_evaluation.py                  # 10 seeds, tfidf + sbert if available
    python evaluation/run_final_evaluation.py --backends sbert --seeds 10
    python evaluation/run_final_evaluation.py --quick           # 3 seeds, smoke test

Outputs are written to evaluation/results/.
"""
from __future__ import annotations

import argparse
import csv
import random
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "data"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import generate_datasets as gd  # noqa: E402
from run_evaluation import country_risk_boost, top_similarity_baseline  # noqa: E402

from app.services.classifier import new_logistic_model  # noqa: E402
from app.services.embedding_backend import load_embedder  # noqa: E402
from app.services.features import FEATURE_NAMES, extract_features  # noqa: E402
from app.services.ofac_loader import load_ofac_seed  # noqa: E402

OUT_DIR = Path(__file__).resolve().parent / "results"
FIXED = {"baseline": 80.0, "rule": 45.0, "ml": 0.40}  # thresholds used in the original evaluation
METHODS = {"baseline": "Baseline (difflib)", "rule": "Rule-based hybrid", "ml": "ML hybrid (proposed)"}
SLICES = ["reorder", "partial", "unseen_all", "char_seen"]
SLICE_LABEL = {
    "reorder": "Word reordering (unseen)",
    "partial": "Partial name (unseen)",
    "unseen_all": "All unseen variants",
    "char_seen": "Character edits (seen types)",
}

# ---------------------------------------------------------------------------
# Synthetic data (larger clean-name pool than the original generator)
# ---------------------------------------------------------------------------
_ADJ = ["Blue", "Golden", "Silver", "Crimson", "Northern", "Eastern", "Pacific", "Atlas", "Summit", "Harbor",
        "Maple", "Orchid", "Granite", "Willow", "Zenith", "Aurora", "Cobalt", "Ember", "Juniper", "Lotus"]
_NOUN = ["Ridge", "Valley", "Point", "Bay", "Field", "Crest", "Park", "Gate", "Works", "Forge", "Mills", "Grove"]
_BIZ = ["Trading", "Logistics", "Foods", "Textiles", "Analytics", "Systems", "Partners", "Retail", "Capital",
        "Energy", "Software", "Freight", "Metals", "Pharma", "Media"]
_SUF = ["LLC", "Ltd", "Inc", "Co", "GmbH", ""]
_CTRY = ["US", "UK", "DE", "IN", "SG", "JP", "CA", "AU", "FR", "NL", "AE", "BR", "ZA"]


def synthetic_clean_pool(rng: random.Random, n: int) -> list[tuple[str, str]]:
    seen: set[str] = set()
    pool: list[tuple[str, str]] = []
    while len(pool) < n:
        name = f"{rng.choice(_ADJ)} {rng.choice(_NOUN)} {rng.choice(_BIZ)} {rng.choice(_SUF)}".strip()
        if name not in seen:
            seen.add(name)
            pool.append((name, rng.choice(_CTRY)))
    return pool


def build_splits(seed: int, variants: int) -> dict[str, list[dict]]:
    pool_rng = random.Random(seed + 7)
    clean_pool = gd.CLEAN_NAMES + synthetic_clean_pool(pool_rng, 160)

    def make(split_seed: int, styles: list[int], v: int, hard_pool, hard_fraction, n_neg=None, tag="x"):
        rng = random.Random(split_seed)
        pos = gd.generate_rows(rng, styles=styles, variants_per_entity=v)
        for r in pos:
            r["slice"] = tag
        return rng, pos

    # Train: character-level variants only (as in the original design)
    rng, pos = make(seed, [0, 1, 2, 3], variants, None, None, tag="train_pos")
    neg = gd.generate_clean_rows(rng, clean_pool, count=len(pos), hard_pool=gd.HARD_NEGATIVES_TRAIN, hard_fraction=0.35)
    train = pos + neg

    # Validation: same distribution as train, different draw (threshold selection)
    rng, pos = make(seed + 1000, [0, 1, 2, 3], variants, None, None, tag="val_pos")
    neg = gd.generate_clean_rows(rng, clean_pool, count=len(pos), hard_pool=gd.HARD_NEGATIVES_TRAIN, hard_fraction=0.35)
    val = pos + neg

    # Test: unseen variation types, disjoint hard negatives
    rng_t = random.Random(seed + 2000)
    reorder = gd.generate_rows(rng_t, styles=[4], variants_per_entity=variants)
    partial = gd.generate_rows(rng_t, styles=[5], variants_per_entity=variants)
    char_seen = gd.generate_rows(random.Random(seed + 3000), styles=[0, 1, 2, 3], variants_per_entity=variants)
    for r in reorder:
        r["slice"] = "reorder"
    for r in partial:
        r["slice"] = "partial"
    for r in char_seen:
        r["slice"] = "char_seen"
    neg_test = gd.generate_clean_rows(
        rng_t, clean_pool, count=len(reorder) + len(partial),
        hard_pool=gd.HARD_NEGATIVES_TEST, hard_fraction=0.5,
    )
    for r in neg_test:
        r["slice"] = "negative"
    return {"train": train, "val": val, "test": reorder + partial + char_seen + neg_test}


# ---------------------------------------------------------------------------
# Feature / score computation
# ---------------------------------------------------------------------------
def featurize(rows: list[dict], entries, embedder) -> dict[str, np.ndarray]:
    X, base, rule, y, sl = [], [], [], [], []
    for r in rows:
        fr = extract_features(r["receiverName"], r["receiverCountry"], float(r["amount"]), entries, embedder)
        X.append(fr.as_vector())
        sim = top_similarity_baseline(r["receiverName"], entries)
        base.append(sim)
        boost = 10.0 if float(r["amount"]) >= 10000 else 0.0
        rule.append(min(99.0, 0.65 * sim + country_risk_boost(r["receiverCountry"]) + boost))
        y.append(int(r["label"]))
        sl.append(r.get("slice", ""))
    return {"X": np.array(X, dtype=float), "baseline": np.array(base), "rule": np.array(rule),
            "y": np.array(y), "slice": np.array(sl)}


def confusion_metrics(y: np.ndarray, pred: np.ndarray) -> dict[str, float]:
    tp = int(((y == 1) & (pred == 1)).sum())
    fp = int(((y == 0) & (pred == 1)).sum())
    tn = int(((y == 0) & (pred == 0)).sum())
    fn = int(((y == 1) & (pred == 0)).sum())
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return {"tp": tp, "fp": fp, "tn": tn, "fn": fn, "precision": p, "recall": r, "f1": f1,
            "fpr": fp / (fp + tn) if fp + tn else 0.0, "review_rate": (tp + fp) / len(y) if len(y) else 0.0}


def pick_threshold(y: np.ndarray, score: np.ndarray, grid: np.ndarray) -> float:
    """Threshold maximising F1 on validation; ties resolved toward fewer flags."""
    best_t, best_f1 = float(grid[0]), -1.0
    for t in grid:
        f1 = confusion_metrics(y, (score >= t).astype(int))["f1"]
        if f1 >= best_f1:  # grid ascending -> later (higher) threshold wins ties
            best_t, best_f1 = float(t), f1
    return best_t


GRIDS = {"baseline": np.arange(40, 100.5, 1.0), "rule": np.arange(20, 99.5, 1.0), "ml": np.arange(0.05, 0.951, 0.01)}


def slice_mask(test: dict, name: str) -> np.ndarray:
    s = test["slice"]
    if name == "unseen_all":
        pos = np.isin(s, ["reorder", "partial"])
    else:
        pos = s == name
    return pos | (s == "negative")


# ---------------------------------------------------------------------------
def run_backend(backend: str, seeds: list[int], variants: int, entries) -> dict:
    corpus = [t for e in entries for t in [e.name, *e.aliases]]
    embedder = load_embedder(corpus, backend=backend)
    print(f"\n=== Backend: {embedder.backend_name} ===")

    seed_rows: list[dict] = []
    ablation_rows: list[dict] = []
    coef_rows: list[list[float]] = []
    pooled = {k: [] for k in ("y", "baseline", "rule", "ml", "mask_unseen")}

    for seed in seeds:
        splits = build_splits(seed, variants)
        tr, va, te = (featurize(splits[k], entries, embedder) for k in ("train", "val", "test"))

        model = new_logistic_model().fit(tr["X"], tr["y"])
        coef_rows.append(model.coef_[0].tolist() + [float(model.intercept_[0])])
        ml_val = model.predict_proba(va["X"])[:, 1]
        ml_te = model.predict_proba(te["X"])[:, 1]

        scores_val = {"baseline": va["baseline"], "rule": va["rule"], "ml": ml_val}
        scores_te = {"baseline": te["baseline"], "rule": te["rule"], "ml": ml_te}
        tuned = {m: pick_threshold(va["y"], scores_val[m], GRIDS[m]) for m in METHODS}

        for mode, thr in (("fixed", FIXED), ("tuned", tuned)):
            for m in METHODS:
                for sl in SLICES:
                    mask = slice_mask(te, sl)
                    res = confusion_metrics(te["y"][mask], (scores_te[m][mask] >= thr[m]).astype(int))
                    seed_rows.append({"backend": embedder.backend_name, "seed": seed, "threshold_mode": mode,
                                      "method": m, "slice": sl, "threshold": thr[m], **res})

        # Ablation (fixed 0.40 threshold, all unseen variants)
        mask = slice_mask(te, "unseen_all")
        subsets = {"all four features": list(range(4))}
        for i, name in enumerate(FEATURE_NAMES):
            subsets[f"without {name}"] = [j for j in range(4) if j != i]
        subsets["embedding_similarity only"] = [1]
        subsets["baseline_similarity only"] = [0]
        for label, cols in subsets.items():
            mdl = new_logistic_model().fit(tr["X"][:, cols], tr["y"])
            pred = (mdl.predict_proba(te["X"][mask][:, cols])[:, 1] >= FIXED["ml"]).astype(int)
            ablation_rows.append({"backend": embedder.backend_name, "seed": seed, "variant": label,
                                  **confusion_metrics(te["y"][mask], pred)})

        # pooled arrays on "unseen_all" for bootstrap and PR curves
        pooled["y"].append(te["y"][mask])
        for m in METHODS:
            pooled[m].append(scores_te[m][mask])
        print(f"  seed {seed}: train={len(splits['train'])} val={len(splits['val'])} test={len(splits['test'])} "
              f"tuned thresholds={ {k: round(v, 2) for k, v in tuned.items()} }")

    return {"backend": embedder.backend_name, "seed_rows": seed_rows, "ablation": ablation_rows,
            "coefs": np.array(coef_rows), "pooled": {k: np.concatenate(v) for k, v in pooled.items() if v and k != "mask_unseen"}}


# ---------------------------------------------------------------------------
# Aggregation and reporting
# ---------------------------------------------------------------------------
def ms(values) -> str:
    v = np.asarray(values, dtype=float)
    return f"{v.mean():.3f} ± {v.std(ddof=1) if len(v) > 1 else 0.0:.3f}"


def bootstrap(pooled: dict, n_boot: int = 1000, seed: int = 0) -> dict:
    y = pooled["y"]
    preds = {m: (pooled[m] >= FIXED[m]).astype(int) for m in METHODS}
    rng = np.random.default_rng(seed)
    n = len(y)
    stats = {m: {k: [] for k in ("precision", "recall", "f1", "fpr")} for m in METHODS}
    diffs = {(a, b): {k: [] for k in ("recall", "f1", "fpr")} for a, b in (("ml", "baseline"), ("ml", "rule"))}
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        cm = {m: confusion_metrics(y[idx], preds[m][idx]) for m in METHODS}
        for m in METHODS:
            for k in stats[m]:
                stats[m][k].append(cm[m][k])
        for (a, b) in diffs:
            for k in diffs[(a, b)]:
                diffs[(a, b)][k].append(cm[a][k] - cm[b][k])
    ci = lambda arr: (float(np.percentile(arr, 2.5)), float(np.percentile(arr, 97.5)))  # noqa: E731
    return {"stats": {m: {k: ci(v) for k, v in d.items()} for m, d in stats.items()},
            "diffs": {f"{a} - {b}": {k: ci(v) for k, v in d.items()} for (a, b), d in diffs.items()}}


def write_pr_curve(pooled: dict, path: Path, title: str) -> dict[str, float]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from sklearn.metrics import average_precision_score, precision_recall_curve

    ap = {}
    plt.figure(figsize=(6, 4.5))
    for m, label in METHODS.items():
        p, r, _ = precision_recall_curve(pooled["y"], pooled[m])
        ap[m] = float(average_precision_score(pooled["y"], pooled[m]))
        plt.plot(r, p, label=f"{label} (AP={ap[m]:.3f})")
    plt.xlabel("Recall")
    plt.ylabel("Precision")
    plt.title(title)
    plt.ylim(0, 1.02)
    plt.grid(alpha=0.3)
    plt.legend(loc="lower left", fontsize=8)
    plt.tight_layout()
    plt.savefig(path, dpi=150)
    plt.close()
    return ap


def report(results: list[dict], seeds: list[int], variants: int) -> str:
    lines = ["# Final Evaluation Report", "",
             f"Seeds: {len(seeds)} ({seeds[0]}..{seeds[-1]}) · variants per entity: {variants} · "
             "all data synthetic (20-entity fictional watchlist).", "",
             "These are internal-validity checks on matching behaviour, not validated performance on real OFAC cases.", ""]
    for res in results:
        b = res["backend"]
        rows = res["seed_rows"]
        lines += [f"## Embedding backend: {b}", ""]
        for mode in ("fixed", "tuned"):
            title = ("Original fixed thresholds (baseline ≥ 80, rule ≥ 45, ML ≥ 0.40)" if mode == "fixed"
                     else "Thresholds chosen on a validation split (max F1)")
            lines += [f"### {title} — mean ± sd over seeds", ""]
            if mode == "tuned":
                lines += ["_Note: the validation split contains only character-level variants (the types seen in "
                          "training), so thresholds tuned on it can be too strict for unseen variation types. "
                          "This is a genuine limitation of threshold selection under distribution shift._", ""]
            for sl in SLICES:
                lines += [f"**{SLICE_LABEL[sl]}**", "",
                          "| Method | Precision | Recall | F1 | FPR | Review rate |", "|---|---|---|---|---|---|"]
                for m, label in METHODS.items():
                    sel = [r for r in rows if r["threshold_mode"] == mode and r["method"] == m and r["slice"] == sl]
                    lines.append(f"| {label} | " + " | ".join(
                        ms([r[k] for r in sel]) for k in ("precision", "recall", "f1", "fpr", "review_rate")) + " |")
                lines.append("")
            if mode == "tuned":
                lines += ["Mean selected thresholds: " + ", ".join(
                    f"{METHODS[m]} = {np.mean([r['threshold'] for r in rows if r['threshold_mode'] == 'tuned' and r['method'] == m]):.2f}"
                    for m in METHODS), ""]
        bs = res["bootstrap"]
        lines += ["### Pooled bootstrap 95% CIs (unseen variants, fixed thresholds)", "",
                  "| Method | Precision | Recall | F1 | FPR |", "|---|---|---|---|---|"]
        for m, label in METHODS.items():
            lines.append(f"| {label} | " + " | ".join(
                f"[{bs['stats'][m][k][0]:.3f}, {bs['stats'][m][k][1]:.3f}]" for k in ("precision", "recall", "f1", "fpr")) + " |")
        lines += ["", "Paired differences (an interval excluding 0 indicates a reliable difference):", "",
                  "| Comparison | Δ Recall | Δ F1 | Δ FPR |", "|---|---|---|---|"]
        for name, d in bs["diffs"].items():
            lines.append(f"| {name} | " + " | ".join(f"[{d[k][0]:+.3f}, {d[k][1]:+.3f}]" for k in ("recall", "f1", "fpr")) + " |")
        lines += ["", "Average precision (unseen variants): " + ", ".join(
            f"{METHODS[m]} = {res['ap'][m]:.3f}" for m in METHODS), "",
            "### Feature ablation (ML hybrid, unseen variants, threshold 0.40)", "",
            "| Features | Recall | F1 | FPR |", "|---|---|---|---|"]
        for v in dict.fromkeys(r["variant"] for r in res["ablation"]):
            sel = [r for r in res["ablation"] if r["variant"] == v]
            lines.append(f"| {v} | " + " | ".join(ms([r[k] for r in sel]) for k in ("recall", "f1", "fpr")) + " |")
        mean_c = res["coefs"].mean(axis=0)
        lines += ["", "### Mean learned coefficients (log-odds per unit feature)", "",
                  "| " + " | ".join(FEATURE_NAMES + ["intercept"]) + " |", "|" + "---|" * (len(FEATURE_NAMES) + 1),
                  "| " + " | ".join(f"{c:+.2f}" for c in mean_c) + " |", ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seeds", type=int, default=10)
    parser.add_argument("--variants", type=int, default=5, help="variants per entity per test slice")
    parser.add_argument("--backends", default="tfidf,sbert")
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    n_seeds = 3 if args.quick else args.seeds
    seeds = list(range(42, 42 + n_seeds))

    entries = load_ofac_seed(ROOT / "data" / "ofac_seed.csv")
    OUT_DIR.mkdir(exist_ok=True)
    results = []
    for backend in [b.strip() for b in args.backends.split(",") if b.strip()]:
        try:
            res = run_backend(backend, seeds, args.variants, entries)
        except RuntimeError as error:
            print(f"Skipping backend '{backend}': {error}")
            continue
        res["bootstrap"] = bootstrap(res["pooled"])
        tag = "sbert" if backend == "sbert" else "tfidf"
        res["ap"] = write_pr_curve(res["pooled"], OUT_DIR / f"pr_curve_{tag}.png",
                                   f"Precision-recall, unseen variants ({tag})")
        with (OUT_DIR / f"seed_metrics_{tag}.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(res["seed_rows"][0]))
            w.writeheader()
            w.writerows(res["seed_rows"])
        results.append(res)

    if not results:
        sys.exit("No backend could be evaluated.")
    text = report(results, seeds, args.variants)
    (OUT_DIR / "FINAL_EVALUATION.md").write_text(text, encoding="utf-8")
    print(f"\nWrote {OUT_DIR / 'FINAL_EVALUATION.md'}")


if __name__ == "__main__":
    main()
