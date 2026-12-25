"""
Backend Security, Webhook Validation, Keyed Hashing, Recovery, GSM-7 & Simulator Audit Test Suite
Branch: fix/backend-config-audit
Engineer: Olalekan Olatunbosun
"""

import logging
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend import main
from backend.main import (
    app,
    hash_phone,
    session_manager,
    rate_limiter,
    is_gsm7,
    gsm7_length,
    USSD_RESPONSES,
    TOPIC_MENUS,
    ROOT_MENU,
    INVALID_LANG_PROMPT,
    INVALID_TOPIC_PROMPT,
    NDPA2023LogFilter,
)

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


def test_webhook_secret_path_rejected_when_secret_unset():
    """Verify POST /api/ussd/{anything} is strictly rejected if WEBHOOK_SECRET is unset."""
    with patch.object(main, "WEBHOOK_SECRET", ""):
        res = client.post("/api/ussd/anything", data={
            "sessionId": "test-unset-secret",
            "serviceCode": "*384*24#",
            "phoneNumber": "+2348012345678",
            "text": ""
        })
        assert res.status_code == 401


def test_webhook_secret_header_and_path_authorization():
    """Verify webhook secret validates X-Webhook-Secret header and /api/ussd/{token} path."""
    secret = "superSecretUssdToken123"
    assert main.URL_SAFE_SECRET_REGEX.match(secret)
    assert not main.URL_SAFE_SECRET_REGEX.match("bad/secret?with#chars")

    with patch.object(main, "WEBHOOK_SECRET", secret):
        # 1. No secret -> rejected
        res_unauth = client.post("/api/ussd", data={
            "sessionId": "test-sec-1",
            "serviceCode": "*384*24#",
            "phoneNumber": "+2348012345678",
            "text": ""
        })
        assert res_unauth.status_code == 401

        # 2. Query string secret rejected (prevents access log leakage)
        res_query = client.post(f"/api/ussd?secret={secret}", data={
            "sessionId": "test-sec-query",
            "serviceCode": "*384*24#",
            "phoneNumber": "+2348012345678",
            "text": ""
        })
        assert res_query.status_code == 401

        # 3. Valid X-Webhook-Secret header -> allowed
        res_header = client.post(
            "/api/ussd",
            data={
                "sessionId": "test-sec-2",
                "serviceCode": "*384*24#",
                "phoneNumber": "+2348012345678",
                "text": ""
            },
            headers={"X-Webhook-Secret": secret}
        )
        assert res_header.status_code == 200
        assert res_header.text.startswith("CON Welcome")

        # 4. Valid Africa's Talking callback path token -> allowed
        res_path = client.post(
            f"/api/ussd/{secret}",
            data={
                "sessionId": "test-sec-3",
                "serviceCode": "*384*24#",
                "phoneNumber": "+2348012345678",
                "text": ""
            },
        )
        assert res_path.status_code == 200
        assert res_path.text.startswith("CON Welcome")

        # 5. Wrong callback path token -> rejected even if header matches
        res_bad_path = client.post(
            "/api/ussd/wrong-token",
            data={
                "sessionId": "test-sec-4",
                "serviceCode": "*384*24#",
                "phoneNumber": "+2348012345678",
                "text": ""
            },
            headers={"X-Webhook-Secret": secret},
        )
        assert res_bad_path.status_code == 401

        # 6. Access-log redaction filter scrubs path secret
        record = logging.LogRecord(
            name="uvicorn.access",
            level=logging.INFO,
            pathname="",
            lineno=0,
            msg='127.0.0.1 - "POST /api/ussd/%s HTTP/1.1" 200',
            args=(secret,),
            exc_info=None,
        )
        NDPA2023LogFilter().filter(record)
        formatted = record.getMessage()
        assert secret not in formatted
        assert "[REDACTED_SECRET]" in formatted


