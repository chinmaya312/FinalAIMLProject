"""
Reproducible generator for the OFAC screening datasets used in the
dissertation evaluation.

Run: python data/generate_datasets.py

Produces:
  data/ofac_seed.csv              - expanded (fictional) watchlist, ~20 entities
  data/training_cases.csv         - labeled training set for the classifier
  evaluation/test_cases.csv       - labeled, held-out evaluation set

Design notes:
- All watchlist names are synthetic/fictional (not scraped from the real
  OFAC SDN list), consistent with the project's original seed data.
- Name-variant generation uses a fixed random seed (42) so the datasets are
  exactly reproducible -- required for the "Experimental Setup" section of
  the report.
- Training and evaluation variants are generated from *different* typo
  functions/seeds so the test set is a genuine held-out generalization
  check, not a re-shuffle of the training rows.
"""
from __future__ import annotations

import csv
import random
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
EVAL_DIR = BASE_DIR.parent / "evaluation"

RANDOM_SEED = 42

# ---------------------------------------------------------------------------
# Fictional watchlist (expanded from the original 5-entity seed to 20)
# ---------------------------------------------------------------------------
WATCHLIST = [
    {"name": "ALI REZA SANCTIONS NETWORK", "program": "NPWMD", "country": "IRAN",
     "aliases": ["ALI RAZA SANCTION NETWORK", "ALI REZA SANCTIONS NET"]},
    {"name": "MOHAMMAD AL HUSSEIN", "program": "SDGT", "country": "SYRIA",
     "aliases": ["MUHAMMAD AL HUSAIN", "MOHAMMED AL HUSSEIN"]},
    {"name": "GLOBAL EXPORT CONTROL ENTITY", "program": "IRAN-EO", "country": "IRAN",
     "aliases": ["GLOBAL EXPORT CONTROLS ENT", "GEC ENTITY"]},
    {"name": "AL RAHMAN TRADING CO", "program": "SDGT", "country": "UNITED ARAB EMIRATES",
     "aliases": ["AL REHMAN TRADING COMPANY", "ALRAHMAN TRADING"]},
    {"name": "NATIONAL PROCUREMENT GROUP", "program": "NPWMD", "country": "IRAN",
     "aliases": ["NATIONAL PROCUREMENT GRP", "NAT PROCUREMENT GROUP"]},
    {"name": "KOREA STRATEGIC MATERIALS BUREAU", "program": "NPWMD", "country": "NORTH KOREA",
     "aliases": ["KOREA STRATEGIC MATERIAL BUREAU", "KSMB"]},
    {"name": "VOLGA DEFENSE HOLDINGS", "program": "RUSSIA-EO", "country": "RUSSIA",
     "aliases": ["VOLGA DEFENCE HOLDINGS", "VOLGA DEFENSE HOLDING"]},
    {"name": "DAMASCUS PETROCHEMICAL GROUP", "program": "SDGT", "country": "SYRIA",
     "aliases": ["DAMASCUS PETRO CHEMICAL GROUP", "DPG SYRIA"]},
    {"name": "TEHRAN MARITIME SHIPPING CO", "program": "IRAN-EO", "country": "IRAN",
     "aliases": ["TEHRAN MARITIME SHIPPING COMPANY", "TEHRAN MARITIME"]},
    {"name": "PYONGYANG TECH EXPORTS", "program": "NPWMD", "country": "NORTH KOREA",
     "aliases": ["PYONGYANG TECHNOLOGY EXPORTS", "PT EXPORTS"]},
    {"name": "CRIMEA RESOURCE VENTURES", "program": "RUSSIA-EO", "country": "RUSSIA",
     "aliases": ["CRIMEA RESOURCES VENTURES", "CRV HOLDINGS"]},
    {"name": "ALEPPO CONSTRUCTION UNION", "program": "SDGT", "country": "SYRIA",
     "aliases": ["ALEPPO CONSTRUCTION UNIONS", "ACU SYRIA"]},
    {"name": "PERSIAN GULF LOGISTICS FZE", "program": "IRAN-EO", "country": "UNITED ARAB EMIRATES",
     "aliases": ["PERSIAN GULF LOGISTIC FZE", "PGL LOGISTICS"]},
    {"name": "BAGHDAD ARMS BROKERAGE", "program": "SDGT", "country": "IRAQ",
     "aliases": ["BAGHDAD ARMS BROKERS", "BAB TRADING"]},
    {"name": "URAL METALS EXPORT UNION", "program": "RUSSIA-EO", "country": "RUSSIA",
     "aliases": ["URAL METAL EXPORT UNION", "UMEU"]},
    {"name": "HAMAS FINANCIAL WING", "program": "SDGT", "country": "SYRIA",
     "aliases": ["HAMAS FINANCE WING", "HFW"]},
    {"name": "ISFAHAN NUCLEAR SUPPLY CHAIN", "program": "NPWMD", "country": "IRAN",
     "aliases": ["ISFAHAN NUCLEAR SUPPLY CO", "INSC"]},
    {"name": "MINSK CYBER SERVICES LLC", "program": "CYBER-EO", "country": "BELARUS",
     "aliases": ["MINSK CYBER SERVICE LLC", "MCS BELARUS"]},
    {"name": "LAGOS SHELL TRADING NETWORK", "program": "SDGT", "country": "NIGERIA",
     "aliases": ["LAGOS SHELL TRADE NETWORK", "LSTN"]},
    {"name": "KANDAHAR LOGISTICS COALITION", "program": "SDGT", "country": "AFGHANISTAN",
     "aliases": ["KANDAHAR LOGISTIC COALITION", "KLC AFG"]},
]

