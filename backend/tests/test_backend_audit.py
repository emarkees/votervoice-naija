"""
Backend Security, Webhook Validation, Keyed Hashing & Resilience Audit Test Suite
Branch: fix/backend-config-audit
Engineer: Olalekan Olatunbosun
"""

import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from backend import main
from backend.main import app, hash_phone, session_manager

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
    # When WEBHOOK_SECRET is set, requests without valid secret header/param are rejected
    with patch.object(main, "WEBHOOK_SECRET", "super-secret-ussd-token"):
        # Without secret
        res_unauthorized = client.post("/api/ussd", data={
            "sessionId": "test-sec-1",
            "serviceCode": "*384*24#",
            "phoneNumber": "+2348012345678",
            "text": ""
        })
        assert res_unauthorized.status_code == 401

        # With valid header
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
