"""
NDPA 2023 Caller Privacy & Anonymization Test Suite
Branch: feat/ndpa-privacy-hashing
Engineer: Olalekan Olatunbosun
"""

import pytest
from fastapi.testclient import TestClient
from backend.main import app, hash_phone, PHONE_REGEX

client = TestClient(app)

def test_hash_phone_sha256_truncation():
    """Verify phone numbers are deterministically hashed to 12 hex characters."""
    raw_num = "+2348012345678"
    digest = hash_phone(raw_num)
    assert len(digest) == 12
    assert digest != raw_num
    # Determinism
    assert hash_phone(raw_num) == digest
    # Handling none or empty
    assert hash_phone(None) == "anonymous"
    assert hash_phone("") == "anonymous"
    assert hash_phone("   ") == "anonymous"


def test_zero_raw_phone_numbers_in_logs(caplog):
    """Verify logging interceptor filters any raw Nigerian phone numbers from logs."""
    raw_phone = "+2348099887766"
    with caplog.at_level("INFO"):
        client.post("/api/ussd", data={
            "sessionId": "session-audit-ndpa",
            "serviceCode": "*384*24#",
            "phoneNumber": raw_phone,
            "text": ""
        })
    log_text = caplog.text
    # Ensure raw phone number NEVER appears in logs
    assert raw_phone not in log_text, "CRITICAL: Raw MSISDN exposed in logs!"
    # Ensure masked hash appears instead
    expected_hash = hash_phone(raw_phone)
    assert expected_hash in log_text


def test_phone_regex_pattern_coverage():
    """Verify regex accurately identifies multiple Nigerian MSISDN formats."""
    samples = ["+2348012345678", "2348123456789", "08031234567", "09012345678"]
    for sample in samples:
        assert PHONE_REGEX.search(sample), f"Failed to match valid phone pattern: {sample}"
