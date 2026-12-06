"""Regression tests for the ML service. Run from ml-service/:  python -m pytest tests -q"""
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "data"))

import app.main as main  # noqa: E402
import generate_datasets as gd  # noqa: E402


def _request(name, country="US", amount=1000.0):
    return main.ScreeningRequest(
        transactionId="T-TEST", senderName="Sender", receiverName=name,
        senderCountry="US", receiverCountry=country, amount=amount, currency="USD",
    )


def test_remote_ofac_refresh_is_off_by_default():
    assert main.OFAC_REMOTE_REFRESH is False
    info = main.refresh_watchlist()
    assert info["watchlistSource"] == "seed"
    assert info["watchlistSize"] == 20


def test_status_thresholds():
    assert main.classify_status(0.95) == "REVIEW"
    assert main.classify_status(0.55) == "ESCALATE"
    assert main.classify_status(0.10) == "CLEAR"


def test_exact_watchlist_name_is_flagged_and_clean_name_is_clear():
    assert main.screen(_request("ALI REZA SANCTIONS NETWORK", "IRAN", 15000)).status != "CLEAR"
    assert main.screen(_request("Blue Ocean Imports")).status == "CLEAR"


def test_reordered_and_partial_names_are_flagged():
    assert main.screen(_request("NETWORK SANCTIONS REZA ALI", "IRAN", 15000)).status != "CLEAR"
    assert main.screen(_request("TEHRAN MARITIME", "IRAN", 12000)).status != "CLEAR"


def test_contributions_reproduce_the_probability():
    result = main.screen(_request("VOLGA DEFENSE HOLDINGS", "RUSSIA", 20000))
    logit = sum(result.featureContributions.values())  # includes the intercept
    assert math.isclose(1 / (1 + math.exp(-logit)), result.riskScore / 100, abs_tol=0.01)
    assert "intercept" in result.featureContributions
    assert result.thresholds == {"review": 0.70, "escalate": 0.40}


def test_response_records_model_provenance():
    result = main.screen(_request("Blue Ocean Imports"))
    assert result.modelBackend
    assert result.modelVersion == main.MODEL_VERSION


def test_watchlist_vectors_are_cached():
    main.screen(_request("Blue Ocean Imports"))
    cache = getattr(main.EMBEDDER, "_pool_cache", {})
    assert len(cache) == 20


def test_dataset_generation_is_reproducible():
    a = gd.generate_rows(random.Random(42), styles=[0, 1, 2, 3], variants_per_entity=3)
    b = gd.generate_rows(random.Random(42), styles=[0, 1, 2, 3], variants_per_entity=3)
    assert a == b