# ---------------------------------------------------------------------------
# Clean (non-sanctioned) name pool for negative examples
# ---------------------------------------------------------------------------
CLEAN_NAMES = [
    ("Blue Ocean Imports", "US"), ("Northwind Logistics", "DE"), ("Greenfield Retail", "IN"),
    ("Capital Horizon LLC", "UK"), ("Riverstone Foods", "SG"), ("Harborview Textiles", "US"),
    ("Sunrise Metals", "JP"), ("Lakeside Analytics", "AU"), ("Acme Trading Holdings", "US"),
    ("Meridian Components", "CA"), ("Silverline Freight", "NL"), ("Cedar Grove Retailers", "FR"),
    ("Bright Path Consulting", "US"), ("Oceanic Supply Chain", "KR"), ("Ironwood Manufacturing", "DE"),
    ("Falcon Ridge Traders", "UK"), ("Golden Harvest Agro", "IN"), ("Nimbus Cloud Services", "SG"),
    ("Cobalt Bay Electronics", "TW"), ("Whitestone Realty", "US"), ("Everest Textile Mills", "IN"),
    ("Pinegrove Distribution", "CA"), ("Redwood Analytics", "US"), ("Amber Coast Shipping", "AE"),
    ("Solstice Renewable Energy", "DE"), ("Marble Arch Finance", "UK"), ("Copperline Industries", "AU"),
    ("Driftwood Media Group", "US"), ("Northgate Pharmaceuticals", "CH"), ("Vantage Point Retail", "SG"),
    ("Bluebell Organic Foods", "NZ"), ("Sterling Oak Partners", "US"), ("Harbor Lights Seafood", "NO"),
    ("Crestline Software", "IN"), ("Ashford Textile Exports", "PK"), ("Palmetto Trading Co", "US"),
    ("Windward Cargo Services", "MY"), ("Brightfield Agritech", "BR"), ("Stonebridge Capital", "UK"),
    ("Lucent Data Systems", "US"),
]

