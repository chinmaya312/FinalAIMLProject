"""
Name-embedding backend used by the hybrid matcher.

Design note (for the dissertation write-up):
We prefer a pretrained sentence-embedding model (sentence-transformers,
'all-MiniLM-L6-v2') to capture semantic/phonetic similarity between entity
names. Because model weights are downloaded from the Hugging Face Hub at
first use, this backend degrades gracefully to a fully offline character
n-gram TF-IDF embedding (scikit-learn) when no internet access to the hub
is available -- e.g. in CI, air-gapped environments, or this build sandbox.

Both paths expose the same interface (`encode`), so the rest of the
matching pipeline (cosine similarity + classifier features) is identical
regardless of which backend is active. `backend_name` is surfaced via the
/model/info endpoint so every screening decision can be traced back to the
embedding method that produced it -- required for audit/explainability.
"""
from __future__ import annotations

import logging
import os
import re
from typing import Protocol

import numpy as np

logger = logging.getLogger("embedding_backend")


class NameEmbedder(Protocol):
    backend_name: str

    def encode(self, texts: list[str]) -> np.ndarray:
        ...


class SentenceTransformerEmbedder:
    """Wraps a pretrained sentence-transformers model."""

    backend_name = "sentence-transformers/all-MiniLM-L6-v2"

    def __init__(self, model) -> None:
        self._model = model

    def encode(self, texts: list[str]) -> np.ndarray:
        vectors = self._model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return np.asarray(vectors, dtype=np.float32)


class CharNgramTfidfEmbedder:
    """
    Offline fallback: character n-gram TF-IDF vector space model.

    Character n-grams (2-4 chars, word-boundary aware) are a well-established
    technique for name/entity matching because they degrade gracefully under
    typos, transliteration variants, and partial-name matches -- the same
    failure modes that break exact or token-based matching. Vectors are
    L2-normalized so cosine similarity is a dot product in [0, 1] for
    non-negative TF-IDF weights.
    """

    backend_name = "tfidf-char-ngram (offline fallback)"

    def __init__(self, corpus: list[str]) -> None:
        from sklearn.feature_extraction.text import TfidfVectorizer

        self._vectorizer = TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(2, 4),
            lowercase=True,
        )
        # Fit once on the known-name corpus (watchlist names + aliases).
        # Unseen query names are transformed, not refit, to keep the
        # vector space stable across requests.
        cleaned_corpus = [self._clean(text) for text in corpus] or [""]
        self._vectorizer.fit(cleaned_corpus)

    @staticmethod
    def _clean(text: str) -> str:
        return re.sub(r"\s+", " ", text.strip().lower())

    def encode(self, texts: list[str]) -> np.ndarray:
        cleaned = [self._clean(text) for text in texts]
        matrix = self._vectorizer.transform(cleaned)
        dense = matrix.toarray().astype(np.float32)
        norms = np.linalg.norm(dense, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return dense / norms


def load_embedder(corpus_for_fallback: list[str], backend: str | None = None) -> NameEmbedder:
    """
    Select the embedding backend.

    backend / EMBEDDING_BACKEND env var:
      "auto"  (default) - try sentence-transformers, fall back to TF-IDF
      "sbert"           - sentence-transformers only; raises if unavailable
                          (use for the final evaluation so results are never
                          silently produced by the fallback)
      "tfidf"           - offline character n-gram TF-IDF only
    """
    choice = (backend or os.getenv("EMBEDDING_BACKEND", "auto")).strip().lower()
    if choice not in {"auto", "sbert", "tfidf"}:
        raise ValueError(f"Unknown EMBEDDING_BACKEND '{choice}' (use auto, sbert or tfidf)")

    if choice == "tfidf":
        return CharNgramTfidfEmbedder(corpus_for_fallback)

    try:
        from sentence_transformers import SentenceTransformer

        model = SentenceTransformer(os.getenv("SBERT_MODEL", "all-MiniLM-L6-v2"))  # or a fine-tuned local path
        logger.info("Loaded pretrained sentence-transformers embedding model.")
        return SentenceTransformerEmbedder(model)
    except Exception as error:  # noqa: BLE001 - deliberate broad fallback
        if choice == "sbert":
            raise RuntimeError(f"sentence-transformers backend requested but unavailable: {error}") from error
        logger.warning(
            "Falling back to offline TF-IDF char n-gram embedder "
            "(pretrained model unavailable: %s)",
            str(error)[:200],
        )
        return CharNgramTfidfEmbedder(corpus_for_fallback)


def cosine_similarity(vector_a: np.ndarray, vector_b: np.ndarray) -> float:
    denom = np.linalg.norm(vector_a) * np.linalg.norm(vector_b)
    if denom == 0:
        return 0.0
    value = float(np.dot(vector_a, vector_b) / denom)
    return max(0.0, min(1.0, value))
