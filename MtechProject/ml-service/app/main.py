from datetime import datetime, timezone
import os
from pathlib import Path
import threading
import time

from fastapi import FastAPI
from pydantic import BaseModel, Field

from app.services.classifier import TrainedClassifier, train_classifier
from app.services.embedding_backend import NameEmbedder, load_embedder
from app.services.case_assistant import CaseAssistant, summarise
from app.services.features import FeatureResult, MatchCandidate, extract_features
from app.services.ofac_loader import OfacEntry, load_ofac_from_url, load_ofac_seed

app = FastAPI(title="OFAC ML Service", version="0.3.0")
MODEL_VERSION = "hybrid-lr-v0.3"

SEED_DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "ofac_seed.csv"
TRAINING_DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "training_cases.csv"
OFAC_SOURCE_URL = os.getenv("OFAC_SOURCE_URL", "https://www.treasury.gov/ofac/downloads/sdn.xml")
OFAC_REFRESH_INTERVAL_MINUTES = int(os.getenv("OFAC_REFRESH_INTERVAL_MINUTES", "0"))
# The dissertation scope is a synthetic watchlist. Downloading the live OFAC
# SDN file is therefore OFF unless explicitly enabled.
OFAC_REMOTE_REFRESH = os.getenv("OFAC_REMOTE_REFRESH", "false").strip().lower() in {"1", "true", "yes"}

# Decision thresholds on the classifier's predicted probability of a true match.
REVIEW_THRESHOLD = 0.70
ESCALATE_THRESHOLD = 0.40

watchlist_lock = threading.Lock()
OFAC_ENTRIES: list[OfacEntry] = load_ofac_seed(SEED_DATA_PATH)
WATCHLIST_SOURCE = "seed"
LAST_REFRESH_UTC = "never"
LAST_REFRESH_STATUS = "seed-loaded"


def _watchlist_corpus(entries: list[OfacEntry]) -> list[str]:
    corpus: list[str] = []
    for entry in entries:
        corpus.append(entry.name)
        corpus.extend(entry.aliases)
    return corpus


EMBEDDER: NameEmbedder = load_embedder(_watchlist_corpus(OFAC_ENTRIES))
CLASSIFIER: TrainedClassifier | None = None
CLASSIFIER_ERROR: str | None = None


def _retrain_classifier() -> None:
    global CLASSIFIER, CLASSIFIER_ERROR
    try:
        with watchlist_lock:
            entries_snapshot = list(OFAC_ENTRIES)
        CLASSIFIER = train_classifier(TRAINING_DATA_PATH, entries_snapshot, EMBEDDER)
        CLASSIFIER_ERROR = None
    except Exception as error:  # noqa: BLE001
        CLASSIFIER = None
        CLASSIFIER_ERROR = str(error)


_retrain_classifier()  # initial training against the seed watchlist


class ScreeningRequest(BaseModel):
    transactionId: str
    senderName: str
    receiverName: str
    senderCountry: str
    receiverCountry: str
    amount: float = Field(ge=0)
    currency: str


class ScreeningResult(BaseModel):
    transactionId: str
    status: str
    riskScore: float  # classifier probability, 0-100 scale
    baselineScore: float  # difflib similarity, 0-100 scale (for comparison)
    embeddingScore: float  # embedding cosine similarity, 0-100 scale
    explanation: str
    watchlistCandidates: list[str]
    matchedName: str | None = None
    matchScore: float  # kept for backward compatibility = embeddingScore
    matchSource: str | None = None
    modelBackend: str
    modelVersion: str = MODEL_VERSION
    featureContributions: dict[str, float] = Field(default_factory=dict)  # log-odds per feature
    thresholds: dict[str, float] = Field(default_factory=dict)


@app.get("/health")
def health() -> dict[str, str | int | bool]:
    with watchlist_lock:
        watchlist_size = len(OFAC_ENTRIES)
        source = WATCHLIST_SOURCE
        refreshed_at = LAST_REFRESH_UTC
        refresh_status = LAST_REFRESH_STATUS

    return {
        "status": "UP",
        "service": "ml-service",
        "watchlistSize": watchlist_size,
        "watchlistSource": source,
        "lastRefreshUtc": refreshed_at,
        "lastRefreshStatus": refresh_status,
        "embeddingBackend": EMBEDDER.backend_name,
        "classifierTrained": CLASSIFIER is not None,
        "remoteRefreshEnabled": OFAC_REMOTE_REFRESH,
    }