# "Hard negative" clean companies: legitimate businesses that deliberately
# share a keyword/surname with a watchlist entity (common-name collision --
# the exact scenario the problem statement describes). These are what should
# expose the baseline's false positives and give the classifier a real
# jurisdiction/amount signal to lean on.
HARD_NEGATIVE_NAMES = [
    ("Rahman Gulf Trading LLC", "AE"), ("Hussein Import Export Co", "US"),
    ("Volga River Logistics", "DE"), ("Baghdad General Traders", "UK"),
    ("National Procurement Solutions", "US"), ("Global Export Consulting Group", "SG"),
    ("Ural Metals Recycling Ltd", "DE"), ("Damascus Bakery Imports", "US"),
    ("Tehran Rug Traders NY", "US"), ("Korea Strategic Consulting", "KR"),
    ("Aleppo Sweets Trading", "UK"), ("Minsk Software Outsourcing", "PL"),
    ("Lagos Trading Network Ltd", "UK"), ("Al Rahman Family Restaurant", "US"),
    ("Kandahar Rug Importers", "US"),
]


def apply_typo(name: str, rng: random.Random, style: int) -> str:
    """Deterministic, bounded name-variant generator. `style` selects the
    perturbation so train/test variants come from disjoint operations."""
    chars = list(name)
    if not chars:
        return name

    if style == 0:  # single character substitution
        idx = rng.randrange(len(chars))
        if chars[idx].isalpha():
            chars[idx] = rng.choice("abcdefghijklmnopqrstuvwxyz").upper()
        return "".join(chars)
    if style == 1:  # drop one character
        idx = rng.randrange(len(chars))
        return "".join(chars[:idx] + chars[idx + 1:])
    if style == 2:  # swap two adjacent characters
        if len(chars) < 2:
            return name
        idx = rng.randrange(len(chars) - 1)
        chars[idx], chars[idx + 1] = chars[idx + 1], chars[idx]
        return "".join(chars)
    if style == 3:  # duplicate one character
        idx = rng.randrange(len(chars))
        chars.insert(idx, chars[idx])
        return "".join(chars)
    if style == 4:  # shuffle word order (breaks contiguous-sequence matching,
        # not character-n-gram overlap -- this is where embeddings should win)
        words = name.split()
        if len(words) > 1:
            rng.shuffle(words)
        return " ".join(words)
    if style == 5:  # drop one whole word (partial-name match)
        words = name.split()
        if len(words) > 1:
            idx = rng.randrange(len(words))
            words = words[:idx] + words[idx + 1:]
        return " ".join(words)
    return name


def generate_rows(rng: random.Random, styles: list[int], variants_per_entity: int) -> list[dict]:
    rows = []
    for entity in WATCHLIST:
        # Use the primary name and, when available, one alias as base texts.
        base_texts = [entity["name"]] + entity["aliases"][:1]
        for _ in range(variants_per_entity):
            base = rng.choice(base_texts)
            style = rng.choice(styles)
            variant = apply_typo(base, rng, style)
            # Occasionally use the exact primary/alias name unmodified so the
            # dataset also contains exact matches, not only near-misses.
            if rng.random() < 0.15:
                variant = base
            country = entity["country"] if rng.random() < 0.7 else rng.choice(
                ["US", "UK", "DE", "SG", "IN", entity["country"]]
            )
            amount = rng.choice([2500, 4500, 6200, 8700, 9500, 12000, 15000, 18000, 21000, 22000, 30000])
            rows.append({"receiverName": variant, "receiverCountry": country, "amount": amount, "label": 1})
    return rows