def test_simulator_endpoint_independent_of_webhook_secret():
    """Verify browser simulator endpoint operates without needing Africa's Talking secret."""
    with patch.object(main, "WEBHOOK_SECRET", "production-secret-gateway-only"):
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

    r1 = client.post("/api/ussd", data={"sessionId": sess_id, "serviceCode": "*384*24#", "phoneNumber": phone, "text": ""})
    assert r1.text.startswith("CON Welcome")

    r2 = client.post("/api/ussd", data={"sessionId": sess_id, "serviceCode": "*384*24#", "phoneNumber": phone, "text": "9"})
    assert r2.text.startswith("CON Invalid choice. Select language:")
    assert is_gsm7(r2.text) and gsm7_length(r2.text) <= 160

    r3 = client.post("/api/ussd", data={"sessionId": sess_id, "serviceCode": "*384*24#", "phoneNumber": phone, "text": "9*1"})
    assert r3.text.startswith("CON 1. Polling Rules")
    assert is_gsm7(r3.text) and gsm7_length(r3.text) <= 160

    r4 = client.post("/api/ussd", data={"sessionId": sess_id, "serviceCode": "*384*24#", "phoneNumber": phone, "text": "9*1*8"})
    assert r4.text.startswith("CON Invalid option. Please select 1, 2, 3, or 4:")
    assert is_gsm7(r4.text) and gsm7_length(r4.text) <= 160

    r5 = client.post("/api/ussd", data={"sessionId": sess_id, "serviceCode": "*384*24#", "phoneNumber": phone, "text": "9*1*8*2"})
    assert r5.text.startswith("END")
    assert "2:30pm" in r5.text
    assert is_gsm7(r5.text) and gsm7_length(r5.text) <= 160


def test_expired_redis_session_path_replay_recovery():
    """
    Verify expired sessions (e.g. Africa's Talking call outlasting 60s Redis TTL)
    still resolve to the exact answer from cumulative `text` path.
    """
    with patch.object(session_manager, "get_session", return_value=None):
        # 1. Direct path 1*2 with expired/missing Redis state
        r_direct = client.post("/api/ussd", data={
            "sessionId": "expired-sess-100",
            "serviceCode": "*384*24#",
            "phoneNumber": "+2348012345678",
            "text": "1*2",
        })
        assert r_direct.status_code == 200
        assert r_direct.text == USSD_RESPONSES[("1", "2")]

        # 2. Compound path with prior invalid attempts 9*1*8*2 when Redis expired
        r_complex = client.post("/api/ussd", data={
            "sessionId": "expired-sess-101",
            "serviceCode": "*384*24#",
            "phoneNumber": "+2348012345678",
            "text": "9*1*8*2",
        })
        assert r_complex.status_code == 200
        assert r_complex.text == USSD_RESPONSES[("1", "2")]

        # 3. Topic menu replay 9*1 when Redis expired
        r_menu = client.post("/api/ussd", data={
            "sessionId": "expired-sess-102",
            "serviceCode": "*384*24#",
            "phoneNumber": "+2348012345678",
            "text": "9*1",
        })
        assert r_menu.status_code == 200
        assert r_menu.text == TOPIC_MENUS["1"]


def test_gsm7_encoding_and_160_septet_strict_bounds_on_all_responses():
    """Verify every menu string, invalid prompt, and terminal USSD response uses GSM-7 and <= 160 septets."""
    all_menus = {
        "ROOT_MENU": ROOT_MENU,
        "INVALID_LANG_PROMPT": INVALID_LANG_PROMPT,
        "INVALID_TOPIC_PROMPT": INVALID_TOPIC_PROMPT,
        **{f"TOPIC_MENU_{k}": v for k, v in TOPIC_MENUS.items()},
    }
    for name, text in all_menus.items():
        assert text.startswith("CON "), f"Menu {name} must start with 'CON '"
        assert is_gsm7(text), f"Menu {name} contains non-GSM-7 characters: {text!r}"
        assert gsm7_length(text) <= 160, f"Menu {name} exceeded 160 septets: {gsm7_length(text)}"

    for key, text in USSD_RESPONSES.items():
        assert is_gsm7(text), f"Response {key} contains non-GSM-7 characters: {text!r}"
        assert gsm7_length(text) <= 160, f"Response {key} exceeded 160 septets: {gsm7_length(text)}"
        assert text.startswith("END ")


