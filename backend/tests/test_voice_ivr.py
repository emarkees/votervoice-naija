"""
Toll-Free IVR Voice Service (0800-VOTE-NG) Test Suite
Branch: feat/voice-ivr-callback
Engineer: Olalekan Olatunbosun
"""

import time
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.main import app, session_manager, hash_phone

client = TestClient(app)

def test_initial_inbound_call_tier0_language_menu():
    """Verify initial call to 0800-VOTE-NG returns VoiceXML with language GetDigits menu."""
    sess_id = "test-voice-init-001"
    raw_phone = "+2348031234567"
    
    res = client.post("/api/voice", data={
        "sessionId": sess_id,
        "callerNumber": raw_phone,
        "isActive": "1",
        "direction": "Inbound",
    })
    
    assert res.status_code == 200
    assert "application/xml" in res.headers["content-type"]
    xml = res.text
    assert "<Response>" in xml
    assert "<GetDigits" in xml
    assert "Welcome to VoterVoice Naija" in xml
    assert "For English, press 1" in xml
    assert "For Nigerian Pidgin, press 2" in xml
    assert "For Hausa, press 3" in xml
    assert "<Hangup/>" in xml

    # Verify session recorded
    sess = session_manager.get_session(sess_id)
    assert sess is not None
    assert sess.get("voice_step") == "language_menu"
    assert sess.get("phone_hash") == hash_phone(raw_phone)


def test_voice_language_selection_tier1():
    """Verify selecting a language returns the respective language topic menu."""
    # 1. English
    sess_en = "test-voice-lang-en"
    client.post("/api/voice", data={"sessionId": sess_en, "callerNumber": "+2348000000001", "isActive": "1"})
    res_en = client.post("/api/voice", data={"sessionId": sess_en, "callerNumber": "+2348000000001", "dtmfDigits": "1"})
    assert res_en.status_code == 200
    assert "VoterVoice English Menu" in res_en.text
    assert "Press 1 for Polling Unit" in res_en.text
    assert "2:30 PM Queue Protection Right" in res_en.text

    # 2. Pidgin
    sess_pcm = "test-voice-lang-pcm"
    client.post("/api/voice", data={"sessionId": sess_pcm, "callerNumber": "+2348000000002", "isActive": "1"})
    res_pcm = client.post("/api/voice", data={"sessionId": sess_pcm, "callerNumber": "+2348000000002", "dtmfDigits": "2"})
    assert res_pcm.status_code == 200
    assert "VoterVoice Pidgin Menu" in res_pcm.text
    assert "Press 2 for 2:30 PM Queue Right" in res_pcm.text

    # 3. Hausa
    sess_ha = "test-voice-lang-ha"
    client.post("/api/voice", data={"sessionId": sess_ha, "callerNumber": "+2348000000003", "isActive": "1"})
    res_ha = client.post("/api/voice", data={"sessionId": sess_ha, "callerNumber": "+2348000000003", "dtmfDigits": "3"})
    assert res_ha.status_code == 200
    assert "VoterVoice Hausa Menu" in res_ha.text
    assert "Latsa 1 don Dokokin Wurin Zabe" in res_ha.text


def test_voice_statutory_content_delivery_tier2():
    """Verify selecting a topic returns statutory information grounded in Electoral Act 2026."""
    sess_id = "test-voice-topic-flow"
    caller = "+2348099887766"
    
    # Step 0: Welcome
    client.post("/api/voice", data={"sessionId": sess_id, "callerNumber": caller, "isActive": "1"})
    
    # Step 1: Select English
    client.post("/api/voice", data={"sessionId": sess_id, "callerNumber": caller, "dtmfDigits": "1"})
    
    # Step 2: Select Option 2 (2:30 PM Queue Right)
    res = client.post("/api/voice", data={"sessionId": sess_id, "callerNumber": caller, "dtmfDigits": "2"})
    assert res.status_code == 200
    assert "Clause 28" in res.text
    assert "inviolable legal right" in res.text
    assert "2:30 PM" in res.text
    assert "<Hangup/>" in res.text


def test_voice_compound_digits_and_json_support():
    """Verify single-shot compound input (e.g. 1*3) and JSON simulator payloads work seamlessly."""
    # JSON payload with compound DTMF
    res = client.post("/api/voice", json={
        "sessionId": "sim-voice-compound",
        "callerNumber": "+2348011223344",
        "isActive": "1",
        "dtmfDigits": "1*3"  # English -> BVAS rule
    })
    assert res.status_code == 200
    assert "Electoral Act 2026 Section 47" in res.text
    assert "Bimodal Voter Accreditation System" in res.text


def test_voice_call_hangup_notification():
    """Verify carrier hangup notification (isActive=0) safely returns empty VoiceXML."""
    res = client.post("/api/voice", data={
        "sessionId": "test-voice-hangup",
        "callerNumber": "+2348055443322",
        "isActive": "0"
    })
    assert res.status_code == 200
    assert res.text == "<Response/>"


def test_voice_zero_raw_phone_in_logs(caplog):
    """NDPA 2023 Compliance: Verify raw MSISDN never appears in logs during voice calls."""
    raw_phone = "+2348123456789"
    with caplog.at_level("INFO"):
        client.post("/api/voice", data={
            "sessionId": "test-voice-ndpa-log",
            "callerNumber": raw_phone,
            "isActive": "1"
        })
    log_output = caplog.text
    assert raw_phone not in log_output, "CRITICAL: Raw MSISDN exposed in voice call logs!"
    assert hash_phone(raw_phone) in log_output


def test_voice_round_trip_latency_benchmark():
    """Verify 50 sequential voice callbacks respond well below the 800ms budget."""
    durations = []
    for i in range(50):
        t0 = time.perf_counter()
        res = client.post("/api/voice", data={
            "sessionId": f"voice-bench-{i}",
            "callerNumber": "+2348012345678",
            "isActive": "1",
            "dtmfDigits": "1*2"
        })
        t1 = time.perf_counter()
        elapsed_ms = (t1 - t0) * 1000.0
        durations.append(elapsed_ms)
        assert res.status_code == 200
        assert elapsed_ms < 800.0

    avg_ms = sum(durations) / len(durations)
    max_ms = max(durations)
    print(f"\n[VOICE BENCHMARK] 50 Requests -> Avg: {avg_ms:.2f}ms, Max: {max_ms:.2f}ms (Budget: <800ms)")
    assert max_ms < 800.0
