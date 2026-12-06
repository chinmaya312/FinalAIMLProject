"""
Model ladder: how much do richer features and non-linear models add over the
original 4-feature logistic regression?

  T1  Logistic regression, 4 features (original)
  T2a Logistic regression, rich features (embedding + 9 lexical + context)  [interpretable]
  T2b Gradient boosting, rich features                                      [non-linear, explained with Shapley values]
  ref Difflib baseline score and embedding-similarity-only score

Evaluation uses threshold-free metrics (average precision, ROC-AUC, recall at a
fixed false-positive rate) so that models with differently calibrated scores
are compared fairly, on slices of name variation the models never trained on.

    python evaluation/run_model_ladder.py --seeds 5 --watchlist-size 120
    python evaluation/run_model_ladder.py --backend sbert        # needs sentence-transformers

Data are synthetic and fictional: results are internal-validity checks only.
"""
from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import average_precision_score, roc_auc_score, roc_curve
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
for sub in ("", "data", "evaluation"):
    sys.path.insert(0, str(ROOT / sub))

import generate_datasets as gd  # noqa: E402
import scaled_watchlist as sw  # noqa: E402
from run_final_evaluation import synthetic_clean_pool  # noqa: E402

from app.services.classifier import new_logistic_model  # noqa: E402
from app.services.embedding_backend import load_embedder  # noqa: E402
from app.services.explain_shapley import shapley_values  # noqa: E402
from app.services.features import extract_features, normalize_name  # noqa: E402
from app.services.lexical_features import LEXICAL_FEATURE_NAMES, lexical_vector  # noqa: E402
from app.services.ofac_loader import OfacEntry  # noqa: E402

OUT_DIR = ROOT / "evaluation" / "results"
BASE_NAMES = ["baseline_similarity", "embedding_similarity", "jurisdiction_risk", "high_amount"]
RICH_NAMES = BASE_NAMES + ["embedding_gap"] + LEXICAL_FEATURE_NAMES
SLICES = {"reorder": "Word reordering (unseen)", "partial": "Partial name (unseen)",
          "unseen_all": "All unseen variants", "char_seen": "Character edits (seen types)"}


CROSS_ENCODER = None  # optional re-ranker (anything with .predict(list of (a, b)) -> scores)


def to_entries(entities):
    return [OfacEntry(name=e["name"], program=e["program"], country=e["country"], aliases=e["aliases"])
            for e in entities]


def decorrelate_context(rows, rng):
    """Remove the context shortcut: give clean payments the same country and
    amount distribution as true matches, so jurisdiction and amount cannot
    reveal the label and the model has to rely on the name."""
    pos = [r for r in rows if r["label"] == 1]
    for r in rows:
        if r["label"] == 0 and pos:
            donor = rng.choice(pos)
            r["receiverCountry"], r["amount"] = donor["receiverCountry"], donor["amount"]


def build_splits(seed, entities, variants, clean_pool, decorrelate=True, train_styles=(0, 1, 2, 3)):
    gd.WATCHLIST = entities  # generate_rows iterates this module-level list
    hard_train = sw.derive_hard_negatives(entities, random.Random(seed + 11), parity=0)
    hard_test = sw.derive_hard_negatives(entities, random.Random(seed + 12), parity=1)

    rng = random.Random(seed)
    pos = gd.generate_rows(rng, list(train_styles), variants + 1)
    neg = gd.generate_clean_rows(rng, clean_pool, len(pos), hard_train, 0.35)
    train = pos + neg
    if decorrelate:
        decorrelate_context(train, random.Random(seed + 21))

    rng_t = random.Random(seed + 2000)
    reorder = gd.generate_rows(rng_t, [4], variants)
    partial = gd.generate_rows(rng_t, [5], variants)
    char_seen = gd.generate_rows(random.Random(seed + 3000), [0, 1, 2, 3], variants)
    for rows, tag in ((reorder, "reorder"), (partial, "partial"), (char_seen, "char_seen")):
        for r in rows:
            r["slice"] = tag
    neg_test = gd.generate_clean_rows(rng_t, clean_pool, len(reorder) + len(partial), hard_test, 0.5)
    for r in neg_test:
        r["slice"] = "negative"
    for r in train:
        r["slice"] = "train"
    test = reorder + partial + char_seen + neg_test
    if decorrelate:
        decorrelate_context(test, random.Random(seed + 22))
    return train, test


