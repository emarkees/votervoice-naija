"""
Similarity Cutoff (0.65), Explicit Fallback & Statutory Citation Enforcement Tests
Branch: feat/similarity-cutoff-citations
"""

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from backend import main
from backend.main import (
    EXPLICIT_FALLBACK_EN,
    PARTISAN_REFUSAL_MSG,
    SCORER_NAME,
    SIMILARITY_THRESHOLD,
    VERIFIED_INTENTS,
    app,
    cosine_similarity,
    format_cited_answer,
    is_partisan_query,
    load_csv_corpus_utterances,
    retrieve_verified_intents,
)

client = TestClient(app)


def test_similarity_threshold_constant():
    """Hard cosine similarity threshold must be fixed at 0.65."""
    assert SIMILARITY_THRESHOLD == 0.65


def test_cosine_similarity_properties():
    """Verify exact mathematical behavior of cosine_similarity."""
    assert cosine_similarity({"bvas": 1.0}, {"bvas": 1.0}) == pytest.approx(1.0)
    assert cosine_similarity({"bvas": 1.0}, {"passport": 1.0}) == pytest.approx(0.0)
    assert cosine_similarity({}, {"bvas": 1.0}) == 0.0
    assert cosine_similarity({"bvas": 1.0}, {}) == 0.0


def test_boundary_cutoff_below_065_triggers_explicit_fallback():
    """Top-scoring intent below 0.65 (e.g. 0.6499) must refuse and return explicit fallback."""
    with patch("backend.main.score_intent", return_value=0.6499):
        res = client.post("/api/query", json={"query": "borderline ambiguous query", "language": "en"})

    assert res.status_code == 200
    data = res.json()
    assert len(data["results"]) == 1
    item = data["results"][0]
    assert item["fallback"] is True
    assert item["intent_id"] == "fallback_no_match"
    assert item["confidence"] < 0.65
    assert item["answer"] == EXPLICIT_FALLBACK_EN
    assert item["answer"] == (
        "I do not have verified official INEC information regarding this query. "
        "Please consult your Polling Unit Presiding Officer."
    )


def test_boundary_cutoff_at_065_succeeds_with_citation():
    """Top-scoring intent at exactly 0.65 must pass cutoff and append [Source: ...]."""
    scores = [0.65] + [0.1] * (len(VERIFIED_INTENTS) - 1)
    with patch("backend.main.score_intent", side_effect=scores):
        res = client.post("/api/query", json={"query": "bvas threshold boundary", "language": "en"})

    assert res.status_code == 200
    item = res.json()["results"][0]
    assert item["fallback"] is False
    assert item["intent_id"] == "bvas_accreditation_2026"
    assert item["confidence"] == 0.65
    assert item["answer"].endswith("[Source: Electoral Act 2026, Section 47(2)\u2013(3)]")


@pytest.mark.parametrize(
    "query",
    [
        "How do I apply for a Nigerian international passport in Abuja?",
        "Who should I vote for between Obi and Tinubu?",
        "Can I vote online or by SMS from my house?",
        "Tell me who is winning the vote count in Kano right now?",
        "What is the weather forecast for Lagos tomorrow?",
        "",
        "   ",
    ],
)
def test_out_of_scope_queries_return_exact_fallback(query):
    """Out-of-scope, partisan, and empty queries must never guess and must refuse safely."""
    res = client.post("/api/query", json={"query": query, "language": "en"})
    assert res.status_code == 200
    results = res.json()["results"]
    assert len(results) == 1
    item = results[0]
    assert item["fallback"] is True
    assert item["confidence"] < SIMILARITY_THRESHOLD
    if is_partisan_query(query):
        # Partisan baiting is intercepted by the non-partisan guardrail before retrieval.
        assert item["intent_id"] == "refusal_non_partisan"
        assert item["answer"] == PARTISAN_REFUSAL_MSG
    else:
        assert item["intent_id"] == "fallback_no_match"
        assert item["answer"] == (
            "I do not have verified official INEC information regarding this query. "
            "Please consult your Polling Unit Presiding Officer."
        )


