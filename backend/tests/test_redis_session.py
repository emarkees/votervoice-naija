"""
Redis Session State & Latency Budget Test Suite
Branch: feat/redis-session-cache
Engineer: Olalekan Olatunbosun
"""

import time
import pytest
from fastapi.testclient import TestClient
from backend.main import app, session_manager

client = TestClient(app)

def test_session_manager_save_and_retrieve():
    """Verify session data is stored and retrieved properly within TTL."""
    sess_id = "test-session-ttl-123"
    session_manager.save_session(sess_id, {"lang": "pcm", "step": "level_1"})
    
    retrieved = session_manager.get_session(sess_id)
    assert retrieved is not None
    assert retrieved["lang"] == "pcm"
    assert retrieved["step"] == "level_1"
    assert "updated_at" in retrieved


def test_session_manager_nonexistent_returns_none():
    """Verify non-existent session IDs safely return None."""
    assert session_manager.get_session("non-existent-session-id-999") is None


def test_session_state_saved_during_ussd_callback():
    """Verify each USSD callback automatically persists state to session manager."""
    sess_id = "test-ussd-flow-007"
    res = client.post("/api/ussd", data={
        "sessionId": sess_id,
        "serviceCode": "*384*24#",
        "phoneNumber": "+2348012345678",
        "text": "1"
    })
    assert res.status_code == 200
    sess = session_manager.get_session(sess_id)
    assert sess is not None
    assert sess["input_text"] == "1"
    assert sess["service_code"] == "*384*24#"


def test_round_trip_latency_benchmark():
    """Verify 50 sequential requests execute well below the 800ms budget."""
    durations = []
    for i in range(50):
        t0 = time.perf_counter()
        res = client.post("/api/ussd", data={
            "sessionId": f"perf-session-{i}",
            "serviceCode": "*384*24#",
            "phoneNumber": "+2348012345678",
            "text": "1*2"
        })
        t1 = time.perf_counter()
        elapsed_ms = (t1 - t0) * 1000.0
        durations.append(elapsed_ms)
        assert res.status_code == 200
        assert elapsed_ms < 800.0
    
    avg_latency = sum(durations) / len(durations)
    max_latency = max(durations)
    print(f"\n[BENCHMARK] 50 Requests -> Avg: {avg_latency:.2f}ms, Max: {max_latency:.2f}ms (Budget: <800ms)")
    assert max_latency < 800.0


def test_real_redis_ttl_and_health_when_connected():
    """Verify real Redis persistence TTL=60s and healthcheck when running against live Redis."""
    if session_manager.redis_client is None:
        pytest.skip("Live Redis daemon not connected (running in fallback mode)")

    assert session_manager.is_healthy() is True
    sess_id = "test-live-redis-ttl-check"
    session_manager.save_session(sess_id, {"validated_lang": "1", "current_step": "TOPIC_MENU"})

    ttl = session_manager.redis_client.ttl(f"ussd:session:{sess_id}")
    assert 0 < ttl <= 60

    # Simulate session expiration on live Redis and verify cumulative USSD path still resolves
    session_manager.redis_client.delete(f"ussd:session:{sess_id}")
    assert session_manager.get_session(sess_id) is None

    res = client.post("/api/ussd", data={
        "sessionId": sess_id,
        "serviceCode": "*384*24#",
        "phoneNumber": "+2348012345678",
        "text": "1*2"
    })
    assert res.status_code == 200
    assert res.text.startswith("END Any voter on queue by 2:30pm")