def featurize(rows, entries, embedder):
    X, y, sl, ref_base = [], [], [], []
    for r in rows:
        fr = extract_features(r["receiverName"], r["receiverCountry"], float(r["amount"]), entries, embedder)
        q = normalize_name(r["receiverName"])
        cand = normalize_name(fr.top_candidate.matched_text) if fr.top_candidate else ""
        gap = 0.0
        if len(fr.all_candidates) > 1:
            gap = (fr.all_candidates[0].embedding_score - fr.all_candidates[1].embedding_score) / 100.0
        row = fr.as_vector() + [gap] + lexical_vector(q, cand)
        if CROSS_ENCODER is not None:  # Tier 4 feature: pairwise cross-encoder score of the top candidate
            row.append(float(CROSS_ENCODER.predict([(q, cand)])[0]))
        X.append(row)
        y.append(int(r["label"]))
        sl.append(r["slice"])
        ref_base.append(fr.baseline_similarity)
    return np.array(X, float), np.array(y), np.array(sl), np.array(ref_base)


def recall_at_fpr(y, score, max_fpr):
    fpr, tpr, _ = roc_curve(y, score)
    return float(tpr[fpr <= max_fpr].max()) if (fpr <= max_fpr).any() else 0.0


def slice_mask(sl, name):
    pos = np.isin(sl, ["reorder", "partial"]) if name == "unseen_all" else sl == name
    return pos | (sl == "negative")


