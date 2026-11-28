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