def generate_clean_rows(
    rng: random.Random,
    pool: list[tuple[str, str]],
    count: int,
    hard_pool: list[tuple[str, str]] | None = None,
    hard_fraction: float = 0.0,
) -> list[dict]:
    rows = []
    planned_hard = int(count * hard_fraction) if hard_pool else 0

    hard_sample: list[tuple[str, str]] = []
    if hard_pool and planned_hard:
        hard_sample = rng.sample(hard_pool, k=min(planned_hard, len(hard_pool)))
        for name, country in hard_sample:
            amount = rng.choice([900, 1400, 2800, 3200, 4500, 5100, 7600, 11000, 13000, 20000])
            rows.append({"receiverName": name, "receiverCountry": country, "amount": amount, "label": 0})

    # Fill the remainder from the generic pool up to the exact requested
    # count. Sample without replacement while possible, then top up with
    # replacement if the pool is smaller than what's still needed.
    remaining = count - len(hard_sample)
    if remaining > 0:
        if remaining <= len(pool):
            generic_sample = rng.sample(pool, k=remaining)
        else:
            generic_sample = rng.sample(pool, k=len(pool))
            generic_sample += rng.choices(pool, k=remaining - len(pool))
        for name, country in generic_sample:
            amount = rng.choice([900, 1400, 2800, 3200, 4500, 5100, 7600, 11000, 13000, 20000])
            rows.append({"receiverName": name, "receiverCountry": country, "amount": amount, "label": 0})

    return rows


def write_ofac_seed() -> None:
    path = BASE_DIR / "ofac_seed.csv"
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["name", "program", "country", "aliases"])
        for entity in WATCHLIST:
            writer.writerow([entity["name"], entity["program"], entity["country"], "|".join(entity["aliases"])])
    print(f"Wrote {len(WATCHLIST)} watchlist entities to {path}")


# Disjoint split of the hard-negative pool so training and evaluation never
# see the same confusable-name example (avoids leakage).
HARD_NEGATIVES_TRAIN = HARD_NEGATIVE_NAMES[:8]
HARD_NEGATIVES_TEST = HARD_NEGATIVE_NAMES[8:]


def write_training_set() -> None:
    rng = random.Random(RANDOM_SEED)
    # Character-level perturbations only (substitution, deletion, swap,
    # duplicate). Word-order/word-drop perturbations are deliberately held
    # out of training -- see write_test_set().
    positive_rows = generate_rows(rng, styles=[0, 1, 2, 3], variants_per_entity=3)
    negative_rows = generate_clean_rows(
        rng, CLEAN_NAMES, count=len(positive_rows),
        hard_pool=HARD_NEGATIVES_TRAIN, hard_fraction=0.35,
    )
    all_rows = positive_rows + negative_rows
    rng.shuffle(all_rows)

    path = BASE_DIR / "training_cases.csv"
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["receiverName", "receiverCountry", "amount", "label"])
        writer.writeheader()
        writer.writerows(all_rows)
    print(f"Wrote {len(all_rows)} training rows "
          f"({len(positive_rows)} positive / {len(negative_rows)} negative, "
          f"{sum(1 for r in negative_rows if r['receiverName'] in dict(HARD_NEGATIVES_TRAIN))} hard negatives) "
          f"to {path}")


def write_test_set() -> None:
    # Different seed AND different perturbation styles (word reorder / word
    # drop) than training -- these break difflib's contiguous-block matching
    # but largely preserve character n-gram / embedding similarity, so this
    # set specifically tests generalization to name-variation types the
    # classifier was never trained on. Hard negatives are also a disjoint
    # split from training's hard negatives.
    rng = random.Random(RANDOM_SEED + 1)
    positive_rows = generate_rows(rng, styles=[4, 5], variants_per_entity=2)
    negative_rows = generate_clean_rows(
        rng, CLEAN_NAMES, count=len(positive_rows),
        hard_pool=HARD_NEGATIVES_TEST, hard_fraction=0.5,
    )
    all_rows = positive_rows + negative_rows
    rng.shuffle(all_rows)

    path = EVAL_DIR / "test_cases.csv"
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["transactionId", "receiverName", "receiverCountry", "amount", "expectedReview"])
        for index, row in enumerate(all_rows, start=1):
            writer.writerow([
                f"TX-EVAL-{index:03d}", row["receiverName"], row["receiverCountry"],
                row["amount"], row["label"],
            ])
    print(f"Wrote {len(all_rows)} evaluation rows "
          f"({len(positive_rows)} positive / {len(negative_rows)} negative) to {path}")


if __name__ == "__main__":
    write_ofac_seed()
    write_training_set()
    write_test_set()
