"""
USSD 3-Tier State Machine & GSM Character Limits Test Suite
Branch: feat/ussd-state-machine
Engineer: Olalekan Olatunbosun
"""

import pytest
from fastapi.testclient import TestClient
from backend.main import app, USSD_RESPONSES, is_gsm7, gsm7_length

client = TestClient(app)

def test_level_0_menu_gsm_limit():
    """Verify Level 0 Welcome & Language Menu is strictly GSM-7 and <= 160 septets."""
    res = client.post("/api/ussd", data={"text": ""})
    assert res.status_code == 200
    assert res.text.startswith("CON ")
    assert is_gsm7(res.text)
    assert gsm7_length(res.text) <= 160
    assert "1. English" in res.text
    assert "2. Pidgin" in res.text
    assert "3. Hausa" in res.text


@pytest.mark.parametrize("code,name", [
    ("1", "English"),
    ("2", "Pidgin"),
    ("3", "Hausa"),
])
def test_level_1_menus_gsm_limit(code, name):
    """Verify Level 1 topic menus across all languages are strictly GSM-7 and <= 160 septets."""
    res = client.post("/api/ussd", data={"text": code})
    assert res.status_code == 200
    assert res.text.startswith("CON ")
    assert is_gsm7(res.text), f"{name} menu contains non-GSM-7 chars"
    assert gsm7_length(res.text) <= 160, f"{name} menu exceeded 160 septets ({gsm7_length(res.text)})"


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
    """Verify all 12 Level 2 statutory endpoints terminate with END, cite 2026 law, are GSM-7 and <= 160 septets."""
    res = client.post("/api/ussd", data={"text": path})
    assert res.status_code == 200
    assert res.text.startswith("END "), f"Path {path} did not terminate with END"
    assert is_gsm7(res.text), f"Path {path} contains non-GSM-7 chars: {res.text!r}"
    assert gsm7_length(res.text) <= 160, f"Path {path} exceeded GSM limit ({gsm7_length(res.text)} septets): {res.text}"
    assert expected_citation in res.text, f"Path {path} missing statutory citation {expected_citation}"
    assert "2022" not in res.text, f"Path {path} incorrectly cited repealed 2022 Act: {res.text}"


def test_invalid_choices_prompt_gracefully():
    """Verify invalid navigation choices prompt user with CON, remain GSM-7 and <= 160 septets."""
    res_lang = client.post("/api/ussd", data={"text": "9"})
    assert res_lang.status_code == 200
    assert res_lang.text.startswith("CON ")
    assert is_gsm7(res_lang.text)
    assert gsm7_length(res_lang.text) <= 160

    res_topic = client.post("/api/ussd", data={"text": "1*9"})
    assert res_topic.status_code == 200
    assert res_topic.text.startswith("CON ")
    assert is_gsm7(res_topic.text)
    assert gsm7_length(res_topic.text) <= 160


def test_hausa_menu_uses_bukata_spelling():
    """Hausa topic menu must use 'Masu Bukata Ta Musamman' and stay GSM-7 <= 160 septets."""
    res = client.post("/api/ussd", data={"text": "3"})
    assert res.status_code == 200
    assert "4. Masu Bukata Ta Musamman" in res.text
    assert "Buqata" not in res.text
    assert is_gsm7(res.text)
    assert gsm7_length(res.text) <= 160