def ms(v):
    v = np.asarray(v, float)
    return f"{v.mean():.3f} ± {v.std(ddof=1) if len(v) > 1 else 0:.3f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--watchlist-size", type=int, default=120)
    ap.add_argument("--variants", type=int, default=2)
    ap.add_argument("--backend", default="tfidf")
    ap.add_argument("--train-styles", default="0,1,2,3", help="variation styles used for training: 0-3 character edits, 4 reorder, 5 partial")
    ap.add_argument("--cross-encoder", default="", help="path to a trained cross-encoder; adds one feature (Tier 4)")
    ap.add_argument("--tag", default="", help="suffix for the output file name")
    ap.add_argument("--keep-context-shortcut", action="store_true", help="do not decorrelate country/amount from the label")
    args = ap.parse_args()

    global CROSS_ENCODER, RICH_NAMES
    if args.cross_encoder:
        from sentence_transformers import CrossEncoder
        CROSS_ENCODER = CrossEncoder(args.cross_encoder)
        RICH_NAMES = RICH_NAMES + ["cross_encoder_score"]
    entities = sw.build_scaled_watchlist(args.watchlist_size, seed=7)
    entries = to_entries(entities)
    corpus = [t for e in entries for t in [e.name, *e.aliases]]
    embedder = load_embedder(corpus, backend=args.backend)
    clean_pool = gd.CLEAN_NAMES + synthetic_clean_pool(random.Random(5), 300)
    print(f"Watchlist {len(entries)} entities · backend {embedder.backend_name}")

    models = {"T1 Logistic regression (4 features)": "t1", "T2a Logistic regression (rich features)": "t2a",
              "T2b Gradient boosting (rich features)": "t2b",
              "Reference: difflib similarity only": "ref_base", "Reference: embedding similarity only": "ref_emb"}
    results = {m: {s: {"ap": [], "auc": [], "r1": [], "r5": []} for s in SLICES} for m in models}
    perm_importance, explain_text = [], ""

    for k in range(args.seeds):
        seed = 42 + k
        train, test = build_splits(seed, entities, args.variants, clean_pool, decorrelate=not args.keep_context_shortcut,
                                  train_styles=tuple(int(x) for x in args.train_styles.split(',')))
        Xtr, ytr, _, _ = featurize(train, entries, embedder)
        Xte, yte, slte, base_te = featurize(test, entries, embedder)

        t1 = new_logistic_model().fit(Xtr[:, :4], ytr)
        t2a = make_pipeline(StandardScaler(), new_logistic_model()).fit(Xtr, ytr)
        t2b = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.08, max_iter=200, random_state=seed).fit(Xtr, ytr)
        scores = {"t1": t1.predict_proba(Xte[:, :4])[:, 1], "t2a": t2a.predict_proba(Xte)[:, 1],
                  "t2b": t2b.predict_proba(Xte)[:, 1], "ref_base": base_te, "ref_emb": Xte[:, 1]}
        for label, key in models.items():
            for s in SLICES:
                m = slice_mask(slte, s)
                results[label][s]["ap"].append(average_precision_score(yte[m], scores[key][m]))
                results[label][s]["auc"].append(roc_auc_score(yte[m], scores[key][m]))
                results[label][s]["r1"].append(recall_at_fpr(yte[m], scores[key][m], 0.01))
                results[label][s]["r5"].append(recall_at_fpr(yte[m], scores[key][m], 0.05))

        m = slice_mask(slte, "unseen_all")
        pi = permutation_importance(t2b, Xte[m], yte[m], scoring="average_precision", n_repeats=3, random_state=seed)
        perm_importance.append(pi.importances_mean)
        print(f"  seed {seed}: train={len(train)} test={len(test)} done")

        if k == 0:  # local Shapley explanations for three unseen test cases
            bg = Xtr[np.random.default_rng(seed).choice(len(Xtr), 30, replace=False)]
            pick = {"Word-reordered true match": np.where(slte == "reorder")[0][0],
                    "Partial-name true match": np.where(slte == "partial")[0][0],
                    "Look-alike clean name": np.where((slte == "negative") & (yte == 0))[0][0]}
            lines = ["## Example Shapley explanations (gradient boosting, probability scale)", "",
                     "Contribution of each feature to the match probability relative to the average background case.", ""]
            for title, idx in pick.items():
                vals, base, pred = shapley_values(lambda A: t2b.predict_proba(A)[:, 1], Xte[idx], bg)
                order = np.argsort(-np.abs(vals))[:5]
                lines += [f"**{title}** — {test[idx]['receiverName']} → predicted match probability {pred:.2f} "
                          f"(background average {base:.2f})", ""]
                lines += [f"- {RICH_NAMES[i]}: {vals[i]:+.3f} (value {Xte[idx][i]:.2f})" for i in order] + [""]
            explain_text = "\n".join(lines)

    out = ["# Model Ladder Results", "",
           f"Training variation styles: {args.train_styles} (0-3 character edits, 4 reorder, 5 partial)", "",
           f"Watchlist: {len(entries)} fictional entities · seeds: {args.seeds} · embedding backend: {embedder.backend_name} · "
           f"context shortcut {'kept' if args.keep_context_shortcut else 'removed (country/amount decorrelated from label)'}", "",
           "Threshold-free metrics on name-variation slices never used in training. AP = average precision; "
           "R@1%FPR / R@5%FPR = recall when at most 1% / 5% of clean payments may be flagged. "
           "Synthetic data: an internal-validity check, not real OFAC performance.", ""]
    for s, title in SLICES.items():
        out += [f"### {title}", "", "| Model | AP | ROC-AUC | Recall @1% FPR | Recall @5% FPR |", "|---|---|---|---|---|"]
        for label in models:
            r = results[label][s]
            out.append(f"| {label} | {ms(r['ap'])} | {ms(r['auc'])} | {ms(r['r1'])} | {ms(r['r5'])} |")
        out.append("")
    imp = np.mean(perm_importance, axis=0)
    out += ["### Global feature importance (gradient boosting, permutation, drop in AP on unseen variants)", "",
            "| Feature | Importance |", "|---|---|"]
    out += [f"| {RICH_NAMES[i]} | {imp[i]:.4f} |" for i in np.argsort(-imp)] + [""]
    out.append(explain_text)
    OUT_DIR.mkdir(exist_ok=True)
    (OUT_DIR / f"MODEL_LADDER{args.tag}.md").write_text("\n".join(out), encoding="utf-8")
    print(f"Wrote {OUT_DIR / f'MODEL_LADDER{args.tag}.md'}")


if __name__ == "__main__":
    main()