@app.get("/model/info")
def model_info() -> dict[str, object]:
    """Exposes which embedding backend and classifier are active, and the
    classifier's learned coefficients, for audit/explainability."""
    if CLASSIFIER is None:
        return {
            "embeddingBackend": EMBEDDER.backend_name,
            "classifierTrained": False,
            "classifierError": CLASSIFIER_ERROR,
        }

    return {
        "embeddingBackend": EMBEDDER.backend_name,
        "classifierTrained": True,
        "trainingSize": CLASSIFIER.training_size,
        "featureNames": CLASSIFIER.feature_names,
        "coefficients": CLASSIFIER.coefficients,
        "intercept": CLASSIFIER.intercept,
        "decisionThresholds": {"review": REVIEW_THRESHOLD, "escalate": ESCALATE_THRESHOLD},
    }


@app.get("/watchlist")
def watchlist_preview(limit: int = 10) -> dict[str, list[str] | int]:
    safe_limit = max(1, limit)
    with watchlist_lock:
        snapshot = OFAC_ENTRIES[:safe_limit]
        total = len(OFAC_ENTRIES)

    sample = [f"{entry.name} ({entry.program}, {entry.country})" for entry in snapshot]
    return {
        "total": total,
        "sample": sample,
    }


def refresh_watchlist() -> dict[str, str | int]:
    global OFAC_ENTRIES
    global WATCHLIST_SOURCE
    global LAST_REFRESH_UTC
    global LAST_REFRESH_STATUS

    if not OFAC_REMOTE_REFRESH:
        # Synthetic-only mode (default): reload the seed watchlist and retrain.
        with watchlist_lock:
            OFAC_ENTRIES = load_ofac_seed(SEED_DATA_PATH)
            WATCHLIST_SOURCE = "seed"
            LAST_REFRESH_UTC = datetime.now(timezone.utc).isoformat()
            LAST_REFRESH_STATUS = "remote refresh disabled (synthetic seed watchlist in use)"
    else:
        try:
            remote_entries = load_ofac_from_url(OFAC_SOURCE_URL)
            if not remote_entries:
                raise ValueError("Remote OFAC feed returned zero entries")
            with watchlist_lock:
                OFAC_ENTRIES = remote_entries
                WATCHLIST_SOURCE = "ofac-xml"
                LAST_REFRESH_UTC = datetime.now(timezone.utc).isoformat()
                LAST_REFRESH_STATUS = "success"
        except Exception as error:  # noqa: BLE001
            with watchlist_lock:
                if not OFAC_ENTRIES:
                    OFAC_ENTRIES = load_ofac_seed(SEED_DATA_PATH)
                    WATCHLIST_SOURCE = "seed"
                LAST_REFRESH_UTC = datetime.now(timezone.utc).isoformat()
                LAST_REFRESH_STATUS = f"failed: {str(error)[:100]}"

    # Watchlist changed -> retrain so features and model stay consistent.
    _retrain_classifier()

    with watchlist_lock:
        return {
            "watchlistSize": len(OFAC_ENTRIES),
            "watchlistSource": WATCHLIST_SOURCE,
            "lastRefreshUtc": LAST_REFRESH_UTC,
            "lastRefreshStatus": LAST_REFRESH_STATUS,
        }


def refresh_loop() -> None:
    if OFAC_REFRESH_INTERVAL_MINUTES <= 0 or not OFAC_REMOTE_REFRESH:
        return

    while True:
        time.sleep(OFAC_REFRESH_INTERVAL_MINUTES * 60)
        refresh_watchlist()


@app.on_event("startup")
def startup_refresh() -> None:
    # Only touch the network when remote refresh was explicitly enabled; the
    # seed watchlist and classifier are already loaded at import time.
    if not OFAC_REMOTE_REFRESH:
        return
    refresh_watchlist()
    if OFAC_REFRESH_INTERVAL_MINUTES > 0:
        threading.Thread(target=refresh_loop, daemon=True).start()


@app.post("/watchlist/refresh")
def refresh_watchlist_now() -> dict[str, str | int]:
    return refresh_watchlist()


def classify_status(probability: float) -> str:
    if probability >= REVIEW_THRESHOLD:
        return "REVIEW"
    if probability >= ESCALATE_THRESHOLD:
        return "ESCALATE"
    return "CLEAR"


FEATURE_LABELS = {
    "baseline_similarity": "string similarity",
    "embedding_similarity": "embedding similarity",
    "jurisdiction_risk": "elevated jurisdiction",
    "high_amount": "high-value amount",
    "intercept": "model bias",
}


def drivers_text(contributions: dict[str, float]) -> str:
    """Human-readable ranking of what pushed the decision up or down."""
    if not contributions:
        return ""
    ranked = sorted(contributions.items(), key=lambda item: abs(item[1]), reverse=True)
    parts = [f"{FEATURE_LABELS.get(name, name)} {value:+.2f}" for name, value in ranked if abs(value) >= 0.005]
    return " Main drivers (log-odds): " + ", ".join(parts) + "." if parts else ""


