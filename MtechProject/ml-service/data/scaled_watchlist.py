"""
Larger fictional watchlist for scale experiments (all names are invented
combinations; none are real persons or entities).

build_scaled_watchlist(n, seed)  -> list of entity dicts (name, program, country, aliases)
derive_hard_negatives(...)       -> look-alike names that are NOT on the watchlist
"""
from __future__ import annotations

import random

import generate_datasets as gd

GIVEN = ["ALI", "REZA", "HASSAN", "OMAR", "KARIM", "YUSUF", "IBRAHIM", "DMITRI", "SERGEI", "IVAN", "VIKTOR",
         "KIM", "JONG", "PARK", "MOHAMMAD", "AHMAD", "BASHIR", "FARID", "NADIR", "TARIQ", "LEILA", "SAMIRA",
         "ANATOLY", "BORIS", "OLEG", "MIKHAIL", "CHOI", "HAN", "RAFIQ", "JAMAL", "KHALID", "WALID"]
FAMILY = ["HUSSEIN", "RAHIMI", "KARIMOV", "VOLKOV", "NASSER", "KHALIL", "SALEH", "ZAMAN", "PETROV", "SOKOLOV",
          "ABBASI", "MANSOUR", "HAIDAR", "QASIM", "BAKR", "ZAHRANI", "ORLOV", "MOROZOV", "LEE", "RYU",
          "FARHAT", "SADIQ", "NOURI", "TAHERI", "AZIZI", "KAZEMI", "DAVOUD", "RASHID", "HAMDAN", "SULEIMAN"]
ORG_A = ["GLOBAL", "CASPIAN", "VOLGA", "TEHRAN", "DAMASCUS", "PYONG", "ALPHA", "SILKROAD", "AMUR", "ZAGROS",
         "LEVANT", "BALTIC", "URAL", "EUPHRATES", "TIGRIS", "ARAL", "KARAKUM", "DNIEPER", "BOSPHORUS", "ALBORZ"]
ORG_B = ["EXPORT", "MARITIME", "TRADING", "DEFENSE", "ENERGY", "FINANCE", "SHIPPING", "ELECTRONICS", "METALS",
         "LOGISTICS", "PETROCHEM", "AVIATION", "MINING", "CHEMICALS"]
ORG_C = ["HOLDINGS", "NETWORK", "ENTITY", "GROUP", "COMPANY", "ENTERPRISES", "CONSORTIUM"]
PROGRAMS = [("IRAN", "NPWMD"), ("IRAN", "IRAN-EO"), ("SYRIA", "SDGT"), ("NORTH KOREA", "DPRK"),
            ("RUSSIA", "RUSSIA-EO"), ("IRAN", "SDGT"), ("SYRIA", "SYRIA")]


def build_scaled_watchlist(n: int, seed: int = 7) -> list[dict]:
    rng = random.Random(seed)
    seen: set[str] = set()
    entities: list[dict] = []
    while len(entities) < n:
        if rng.random() < 0.55:
            parts = [rng.choice(GIVEN)]
            if rng.random() < 0.4:
                parts.append(rng.choice(GIVEN))
            if rng.random() < 0.25:
                parts.append("AL")
            parts.append(rng.choice(FAMILY))
            name = " ".join(parts)
        else:
            name = f"{rng.choice(ORG_A)} {rng.choice(ORG_B)} {rng.choice(ORG_C)}"
        if name in seen:
            continue
        seen.add(name)
        country, program = rng.choice(PROGRAMS)
        # Aliases use character-level edits only (styles 1 and 2).
        aliases = [gd.apply_typo(name, rng, 1), gd.apply_typo(name, rng, 2)]
        entities.append({"name": name, "program": program, "country": country, "aliases": aliases})
    return entities


def derive_hard_negatives(entities: list[dict], rng: random.Random, parity: int) -> list[tuple[str, str]]:
    """Names that look like a watchlist entity (one word replaced) but are not on the list.
    parity 0/1 uses even/odd entities so train and test hard negatives are disjoint."""
    on_list = {e["name"] for e in entities} | {a for e in entities for a in e["aliases"]}
    pool = GIVEN + FAMILY + ORG_A + ORG_B
    out: list[tuple[str, str]] = []
    for idx, e in enumerate(entities):
        if idx % 2 != parity:
            continue
        words = e["name"].split()
        if len(words) < 2:
            continue
        swap = rng.randrange(len(words))
        words[swap] = rng.choice([w for w in pool if w != words[swap]])
        candidate = " ".join(words)
        if candidate not in on_list:
            out.append((candidate, rng.choice(["US", "UK", "DE", "IN", "AE", "SG", "TR"])))
    return out
