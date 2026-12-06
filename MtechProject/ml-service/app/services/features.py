"""
Single source of truth for turning a (name, country, amount) triple into
the feature vector consumed by the classifier. Used identically at
inference time (/screen) and at training/evaluation time so the model
never sees a different feature computation than what it was trained on.
"""
from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher

from app.services.embedding_backend import NameEmbedder, cosine_similarity
from app.services.ofac_loader import OfacEntry

ELEVATED_JURISDICTIONS = {
    "IR", "IRAN", "SY", "SYRIA", "KP", "NORTH KOREA", "RU", "RUSSIA",
}

FEATURE_NAMES = [
    "baseline_similarity",
    "embedding_similarity",
    "jurisdiction_risk",
    "high_amount",
]


@dataclass(frozen=True)
class MatchCandidate:
    entry: OfacEntry
    matched_text: str
    source: str
    baseline_score: float
    embedding_score: float


@dataclass(frozen=True)
class FeatureResult:
    top_candidate: MatchCandidate | None
    all_candidates: list[MatchCandidate]
    baseline_similarity: float  # 0-100
    embedding_similarity: float  # 0-100
    jurisdiction_risk: float  # 0 or 1
    high_amount: float  # 0 or 1

    def as_vector(self) -> list[float]:
        return [
            self.baseline_similarity / 100.0,
            self.embedding_similarity / 100.0,
            self.jurisdiction_risk,
            self.high_amount,
        ]


def normalize_name(name: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch.isspace() else " " for ch in name.upper())
    return " ".join(cleaned.split())


def jurisdiction_risk(country: str) -> float:
    return 1.0 if country.strip().upper() in ELEVATED_JURISDICTIONS else 0.0


def high_amount(amount: float, threshold: float = 10000.0) -> float:
    return 1.0 if amount >= threshold else 0.0


def _name_pool(entry: OfacEntry) -> list[tuple[str, str]]:
    """(text, source) pairs to score a query name against for one entry."""
    pool = [(entry.name, "PRIMARY_NAME")]
    pool.extend((alias, "ALIAS") for alias in entry.aliases)
    return pool


def _pool_vectors(entry: OfacEntry, embedder: NameEmbedder):
    """Watchlist name vectors are static, so they are computed once per
    (entry, embedder) and cached on the embedder instead of being re-encoded
    on every request."""
    cache = getattr(embedder, "_pool_cache", None)
    if cache is None:
        cache = {}
        try:
            setattr(embedder, "_pool_cache", cache)
        except AttributeError:
            pass
    key = (entry.name, tuple(entry.aliases))
    hit = cache.get(key)
    if hit is None:
        pool = _name_pool(entry)
        normalized = [normalize_name(text) for text, _ in pool]
        hit = (pool, normalized, embedder.encode(normalized))
        cache[key] = hit
    return hit


def score_candidates(
    receiver_name: str,
    entries: list[OfacEntry],
    embedder: NameEmbedder,
    top_k: int = 3,
) -> tuple[list[MatchCandidate], float, float]:
    """
    Scores the receiver name against every watchlist entry using both the
    baseline (difflib ratio) and embedding (cosine similarity) methods, and
    returns the top-k candidates plus the single best score of each type
    across the whole watchlist (used as classifier features).
    """
    normalized_receiver = normalize_name(receiver_name)
    receiver_vector = embedder.encode([normalized_receiver])[0]

    candidates: list[MatchCandidate] = []

    for entry in entries:
        pool, pool_texts_normalized, pool_vectors = _pool_vectors(entry, embedder)

        best_baseline = -1.0
        best_embedding = -1.0
        best_text = entry.name
        best_source = "PRIMARY_NAME"

        for (text, source), normalized_text, vector in zip(pool, pool_texts_normalized, pool_vectors):
            baseline_score = SequenceMatcher(None, normalized_receiver, normalized_text).ratio() * 100
            embedding_score = cosine_similarity(receiver_vector, vector) * 100

            # Rank candidates by embedding similarity (the proposed method);
            # baseline is still recorded for the same best text so the two
            # scores are always comparable for the same candidate.
            if embedding_score > best_embedding:
                best_embedding = embedding_score
                best_baseline = baseline_score
                best_text = text
                best_source = source

        candidates.append(
            MatchCandidate(
                entry=entry,
                matched_text=best_text,
                source=best_source,
                baseline_score=max(best_baseline, 0.0),
                embedding_score=max(best_embedding, 0.0),
            )
        )

    candidates.sort(key=lambda item: item.embedding_score, reverse=True)
    top_candidates = candidates[:top_k]

    top_baseline = candidates[0].baseline_score if candidates else 0.0
    top_embedding = candidates[0].embedding_score if candidates else 0.0
    return top_candidates, top_baseline, top_embedding


def extract_features(
    receiver_name: str,
    receiver_country: str,
    amount: float,
    entries: list[OfacEntry],
    embedder: NameEmbedder,
    top_k: int = 3,
) -> FeatureResult:
    top_candidates, top_baseline, top_embedding = score_candidates(receiver_name, entries, embedder, top_k)

    return FeatureResult(
        top_candidate=top_candidates[0] if top_candidates else None,
        all_candidates=top_candidates,
        baseline_similarity=top_baseline,
        embedding_similarity=top_embedding,
        jurisdiction_risk=jurisdiction_risk(receiver_country),
        high_amount=high_amount(amount),
    )