def build_explanation(
    status: str,
    result: FeatureResult,
    probability: float,
    contributions: dict[str, float] | None = None,
) -> str:
    candidate = result.top_candidate
    candidate_text = ""
    if candidate is not None:
        candidate_text = (
            f" Closest watchlist candidate: {candidate.entry.name} "
            f"(matched via {candidate.source}: '{candidate.matched_text}')."
        )
    jurisdiction_text = (
        " Elevated jurisdiction risk applied." if result.jurisdiction_risk > 0
        else " No elevated jurisdiction risk applied."
    )
    amount_text = " High-value transaction flag applied." if result.high_amount > 0 else ""
    drivers = drivers_text(contributions or {})

    if status == "CLEAR":
        return (
            f"Classifier match probability {probability * 100:.1f}% is below the review threshold "
            f"(string similarity {result.baseline_similarity:.1f}%, "
            f"embedding similarity {result.embedding_similarity:.1f}%).{drivers}"
        )

    return (
        f"Transaction requires {status.lower()} \u2014 classifier estimated match probability "
        f"{probability * 100:.1f}% (string similarity {result.baseline_similarity:.1f}%, "
        f"embedding similarity {result.embedding_similarity:.1f}%).{candidate_text}"
        f"{jurisdiction_text}{amount_text}{drivers}"
    )


def _candidate_display(candidate: MatchCandidate) -> str:
    return (
        f"{candidate.entry.name} ({candidate.entry.program}, {candidate.entry.country}) "
        f"[via {candidate.source}: {candidate.matched_text}; "
        f"baseline={candidate.baseline_score:.1f} embedding={candidate.embedding_score:.1f}]"
    )


@app.post("/screen")
def screen(request: ScreeningRequest) -> ScreeningResult:
    with watchlist_lock:
        entries_snapshot = list(OFAC_ENTRIES)

    result = extract_features(
        request.receiverName, request.receiverCountry, request.amount, entries_snapshot, EMBEDDER
    )

    contributions: dict[str, float] = {}
    if CLASSIFIER is not None:
        probability = CLASSIFIER.predict_proba(result.as_vector())
        contributions = CLASSIFIER.contributions(result.as_vector())
        contributions["intercept"] = CLASSIFIER.intercept  # contributions + intercept = logit
    else:
        # Defensive fallback if the classifier failed to train (e.g. malformed
        # training data): fall back to the stronger of the two similarity
        # signals so the service still degrades gracefully rather than failing.
        probability = max(result.baseline_similarity, result.embedding_similarity) / 100.0

    status = classify_status(probability)
    explanation = build_explanation(status, result, probability, contributions)

    candidates = [_candidate_display(candidate) for candidate in result.all_candidates]
    matched_name = result.top_candidate.entry.name if result.top_candidate else None
    match_source = result.top_candidate.source if result.top_candidate else None

    return ScreeningResult(
        transactionId=request.transactionId,
        status=status,
        riskScore=round(probability * 100, 2),
        baselineScore=round(result.baseline_similarity, 2),
        embeddingScore=round(result.embedding_similarity, 2),
        explanation=explanation,
        watchlistCandidates=candidates,
        matchedName=matched_name,
        matchScore=round(result.embedding_similarity, 2),
        matchSource=match_source,
        modelBackend=EMBEDDER.backend_name,
        modelVersion=MODEL_VERSION,
        featureContributions={name: round(value, 4) for name, value in contributions.items()},
        thresholds={"review": REVIEW_THRESHOLD, "escalate": ESCALATE_THRESHOLD},
    )


_ASSISTANT: CaseAssistant | None = None
_ASSISTANT_SIZE = -1


@app.post("/case-summary")
def case_summary(request: ScreeningRequest) -> dict:
    """Screen the payment, then draft a grounded (RAG) case summary for the analyst.
    Advisory only: the screening status is unchanged by the summary."""
    global _ASSISTANT, _ASSISTANT_SIZE
    result = screen(request)
    with watchlist_lock:
        entries = list(OFAC_ENTRIES)
    if _ASSISTANT is None or _ASSISTANT_SIZE != len(entries):
        _ASSISTANT, _ASSISTANT_SIZE = CaseAssistant(entries), len(entries)
    screening = {
        "transactionId": result.transactionId, "status": result.status, "riskScore": result.riskScore,
        "matchedName": result.matchedName, "explanation": result.explanation,
    }
    return {"screening": screening, **summarise(_ASSISTANT, screening, request.receiverName)}