def test_proxy_aware_rate_limiter_per_session_shared_wifi():
    """
    Verify rightmost proxy-appended X-Forwarded-For IP + sessionId keying protects simulator
    without throttling distinct judge sessions sharing the same Wi-Fi NAT IP, and prevents
    spoofed leftmost X-Forwarded-For entries from resetting rate limits.
    """
    shared_wifi_ip = "203.0.113.50"

    # Judge A hits 30 requests on session A (even with rotating spoofed leftmost headers) -> allowed
    for i in range(30):
        headers = {"X-Forwarded-For": f"198.51.100.{i}, {shared_wifi_ip}"}
        res = client.post(
            "/api/simulator/ussd",
            json={"sessionId": "judge-a-sess", "text": ""},
            headers=headers,
        )
        assert res.status_code == 200
        assert res.text.startswith("CON Welcome")

    # Judge A's 31st request with a NEW random spoofed leftmost header -> STILL throttled!
    res_throttled = client.post(
        "/api/simulator/ussd",
        json={"sessionId": "judge-a-sess", "text": ""},
        headers={"X-Forwarded-For": f"192.0.2.99, {shared_wifi_ip}"},
    )
    assert res_throttled.status_code == 200
    assert "rate limit exceeded" in res_throttled.text.lower()

    # Judge B on the SAME Wi-Fi IP with session B -> still works normally
    res_judge_b = client.post(
        "/api/simulator/ussd",
        json={"sessionId": "judge-b-sess", "text": ""},
        headers={"X-Forwarded-For": shared_wifi_ip},
    )
    assert res_judge_b.status_code == 200
    assert res_judge_b.text.startswith("CON Welcome")


def test_proxy_ip_header_and_two_hop_render_xff_spoof_resistance():
    """
    Verify Render's 2-proxy chain (Cloudflare -> Render router) cannot be bypassed by
    spoofed leftmost X-Forwarded-For values, both via True-Client-IP and TRUSTED_PROXY_HOPS=2.
    """
    # 1. With TRUSTED_PROXY_HOPS=2 (Cloudflare + Render internal router), ips[-2] is the real client IP
    real_ip = "203.0.113.55"
    cf_edge_ip = "108.162.192.10"
    with patch.object(main, "PROXY_IP_HEADER", ""), patch.object(main, "TRUSTED_PROXY_HOPS", 2):
        for i in range(30):
            res = client.post(
                "/api/simulator/ussd",
                json={"sessionId": "render-2hop-sess", "text": ""},
                headers={"X-Forwarded-For": f"198.51.100.{i}, {real_ip}, {cf_edge_ip}"},
            )
            assert res.status_code == 200
            assert res.text.startswith("CON Welcome")

        # 31st request with a fresh spoofed leftmost IP -> STILL throttled on real_ip
        res_throttled = client.post(
            "/api/simulator/ussd",
            json={"sessionId": "render-2hop-sess", "text": ""},
            headers={"X-Forwarded-For": f"192.0.2.250, {real_ip}, {cf_edge_ip}"},
        )
        assert res_throttled.status_code == 200
        assert "rate limit exceeded" in res_throttled.text.lower()

    # 2. With PROXY_IP_HEADER="True-Client-IP" (Render default in render.yaml), XFF spoofing is ignored
    with patch.object(main, "PROXY_IP_HEADER", "True-Client-IP"):
        for i in range(30):
            res = client.post(
                "/api/simulator/ussd",
                json={"sessionId": "true-client-sess", "text": ""},
                headers={"True-Client-IP": "203.0.113.77", "X-Forwarded-For": f"1.2.3.{i}"},
            )
            assert res.status_code == 200
            assert res.text.startswith("CON Welcome")

        res_throttled_tc = client.post(
            "/api/simulator/ussd",
            json={"sessionId": "true-client-sess", "text": ""},
            headers={"True-Client-IP": "203.0.113.77", "X-Forwarded-For": "9.9.9.9"},
        )
        assert res_throttled_tc.status_code == 200
        assert "rate limit exceeded" in res_throttled_tc.text.lower()


