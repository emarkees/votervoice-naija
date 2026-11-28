"""
USSD 3-Tier State Machine & GSM Character Limits Test Suite
Branch: feat/ussd-state-machine
Engineer: Olalekan Olatunbosun
"""

import pytest
from fastapi.testclient import TestClient
from backend.main import app, USSD_RESPONSES

client = TestClient(app)

def test_level_0_menu_gsm_limit():
    """Verify Level 0 Welcome & Language Menu is strictly <= 160 chars."""
    res = client.post("/api/ussd", data={"text": ""})
    assert res.status_code == 200
    assert res.text.startswith("CON ")
    assert len(res.text) <= 160
    assert "1. English" in res.text
    assert "2. Pidgin" in res.text
    assert "3. Hausa" in res.text


@pytest.mark.parametrize("code,name", [
    ("1", "English"),
    ("2", "Pidgin"),
    ("3", "Hausa"),
])
def test_level_1_menus_gsm_limit(code, name):
    """Verify Level 1 topic menus across all languages are strictly <= 160 chars."""
    res = client.post("/api/ussd", data={"text": code})
    assert res.status_code == 200
    assert res.text.startswith("CON ")
    assert len(res.text) <= 160, f"{name} menu exceeded 160 chars ({len(res.text)})"


@pytest.mark.parametrize("path,expected_citation", [
    ("1*1", "Sec 60"),
    ("1*2", "INEC Reg 28"),
    ("1*3", "Sec 47"),
    ("1*4", "Sec 54"),
    ("2*1", "Sec 60"),
    ("2*2", "INEC Reg 28"),
    ("2*3", "Sec 47"),
    ("2*4", "Sec 54"),
    ("3*1", "Sec 60"),
    ("3*2", "INEC Reg 28"),
    ("3*3", "Sec 47"),
    ("3*4", "Sec 54"),
])
def test_level_2_all_endpoints_gsm_limit_and_legal_grounding(path, expected_citation):
    """Verify all 12 Level 2 statutory endpoints terminate with END, cite 2026 law, and are <= 160 chars."""
    res = client.post("/api/ussd", data={"text": path})
    assert res.status_code == 200
    assert res.text.startswith("END "), f"Path {path} did not terminate with END"
    assert len(res.text) <= 160, f"Path {path} exceeded GSM limit ({len(res.text)} chars): {res.text}"
    assert expected_citation in res.text, f"Path {path} missing statutory citation {expected_citation}"
    assert "2022" not in res.text, f"Path {path} incorrectly cited repealed 2022 Act: {res.text}"


def test_invalid_choices_prompt_gracefully():
    """Verify invalid navigation choices prompt user with CON and remain <= 160 chars."""
    res_lang = client.post("/api/ussd", data={"text": "9"})
    assert res_lang.status_code == 200
    assert res_lang.text.startswith("CON ")
    assert len(res_lang.text) <= 160

    res_topic = client.post("/api/ussd", data={"text": "1*9"})
    assert res_topic.status_code == 200
    assert res_topic.text.startswith("CON ")
    assert len(res_topic.text) <= 160
