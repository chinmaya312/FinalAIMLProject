import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services.case_assistant import CaseAssistant, summarise, verify_citations  # noqa: E402
from app.services.ofac_loader import load_ofac_seed  # noqa: E402

ENTRIES = load_ofac_seed(ROOT / "data" / "ofac_seed.csv")
SCREENING = {"transactionId": "T1", "status": "REVIEW", "riskScore": 91.0, "matchedName": "ALI REZA SANCTIONS NETWORK",
             "explanation": "Classifier estimated 91% match probability."}


def test_retrieval_finds_the_matched_watchlist_record_first():
    docs = CaseAssistant(ENTRIES).build_context("ALI RAZA SANCTION NETWORK", SCREENING["matchedName"])
    assert docs[0].kind == "watchlist" and docs[0].title == "ALI REZA SANCTIONS NETWORK"
    assert any(d.kind == "guidance" for d in docs)


def test_summary_is_grounded_in_retrieved_sources():
    out = summarise(CaseAssistant(ENTRIES), SCREENING, "ALI RAZA SANCTION NETWORK")
    assert out["generator"] == "template"
    assert out["verification"]["grounded"] and not out["verification"]["invalidCitations"]


def test_hallucinated_citation_is_detected():
    context = CaseAssistant(ENTRIES).build_context("ALI RAZA SANCTION NETWORK", None)
    assert verify_citations("See [S99].", context)["invalidCitations"] == [99]