def test_safe_end_fallback_and_configurable_ussd_code():
    """Verify outage fallback returns safe END message using configured AT_USSD_CODE."""
    with patch.object(main, "AT_USSD_CODE", "*384*999#"), \
         patch.object(session_manager, "save_session", side_effect=RuntimeError("Redis cluster failure")):
        res = client.post("/api/ussd", data={
            "sessionId": "test-outage-001",
            "serviceCode": "*384*999#",
            "phoneNumber": "+2348012345678",
            "text": "1"
        })
        assert res.status_code == 200
        assert res.text == "END Service temporarily unavailable. Please dial *384*999# again shortly."
        assert is_gsm7(res.text) and gsm7_length(res.text) <= 160


def test_health_check_reports_redis_status():
    """Verify /health endpoint monitors redis connectivity."""
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert "redis" in data
    assert "timestamp" in data


def test_security_headers_present_on_api_responses():
    """Verify baseline defensive security headers are attached to API responses."""
    res = client.get("/health")
    assert res.status_code == 200
    assert res.headers.get("x-content-type-options") == "nosniff"
    assert res.headers.get("x-frame-options") == "DENY"
    assert res.headers.get("referrer-policy") == "no-referrer"


def test_docs_and_openapi_disabled_in_production_and_enabled_in_development():
    """Verify /docs, /redoc, and /openapi.json are disabled when ENVIRONMENT=production."""
    import os
    import subprocess
    import sys
    from pathlib import Path

    # Development (current process) exposes OpenAPI docs
    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200
    assert client.get("/openapi.json").status_code == 200

    # Production (isolated subprocess so module singletons are not reloaded)
    repo_root = str(Path(__file__).resolve().parents[2])
    env = {**os.environ, "ENVIRONMENT": "production", "PYTHONPATH": repo_root}
    code = (
        "from fastapi.testclient import TestClient; "
        "from backend.main import app; "
        "c = TestClient(app); "
        "assert c.get('/docs').status_code == 404; "
        "assert c.get('/redoc').status_code == 404; "
        "assert c.get('/openapi.json').status_code == 404"
    )
    subprocess.run([sys.executable, "-c", code], env=env, cwd=repo_root, check=True)


def test_rate_limit_on_query_and_voice_endpoints():
    """Verify /api/query and /api/voice enforce 120 req/min per client IP."""
    query_ip = "198.51.100.201"
    for _ in range(120):
        res = client.post(
            "/api/query",
            json={"query": "What is Form EC8A?", "language": "en"},
            headers={"X-Forwarded-For": query_ip},
        )
        assert res.status_code == 200
    throttled_q = client.post(
        "/api/query",
        json={"query": "What is Form EC8A?", "language": "en"},
        headers={"X-Forwarded-For": query_ip},
    )
    assert throttled_q.status_code == 429

    voice_ip = "198.51.100.202"
    for _ in range(120):
        res = client.post(
            "/api/voice",
            data={"sessionId": "v-rl", "callerNumber": "+2348000000000", "isActive": "1"},
            headers={"X-Forwarded-For": voice_ip},
        )
        assert res.status_code == 200
    throttled_v = client.post(
        "/api/voice",
        data={"sessionId": "v-rl", "callerNumber": "+2348000000000", "isActive": "1"},
        headers={"X-Forwarded-For": voice_ip},
    )
    assert throttled_v.status_code == 429
