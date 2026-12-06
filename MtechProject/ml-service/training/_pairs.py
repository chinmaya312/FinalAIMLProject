"""Training pairs built from the (fictional) watchlist; shared by both training scripts."""
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "data"))

import generate_datasets as gd  # noqa: E402
import scaled_watchlist as sw  # noqa: E402


def load_entities(size: int):
    return sw.build_scaled_watchlist(size, seed=7)


def positive_pairs(entities, styles, per_entity, rng):
    """(noisy variant, canonical name) pairs. styles: 0-3 character edits, 4 reorder, 5 partial."""
    pairs = []
    for e in entities:
        for _ in range(per_entity):
            base = rng.choice([e["name"]] + e["aliases"])
            pairs.append((gd.apply_typo(base, rng, rng.choice(styles)), e["name"]))
    return pairs


def lookalike_negatives(entities, per_entity, rng):
    """(look-alike clean name, canonical name it resembles): one word swapped."""
    pool = sw.GIVEN + sw.FAMILY + sw.ORG_A + sw.ORG_B
    on_list = {e["name"] for e in entities} | {a for e in entities for a in e["aliases"]}
    pairs = []
    for e in entities:
        words = e["name"].split()
        if len(words) < 2:
            continue
        for _ in range(per_entity):
            w = list(words)
            i = rng.randrange(len(w))
            w[i] = rng.choice([x for x in pool if x != w[i]])
            cand = " ".join(w)
            if cand not in on_list:
                pairs.append((cand, e["name"]))
    return pairs
