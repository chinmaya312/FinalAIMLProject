"""
Fine-tune a sentence-embedding model for NAME matching (Tier 3).

Why: all-MiniLM-L6-v2 was trained on sentences, not on person/company names. A
contrastive objective on (noisy variant, canonical name) pairs with look-alike
hard negatives teaches it that spelling variants should be close and look-alikes
far apart.

    python training/finetune_name_encoder.py --exclude-styles 4 5 --out models/name-encoder
    SBERT_MODEL=models/name-encoder python evaluation/run_model_ladder.py --backend sbert

Use --exclude-styles to keep word-reordering (4) / partial-name (5) variants out of
training so they remain a genuine unseen test. Needs: pip install sentence-transformers torch
(downloads the base model on first run; a GPU is helpful but not required for this data size).
NOTE: written for the sentence-transformers 3.x fit API; not executed in the authoring environment.
"""
import argparse
import random

from _pairs import load_entities, lookalike_negatives, positive_pairs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="all-MiniLM-L6-v2")
    ap.add_argument("--watchlist-size", type=int, default=120)
    ap.add_argument("--exclude-styles", type=int, nargs="*", default=[4, 5])
    ap.add_argument("--per-entity", type=int, default=12)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--out", default="models/name-encoder")
    args = ap.parse_args()

    from sentence_transformers import InputExample, SentenceTransformer, losses
    from sentence_transformers.datasets import NoDuplicatesDataLoader

    rng = random.Random(1234)
    entities = load_entities(args.watchlist_size)
    styles = [s for s in range(6) if s not in set(args.exclude_styles)]
    positives = positive_pairs(entities, styles, args.per_entity, rng)
    negatives = {}
    for cand, canonical in lookalike_negatives(entities, 3, rng):
        negatives.setdefault(canonical, []).append(cand)

    examples = []
    for variant, canonical in positives:
        hard = negatives.get(canonical)
        texts = [variant.upper(), canonical.upper()] + ([rng.choice(hard).upper()] if hard else [])
        examples.append(InputExample(texts=texts))
    print(f"{len(examples)} training triples/pairs; styles used: {styles}")

    model = SentenceTransformer(args.base)
    loader = NoDuplicatesDataLoader(examples, batch_size=args.batch_size)
    loss = losses.MultipleNegativesRankingLoss(model)  # in-batch + hard negatives
    model.fit(train_objectives=[(loader, loss)], epochs=args.epochs,
              warmup_steps=int(0.1 * len(loader) * args.epochs), output_path=args.out)
    print(f"Saved fine-tuned encoder to {args.out}")


if __name__ == "__main__":
    main()
