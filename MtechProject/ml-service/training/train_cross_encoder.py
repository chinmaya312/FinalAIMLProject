"""
Train a cross-encoder re-ranker for name pairs (Tier 4).

A bi-encoder embeds each name independently (fast, used to retrieve the top-k
watchlist candidates). A cross-encoder reads BOTH names together, so it can compare
them token by token; it is slower, so it re-scores only the retrieved candidates.

    python training/train_cross_encoder.py --exclude-styles 4 5 --out models/name-cross-encoder
    python evaluation/run_model_ladder.py --cross-encoder models/name-cross-encoder

Needs: pip install sentence-transformers torch. Written for the sentence-transformers 3.x
CrossEncoder.fit API; not executed in the authoring environment.
"""
import argparse
import random

from _pairs import load_entities, lookalike_negatives, positive_pairs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="cross-encoder/ms-marco-MiniLM-L-6-v2")
    ap.add_argument("--watchlist-size", type=int, default=120)
    ap.add_argument("--exclude-styles", type=int, nargs="*", default=[4, 5])
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--out", default="models/name-cross-encoder")
    args = ap.parse_args()

    from sentence_transformers import CrossEncoder, InputExample
    from torch.utils.data import DataLoader

    rng = random.Random(4321)
    entities = load_entities(args.watchlist_size)
    styles = [s for s in range(6) if s not in set(args.exclude_styles)]
    examples = [InputExample(texts=[a.upper(), b.upper()], label=1.0) for a, b in positive_pairs(entities, styles, 8, rng)]
    examples += [InputExample(texts=[a.upper(), b.upper()], label=0.0) for a, b in lookalike_negatives(entities, 4, rng)]
    # Easy negatives: unrelated watchlist names
    names = [e["name"] for e in entities]
    examples += [InputExample(texts=[rng.choice(names).upper(), rng.choice(names).upper()], label=0.0) for _ in range(300)]
    rng.shuffle(examples)
    print(f"{len(examples)} labelled pairs; styles used: {styles}")

    model = CrossEncoder(args.base, num_labels=1)
    loader = DataLoader(examples, shuffle=True, batch_size=args.batch_size)
    model.fit(train_dataloader=loader, epochs=args.epochs, warmup_steps=int(0.1 * len(loader) * args.epochs),
              output_path=args.out)
    print(f"Saved cross-encoder to {args.out}")


if __name__ == "__main__":
    main()
