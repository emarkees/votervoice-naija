"""
Backend Security, Webhook Validation, Keyed Hashing, Recovery & Simulator Audit Test Suite
Branch: fix/backend-config-audit
Engineer: Olalekan Olatunbosun
"""

import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from backend import main
from backend.main import app, hash_phone, session_manager, rate_limiter

client = TestClient(app)

def test_keyed_hmac_phone_hashing():
    """Verify phone hashing dynamically supports keyed HMAC when salt is configured."""
    raw_phone = "+2348012345678"
    
    # 1. Unsalted baseline
    with patch.object(main, "PHONE_HASH_SALT", ""):
        hash_standard = main.hash_phone(raw_phone)
        assert len(hash_standard) == 12
        assert hash_standard == main.hash_phone(raw_phone)

    # 2. Keyed HMAC mode
    with patch.object(main, "PHONE_HASH_SALT", "secret-ndpa-salt-key"):
        hash_keyed = main.hash_phone(raw_phone)
        assert len(hash_keyed) == 12
        assert hash_keyed != hash_standard
        assert hash_keyed == main.hash_phone(raw_phone)


def test_webhook_secret_authorization():
    """Verify webhook secret verification prevents unauthorized access when enabled."""
    with patch.object(main, "WEBHOOK_SECRET", "super-secret-ussd-token"):
        # Without secret header -> rejected
        res_unauthorized = client.post("/api/ussd", data={
            "sessionId": "test-sec-1",
            "serviceCode": "*384*24#",
            "phoneNumber": "+2348012345678",
            "text": ""
        })
        assert res_unauthorized.status_code == 401

        # With valid X-Webhook-Secret header -> allowed
        res_authorized = client.post(
            "/api/ussd",
            data={
                "sessionId": "test-sec-2",
                "serviceCode": "*384*24#",
                "phoneNumber": "+2348012345678",
                "text": ""
            },
            headers={"X-Webhook-Secret": "super-secret-ussd-token"}
        )
        assert res_authorized.status_code == 200
        assert res_authorized.text.startswith("CON Welcome")


def test_simulator_endpoint_independent_of_webhook_secret():
    """Verify browser simulator endpoint operates securely without needing Africa's Talking secret."""
    with patch.object(main, "WEBHOOK_SECRET", "production-secret-gateway-only"):
        # Calling simulator endpoint directly without any secret header
        res = client.post("/api/simulator/ussd", json={
            "sessionId": "browser-sim-sess-001",
            "serviceCode": "*384*24#",
            "phoneNumber": "+2348012345678",
            "text": ""
        })
        assert res.status_code == 200
        assert res.text.startswith("CON Welcome to VoterVoice Naija")


def test_invalid_input_recovery_at_all_levels():
    """Verify session recovers from invalid inputs without crashing or stranding the user."""
    sess_id = "test-recovery-session-777"
    phone = "+2348099881122"

    # Step 1: User starts session
    r1 = client.post("/api/ussd", data={"sessionId": sess_id, "serviceCode": "*384*24#", "phoneNumber": phone, "text": ""})
    assert r1.text.startswith("CON Welcome")

    # Step 2: User inputs invalid language choice '9'
    r2 = client.post("/api/ussd", data={"sessionId": sess_id, "serviceCode": "*384*24#", "phoneNumber": phone, "text": "9"})
    assert r2.text.startswith("CON Invalid choice. Select language:")
    assert len(r2.text) <= 160

    # Step 3: User recovers by entering '1' (English) -> Cumulative input '9*1'
    r3 = client.post("/api/ussd", data={"sessionId": sess_id, "serviceCode": "*384*24#", "phoneNumber": phone, "text": "9*1"})
    assert r3.text.startswith("CON 1. Polling Rules")
    assert len(r3.text) <= 160

    # Step 4: User inputs invalid topic choice '8' -> Cumulative input '9*1*8'
    r4 = client.post("/api/ussd", data={"sessionId": sess_id, "serviceCode": "*384*24#", "phoneNumber": phone, "text": "9*1*8"})
    assert r4.text.startswith("CON Invalid option. Please select 1, 2, 3, or 4:")
    assert len(r4.text) <= 160

    # Step 5: User recovers by entering '2' (2:30 PM Queue Right) -> Cumulative input '9*1*8*2'
    r5 = client.post("/api/ussd", data={"sessionId": sess_id, "serviceCode": "*384*24#", "phoneNumber": phone, "text": "9*1*8*2"})
    assert r5.text.startswith("END")
    assert "2:30pm" in r5.text
    assert len(r5.text) <= 160


def test_gsm_160_character_strict_bounds_on_all_responses():
    """Verify every single CON and END message strictly complies with <= 160 GSM standard."""
    from backend.main import USSD_RESPONSES

    # Verify all terminal responses
    for key, text in USSD_RESPONSES.items():
        assert len(text) <= 160, f"Response {key} exceeds 160 chars: ({len(text)}) '{text}'"
        assert text.startswith("END ")


def test_rate_limiter_protection():
    """Verify rate limiter blocks excessive requests per client key."""
    client_key = "test-rate-limit-client"
    # Execute allowed requests
    for _ in range(30):
        assert rate_limiter.is_allowed(client_key) is True
    # 31st request exceeds window
    assert rate_limiter.is_allowed(client_key) is False


def test_safe_end_fallback_on_unhandled_failure():
    """Verify unexpected processing/Redis errors return safe END response instead of 500."""
    with patch.object(session_manager, "save_session", side_effect=RuntimeError("Redis cluster failure")):
        res = client.post("/api/ussd", data={
            "sessionId": "test-outage-001",
            "serviceCode": "*384*24#",
            "phoneNumber": "+2348012345678",
            "text": "1"
        })
        assert res.status_code == 200
        assert res.text.startswith("END")
        assert "Service temporarily unavailable" in res.text


def test_health_check_reports_redis_status():
    """Verify /health endpoint monitors redis connectivity."""
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert "redis" in data
    assert "timestamp" in data