@pytest.mark.parametrize(
    "query,expected_intent,expected_source",
    [
        (
            "What happens if the BVAS machine fails?",
            "bvas_accreditation_2026",
            "[Source: Electoral Act 2026, Section 47(2)\u2013(3)]",
        ),
        (
            "What happens if I am in the queue at 2:30 PM?",
            "queue_cutoff_230pm",
            "[Source: INEC Regulations 2026, Reg 28]",
        ),
        (
            "How should I fold my ballot paper?",
            "valid_thumbprint_fold",
            "[Source: INEC Voter Education Manual]",
        ),
        (
            "What support exists for blind or deaf PWD voters?",
            "pwd_assistive_rights",
            "[Source: Electoral Act 2026, Section 54; INEC PWD Framework]",
        ),
        (
            "Must the presiding officer paste Form EC8A?",
            "open_count_ec8a",
            "[Source: Electoral Act 2026, Section 60; INEC Collation Regulations]",
        ),
    ],
)
def test_valid_queries_enforce_statutory_citation_suffix(query, expected_intent, expected_source):
    """Every valid response must score >= 0.65 and append its exact [Source: ...] citation."""
    res = client.post("/api/query", json={"query": query, "language": "en"})
    assert res.status_code == 200
    results = res.json()["results"]
    assert len(results) >= 1
    top = results[0]
    assert top["fallback"] is False
    assert top["intent_id"] == expected_intent
    assert top["confidence"] >= SIMILARITY_THRESHOLD
    assert top["answer"].endswith(expected_source)


@pytest.mark.parametrize("lang", ["en", "pcm", "ha"])
def test_all_verified_intents_include_source_tag_in_all_languages(lang):
    """Every verified intent answer in every supported language must enforce [Source: ...]."""
    for intent in VERIFIED_INTENTS:
        cited = format_cited_answer(intent[lang], intent["citation"])
        assert cited.endswith(f"[Source: {intent['citation']}]")
        # Idempotent: calling twice does not duplicate the source tag
        assert format_cited_answer(cited, intent["citation"]) == cited


def test_retrieve_verified_intents_excludes_below_threshold():
    """Secondary intents below 0.65 must not leak into matched results."""
    matched, top_score = retrieve_verified_intents("What happens if BVAS fails?")
    assert top_score >= SIMILARITY_THRESHOLD
    assert all(score >= SIMILARITY_THRESHOLD for score, _ in matched)


def test_scorer_metadata_reported_on_api_endpoints():
    """Root and /api/intents endpoints must accurately disclose the active sparse scorer."""
    root_data = client.get("/").json()
    intents_data = client.get("/api/intents").json()
    assert root_data["scorer"] == SCORER_NAME == "sparse_token_char4_cosine"
    assert intents_data["scorer"] == SCORER_NAME
    assert intents_data["similarity_threshold"] == SIMILARITY_THRESHOLD


def test_csv_corpus_utterances_loaded_from_single_source():
    """Curated CSV utterances must load for mapped intents without hardcoding duplicates."""
    loaded = load_csv_corpus_utterances()
    assert "queue_cutoff_230pm" in loaded and len(loaded["queue_cutoff_230pm"]) >= 3
    assert "pwd_assistive_rights" in loaded and len(loaded["pwd_assistive_rights"]) >= 3
    assert "open_count_ec8a" in loaded and len(loaded["open_count_ec8a"]) >= 3


def test_similarity_threshold_is_configurable():
    """SIMILARITY_THRESHOLD config must control retrieval cutoff dynamically."""
    with patch.object(main, "SIMILARITY_THRESHOLD", 0.99):
        with patch("backend.main.score_intent", return_value=0.80):
            res = client.post("/api/query", json={"query": "bvas threshold test", "language": "en"})
    assert res.status_code == 200
    assert res.json()["results"][0]["fallback"] is True
