"""
Contract Integration Tests for Endpoint 1 (POST /api/ussd)
Branch: feat/ussd-webhook-contract
Engineer: Olalekan Olatunbosun
"""

import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_ussd_form_encoded_contract():
    """Verify Africa's Talking form-encoded payload returns plaintext CON/END with 200 OK."""
    response = client.post(
        "/api/ussd",
        data={
            "sessionId": "test-telco-session-001",
            "serviceCode": "*384*24#",
            "phoneNumber": "+2348012345678",
            "text": ""
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert response.text.startswith("CON ")
    assert "VoterVoice" in response.text


def test_ussd_json_contract_simulator():
    """Verify Martha's Next.js web simulator JSON payload returns plaintext with 200 OK."""
    response = client.post(
        "/api/ussd",
        json={
            "sessionId": "test-sim-session-002",
            "serviceCode": "*384*24#",
            "phoneNumber": "+2348000000000",
            "text": "1"
        },
        headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert response.text.startswith("CON ")


def test_ussd_empty_or_optional_fields_resilience():
    """Verify missing optional parameters do not trigger 422 Unprocessable Entity."""
    response = client.post("/api/ussd", data={})
    assert response.status_code == 200
    assert response.text.startswith("CON ")
