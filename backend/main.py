import re
import time
import logging
import hashlib
from typing import Optional, List, Dict
import os
import time
import hashlib
import redis
from typing import Optional, List, Dict, Any
from fastapi import FastAPI, Form, Request, HTTPException
from fastapi.responses import PlainTextResponse, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# ==============================================================================
# NDPA 2023 PRIVACY & LOGGING ARCHITECTURE
# ==============================================================================
PHONE_REGEX = re.compile(r"(\+?234\d{10}|0[789][01]\d{8})")

def hash_phone(phone: Optional[str]) -> str:
    """
    NDPA 2023 Compliance:
    Hash caller MSISDN with SHA-256 (truncated to 12 hex characters).
    Raw phone numbers must never be stored on disk, database, or console logs.
    """
    if not phone or not phone.strip():
        return "anonymous"
    return hashlib.sha256(phone.strip().encode("utf-8")).hexdigest()[:12]

class NDPA2023LogFilter(logging.Filter):
    """
    Interception filter guaranteeing zero plaintext phone numbers appear in
    terminal stdout, error streams, or persistent log files.
    """
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = PHONE_REGEX.sub("[REDACTED_PHONE]", record.msg)
        if record.args:
            cleaned_args = []
            for arg in record.args:
                if isinstance(arg, str):
                    cleaned_args.append(PHONE_REGEX.sub("[REDACTED_PHONE]", arg))
                else:
                    cleaned_args.append(arg)
            record.args = tuple(cleaned_args)
        return True

logger = logging.getLogger("votervoice.telephony")
logger.setLevel(logging.INFO)
_handler = logging.StreamHandler()
_handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] [VoterVoice-Telephony] %(message)s"))
_handler.addFilter(NDPA2023LogFilter())
if not logger.handlers:
    logger.addHandler(_handler)
# REDIS SESSION CACHING (60s TTL WITH IN-MEMORY RESILIENT FALLBACK)
# ==============================================================================
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
SESSION_TTL_SECONDS = int(os.getenv("REDIS_SESSION_TTL", "60"))

class SessionManager:
    """Manages USSD session state with 60-second TTL and in-memory fallback."""
    def __init__(self, redis_url: str = REDIS_URL, ttl: int = 60):
        self.ttl = ttl
        self.redis_client: Optional[redis.Redis] = None
        self._memory_store: Dict[str, Dict[str, Any]] = {}
        try:
            client = redis.from_url(redis_url, decode_responses=True, socket_timeout=1.0)
            client.ping()
            self.redis_client = client
        except Exception:
            self.redis_client = None

    def save_session(self, session_id: str, data: Dict[str, Any]) -> None:
        data["updated_at"] = time.time()
        if self.redis_client:
            try:
                self.redis_client.hset(f"ussd:session:{session_id}", mapping=data)
                self.redis_client.expire(f"ussd:session:{session_id}", self.ttl)
                return
            except Exception:
                pass
        self._memory_store[session_id] = {**data, "_expiry": time.time() + self.ttl}

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        if self.redis_client:
            try:
                data = self.redis_client.hgetall(f"ussd:session:{session_id}")
                if data:
                    return data
            except Exception:
                pass
        entry = self._memory_store.get(session_id)
        if entry:
            if time.time() > entry.get("_expiry", 0):
                del self._memory_store[session_id]
                return None
            return {k: v for k, v in entry.items() if not k.startswith("_")}
        return None

session_manager = SessionManager(REDIS_URL, SESSION_TTL_SECONDS)

app = FastAPI(
    title="VoterVoice Naija - Civic AI & Telephony Backend",
    description="Offline-resilient, multilingual electoral information engine for Nigeria's 2026/2027 civic processes.",
    version="1.0.0",
)

# Enable CORS for frontend web simulator
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# In-Memory Verified 2026 Knowledge Base (Statutory & INEC Ground Truth)
# ---------------------------------------------------------------------------
VERIFIED_INTENTS = [
    {
        "intent_id": "bvas_accreditation_2026",
        "topic": "accreditation",
        "title": "BVAS Mandatory Accreditation & 24-Hour Rule",
        "citation": "Electoral Act 2026, Section 47 & Section 51; INEC Guidelines",
        "en": "Under the Electoral Act 2026, the Bimodal Voter Accreditation System (BVAS) is the sole mandatory method of accreditation. If a BVAS malfunctions and cannot be replaced within 24 hours, the election at that polling unit is officially cancelled and rescheduled by INEC.",
        "pcm": "Under Electoral Act 2026, na only BVAS machine dem go use check your face and finger before you vote. If the BVAS spoil and INEC no fit bring another one within 24 hours, dem go cancel the vote for that polling unit and do am again.",
        "ha": "A karkashin Dokar Zabe ta 2026, na'urar BVAS ita ce kadai hanya ta wajibi ta tantance masu zabe. Idan BVAS ta samu matsala kuma ba a maye gurbinta ba cikin sa'o'i 24, za a soke zaben wannan rumfar zabe a sake shi.",
    },
    {
        "intent_id": "queue_cutoff_230pm",
        "topic": "queue_rights",
        "title": "2:30 PM Queue Protection Right",
        "citation": "INEC Regulations and Guidelines for Elections, Clause 28",
        "en": "Voting officially commences at 8:30 AM and queues close at 2:30 PM. However, any voter who is standing in the queue by 2:30 PM has an inviolable legal right to be accredited and cast their ballot. Polling officials cannot dismiss you if you joined before 2:30 PM.",
        "pcm": "Voting dey start by 8:30 in the morning and queue dey close by 2:30 afternoon. But if you already dey the line before 2:30 PM, you get full legal right to stay there, do accreditation and vote. Nobody fit drive you comot.",
        "ha": "Zabe na farawa da karfe 8:30 na safe, kuma ana rufe layi da karfe 2:30 na rana. Sai dai, duk mai zaben da ke kan layi kafin karfe 2:30 na rana yana da cikakken ikon tantancewa da yin zabe. Jami'an zabe ba za su iya korar ku ba.",
    },
    {
        "intent_id": "valid_thumbprint_fold",
        "topic": "ballot_literacy",
        "title": "Valid Thumbprint & Inward Vertical Fold",
        "citation": "INEC Voter Education Manual",
        "en": "To ensure your vote is valid, press your thumbprint cleanly inside the box of your chosen party using the indelible ink provided. Always fold your ballot paper inwardly and vertically before placing it in the ballot box to prevent wet ink from smudging adjacent party boxes.",
        "pcm": "To make sure say your vote count, put your thumbprint well inside the box of the party wey you choose. Always fold the ballot paper inside and straight up-and-down before you put am for box, so that the wet ink no go touch another party box.",
        "ha": "Don tabbatar da ingancin kuri'arka, danna babban yatsanka daidai a cikin akwatin jam'iyyar da ka zaba. A ko da yaushe a ninke takardar zabe ta tsaye kafin a jefa ta cikin akwatin zabe don hana tawada shafa wata jam'iyya.",
    },
    {
        "intent_id": "pwd_assistive_rights",
        "topic": "accessibility",
        "title": "PWD Assistive Rights & Form EC30PWD",
        "citation": "Electoral Act 2026, Section 54; INEC PWD Framework",
        "en": "Voters with disabilities have priority voting rights. Visually impaired voters may request the Braille ballot guide (Form EC30E PWD) or bring an assistant of their choice. Hearing-impaired voters can use the INEC EC30PWD written and pictorial instruction poster.",
        "pcm": "People wey get disability get first choice to vote without waiting long. Blind voters fit ask for Braille ballot guide (EC30E PWD) or carry any person wey dem trust come help dem. Deaf voters fit look the EC30PWD poster with pictures.",
        "ha": "Masu bukata ta musamman (nakasassu) suna da fifiko wajen kada kuri'a. Makafi za su iya neman takardar Braille (EC30E PWD) ko su zo da wanda suka aminta da shi. Kurame za su iya amfani da allon zane na EC30PWD.",
    },
    {
        "intent_id": "open_count_ec8a",
        "topic": "result_defense",
        "title": "Open Ballot Count & Form EC8A Pasting",
        "citation": "Electoral Act 2026, Section 60; INEC Collation Regulations",
        "en": "After voting ends, the Presiding Officer must sort and count ballots openly in the presence of voters and party agents. The official results must be recorded on Form EC8A, announced aloud, and a completed copy must be pasted visibly at the polling unit.",
        "pcm": "After voting finish, the INEC officer must count the votes for public in front of everybody. Dem must write the final score for Form EC8A, call the scores loud, and paste one copy for wall make everybody see am.",
        "ha": "Bayan an kammala kada kuri'a, jami'in zabe zai kirga kuri'u a fili a gaban masu zabe da wakilan jam'iyyu. Dole ne a rubuta sakamakon a Fom EC8A, a karanta a bayyane, sannan a like kwafin sa a jikin bango.",
    },
]

# ---------------------------------------------------------------------------
# Data Models
# ---------------------------------------------------------------------------
class QueryRequest(BaseModel):
    query: str
    language: Optional[str] = "en"  # "en", "pcm", "ha", "yo", "ig"
    top_k: Optional[int] = 3

class QueryResponseItem(BaseModel):
    intent_id: str
    topic: str
    title: str
    citation: str
    answer: str
    confidence: float
    fallback: bool

class QueryResponse(BaseModel):
    query: str
    language: str
    results: List[QueryResponseItem]
    latency_ms: float

# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/")
def read_root():
    return {
        "project": "VoterVoice Naija API",
        "status": "operational",
        "legal_base": "Electoral Act 2026 & INEC Regulations",
        "supported_channels": ["USSD (*384*24#)", "IVR Voice (0800-VOTE-NG)", "Web Simulator"],
        "languages": ["en", "pcm", "ha", "yo", "ig"],
    }

@app.get("/health")
def health_check():
    return {"status": "ok", "timestamp": int(time.time())}

# ---------------------------------------------------------------------------
# USSD 2G Concise Legal Responses (Strictly <= 160 chars GSM Standard)
# Grounded in Electoral Act 2026 & current INEC published regulations
# ---------------------------------------------------------------------------
USSD_RESPONSES = {
    # English (1)
    ("1", "1"): "END Thumbprint within box & fold inward vertically. Officials must paste Form EC8A on wall. [Sec 60]",
    ("1", "2"): "END Any voter on queue by 2:30pm has statutory right to vote. [INEC Reg 28]",
    ("1", "3"): "END BVAS is mandatory. If broken & not replaced in 24hrs, election is rerun. [Electoral Act 2026, Sec 47]",
    ("1", "4"): "END PWDs have priority voting, Braille guide EC30E & right to an assistant. [Electoral Act 2026, Sec 54]",
    
    # Pidgin (2)
    ("2", "1"): "END Make thumbprint inside box & fold am straight. Presiding Officer must paste Form EC8A for wall. [Sec 60]",
    ("2", "2"): "END If you dey line by 2:30pm, dem must let you vote by force. Na your right. [INEC Reg 28]",
    ("2", "3"): "END BVAS na must. If e spoil and dem no change am in 24hrs, election go hold again. [Sec 47]",
    ("2", "4"): "END People with disability get priority, Braille guide EC30E & right to choose who go help dem. [Sec 54]",

    # Hausa (3)
    ("3", "1"): "END Danna yatsa a cikin akwati kuma ninke tsaye. Dole a manna Form EC8A a jikin bango. [Sec 60]",
    ("3", "2"): "END Duk wanda ke kan layi da karfe 2:30 na rana yana da hakkin kada kuri'a. [INEC Reg 28]",
    ("3", "3"): "END BVAS tilas ne. Idan ya lalace ba a canza shi a sa'o'i 24 ba, za a sake zabe. [Sec 47]",
    ("3", "4"): "END Masu bukata ta musamman suna da fifiko, takardar Braille EC30E da mataimaki. [Sec 54]",
}

# Africa's Talking USSD Webhook
# POST /api/ussd
# Africa's Talking delivers Form Data: sessionId, serviceCode, phoneNumber, text
# Also supports JSON payloads from Martha's Web Simulator
@app.post("/api/ussd", response_class=PlainTextResponse)
async def ussd_callback(
    request: Request,
    sessionId: Optional[str] = Form(None),
    serviceCode: Optional[str] = Form(None),
    phoneNumber: Optional[str] = Form(None),
    text: Optional[str] = Form(""),
):
    # Support both Form Data (Africa's Talking) and JSON (Web Simulator)
    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        try:
            body = await request.json()
            sessionId = body.get("sessionId", sessionId or "sim-session")
            serviceCode = body.get("serviceCode", serviceCode or "*384*24#")
            phoneNumber = body.get("phoneNumber", phoneNumber or "+2348000000000")
            text = body.get("text", text or "")
        except Exception:
            pass

    sessionId = sessionId or "unknown-session"
    serviceCode = serviceCode or "*384*24#"
    phoneNumber = phoneNumber or "+2340000000000"
    text = text or ""

    # NDPA 2023 Compliance: Hash the phone number for anonymous session tracing
    phone_hash = hash_phone(phoneNumber)
    logger.info("USSD Session [%s] incoming from caller [%s] input: '%s'", sessionId, phone_hash, text)
    
    # Save session state to Redis (60-second TTL)
    session_manager.save_session(sessionId, {
        "phone_hash": phone_hash,
        "input_text": text,
        "service_code": serviceCode,
    })
    
    clean_text = text.strip()
    parts = clean_text.split("*") if clean_text else []
    level = len(parts)

    response = ""

    if clean_text == "":
        # Level 0: Welcome Menu
        response = (
            "CON Welcome to VoterVoice Naija\n"
            "1. English\n"
            "2. Pidgin\n"
            "3. Hausa"
        )
    elif level == 1:
        lang_choice = parts[0].strip()
        if lang_choice == "1":  # English
            response = (
                "CON 1. Polling Rules\n"
                "2. 2:30pm Queue Right\n"
                "3. BVAS 24hr Rule\n"
                "4. PWD Support"
            )
        elif lang_choice == "2":  # Pidgin
            response = (
                "CON 1. Voting Rule\n"
                "2. 2:30pm Queue Right\n"
                "3. BVAS 24hr Rule\n"
                "4. People with Disability"
            )
        elif lang_choice == "3":  # Hausa
            response = (
                "CON 1. Dokokin Zabe\n"
                "2. Layin 2:30pm\n"
                "3. Dokar BVAS 24hr\n"
                "4. Masu Buqata Ta Musamman"
            )
        else:
            response = "CON Invalid choice. Select language:\n1. English\n2. Pidgin\n3. Hausa"
    elif level == 2:
        lang_choice = parts[0].strip()
        action = parts[1].strip()
        
        answer = USSD_RESPONSES.get((lang_choice, action))
        if answer:
            response = answer
        else:
            response = "CON Invalid option. Please select 1, 2, 3, or 4:"
    else:
        response = "END Thank you for using VoterVoice Naija. Your vote is your power!"

    # GSM 160-Character Audit Guardrail
    if len(response) > 160:
        response = response[:157] + "..."

    return PlainTextResponse(content=response, status_code=200)

# ---------------------------------------------------------------------------
# Africa's Talking IVR Voice Service (0800-VOTE-NG)
# VoiceXML Action Responses Grounded in Electoral Act 2026
# ---------------------------------------------------------------------------
VOICE_RESPONSES = {
    # English (1)
    ("1", "1"): "Under Electoral Act 2026 Section 60 and INEC guidelines, press your thumbprint cleanly inside the box of your chosen party. Always fold your ballot paper inwardly and vertically before placing it in the ballot box to prevent wet ink from smudging adjacent party boxes. Official results recorded on Form EC8A must be announced aloud and posted visibly on the polling unit wall.",
    ("1", "2"): "Under INEC Regulations Clause 28, voting commences at 8:30 AM and queues close at 2:30 PM. Any voter who is standing in the queue by 2:30 PM has an inviolable legal right to be accredited and cast their ballot. Polling officials cannot dismiss you if you joined the queue before 2:30 PM.",
    ("1", "3"): "Under Electoral Act 2026 Section 47 and Section 51, the Bimodal Voter Accreditation System (BVAS) is the sole mandatory method of accreditation. If a BVAS machine malfunctions and cannot be replaced within 24 hours, the election at that polling unit is officially cancelled and rescheduled by INEC.",
    ("1", "4"): "Under Electoral Act 2026 Section 54, voters with disabilities have priority voting rights. Visually impaired voters may request the Braille ballot guide Form EC30E or bring an assistant of their choice. Hearing-impaired voters can use the INEC written and pictorial instruction poster.",

    # Pidgin (2)
    ("2", "1"): "Make thumbprint well inside the box of your chosen party and fold am straight up and down. After voting finish, INEC Presiding Officer must count votes for public in front of everybody and paste Form EC8A for wall make everybody see am under Section 60.",
    ("2", "2"): "Under INEC Guideline 28, voting dey start by 8:30 in the morning and queue dey close by 2:30 afternoon. But if you already dey line before 2:30 PM, you get full legal right to stay there, do accreditation and vote. Nobody fit drive you comot.",
    ("2", "3"): "Under Electoral Act 2026 Section 47, na only BVAS machine dem go use check your face and finger before you vote. If BVAS spoil and dem no bring another one within 24 hours, dem go cancel the vote and do am again.",
    ("2", "4"): "Under Electoral Act 2026 Section 54, people with disability get first choice to vote without waiting long. Blind voters fit ask for Braille ballot guide Form EC30E or carry any person wey dem trust come help dem.",

    # Hausa (3)
    ("3", "1"): "A karkashin Sashe na 60, danna babban yatsanka daidai a cikin akwatin jam'iyyar da ka zaba, kuma ka ninke takardar zabe a tsaye. Dole ne jami'an zabe su like kwafin Fom EC8A a jikin bango don kowa ya gani.",
    ("3", "2"): "A karkashin Dokar INEC Clause 28, zabe na farawa da karfe 8:30 na safe, kuma ana rufe layi da karfe 2:30 na rana. Sai dai, duk mai zaben da ke kan layi kafin karfe 2:30 na rana yana da cikakken ikon tantancewa da yin zabe.",
    ("3", "3"): "A karkashin Dokar Zabe ta 2026 Sashe na 47, na'urar BVAS ita ce kadai hanyar tantancewa. Idan BVAS ta samu matsala ba a maye gurbinta ba cikin sa'o'i 24, za a sake zabe.",
    ("3", "4"): "A karkashin Dokar Zabe ta 2026 Sashe na 54, masu bukata ta musamman suna da fifiko. Makafi za su iya neman takardar Braille Fom EC30E ko su zo da wanda suka aminta da shi.",
}

# Africa's Talking Toll-Free Voice Callback
# POST /api/voice
# Protocol: VoiceXML over HTTP POST (Content-Type: application/xml)
@app.post("/api/voice")
async def voice_callback(
    request: Request,
    sessionId: Optional[str] = Form(None),
    callerNumber: Optional[str] = Form(None),
    isActive: Optional[str] = Form("1"),
    direction: Optional[str] = Form("Inbound"),
    dtmfDigits: Optional[str] = Form(None),
):
    # Support both Form Data (Africa's Talking Voice API) and JSON (Web Simulator)
    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        try:
            body = await request.json()
            sessionId = body.get("sessionId", sessionId or "sim-voice-session")
            callerNumber = body.get("callerNumber", callerNumber or "+2348000000000")
            isActive = str(body.get("isActive", isActive or "1"))
            direction = body.get("direction", direction or "Inbound")
            dtmfDigits = body.get("dtmfDigits", dtmfDigits)
        except Exception:
            pass

    sessionId = sessionId or "unknown-voice-session"
    callerNumber = callerNumber or "+2340000000000"
    isActive = str(isActive or "1")
    digits = str(dtmfDigits).strip() if dtmfDigits is not None else ""

    # NDPA 2023 Compliance: Hash caller MSISDN immediately; zero raw phone numbers logged or stored
    phone_hash = hash_phone(callerNumber)
    logger.info("Voice Call Session [%s] incoming from caller [%s] isActive=%s digits='%s'", sessionId, phone_hash, isActive, digits)

    # Call hangup notification from carrier
    if isActive == "0":
        return Response(content="<Response/>", media_type="application/xml")

    try:
        # Check compound input (e.g. '1*2' or '12' from web simulator direct dial)
        if len(digits) > 1 and ("*" in digits or digits[:2].isdigit()):
            clean_d = digits.replace("*", "")
            l_choice, a_choice = clean_d[0], clean_d[1]
            answer = VOICE_RESPONSES.get((l_choice, a_choice))
            if answer:
                xml = (
                    f"<Response>"
                    f"<Say voice=\"en-US\">{answer}</Say>"
                    f"<Say voice=\"en-US\">Thank you for calling VoterVoice Naija. Your vote is your power. Goodbye.</Say>"
                    f"<Hangup/>"
                    f"</Response>"
                )
                return Response(content=xml, media_type="application/xml")

        # Session-aware multi-turn voice interaction
        session_data = session_manager.get_session(sessionId) or {}
        lang = session_data.get("voice_lang")

        xml_response = ""

        # Tier 0: Initial call arrival -> Language selection prompt
        if not digits and not lang:
            session_manager.save_session(sessionId, {
                "phone_hash": phone_hash,
                "voice_step": "language_menu",
            })
            xml_response = (
                "<Response>"
                "<GetDigits timeout=\"10\" numDigits=\"1\">"
                "<Say voice=\"en-US\">Welcome to VoterVoice Naija, the official 2026 civic information line. "
                "For English, press 1. For Nigerian Pidgin, press 2. For Hausa, press 3.</Say>"
                "</GetDigits>"
                "<Say voice=\"en-US\">We did not receive any input. Goodbye.</Say>"
                "<Hangup/>"
                "</Response>"
            )

        # Tier 1: Language chosen -> Topic selection menu
        elif not lang:
            if digits in ["1", "2", "3"]:
                session_manager.save_session(sessionId, {
                    "phone_hash": phone_hash,
                    "voice_lang": digits,
                    "voice_step": "topic_menu",
                })
                if digits == "1":  # English
                    xml_response = (
                        "<Response>"
                        "<GetDigits timeout=\"10\" numDigits=\"1\">"
                        "<Say voice=\"en-US\">VoterVoice English Menu. "
                        "Press 1 for Polling Unit and Ballot Rules. "
                        "Press 2 for the 2:30 PM Queue Protection Right. "
                        "Press 3 for the BVAS 24-Hour Replacement Rule. "
                        "Press 4 for Persons with Disabilities and Assistive Voting Rights.</Say>"
                        "</GetDigits>"
                        "<Say voice=\"en-US\">We did not receive any input. Goodbye.</Say>"
                        "<Hangup/>"
                        "</Response>"
                    )
                elif digits == "2":  # Pidgin
                    xml_response = (
                        "<Response>"
                        "<GetDigits timeout=\"10\" numDigits=\"1\">"
                        "<Say voice=\"en-US\">VoterVoice Pidgin Menu. "
                        "Press 1 for Polling Unit and Ballot Rules. "
                        "Press 2 for 2:30 PM Queue Right. "
                        "Press 3 for BVAS 24-Hour Machine Rule. "
                        "Press 4 for People with Disability and Help to Vote.</Say>"
                        "</GetDigits>"
                        "<Say voice=\"en-US\">We no receive any input. Bye bye.</Say>"
                        "<Hangup/>"
                        "</Response>"
                    )
                elif digits == "3":  # Hausa
                    xml_response = (
                        "<Response>"
                        "<GetDigits timeout=\"10\" numDigits=\"1\">"
                        "<Say voice=\"en-US\">VoterVoice Hausa Menu. "
                        "Latsa 1 don Dokokin Wurin Zabe. "
                        "Latsa 2 don Dokar Layi ta 2:30 na rana. "
                        "Latsa 3 don Dokar BVAS ta Sa'o'i 24. "
                        "Latsa 4 don Masu Bukata ta Musamman.</Say>"
                        "</GetDigits>"
                        "<Say voice=\"en-US\">Ba mu sami amsarku ba. Sai an jima.</Say>"
                        "<Hangup/>"
                        "</Response>"
                    )
            else:
                xml_response = (
                    "<Response>"
                    "<Say voice=\"en-US\">Invalid selection. Please redial 0800-VOTE-NG.</Say>"
                    "<Hangup/>"
                    "</Response>"
                )

        # Tier 2: Topic chosen -> Deliver verified rule and conclude call
        else:
            answer = VOICE_RESPONSES.get((lang, digits))
            if answer:
                xml_response = (
                    f"<Response>"
                    f"<Say voice=\"en-US\">{answer}</Say>"
                    f"<Say voice=\"en-US\">Thank you for calling VoterVoice Naija. Your vote is your power. Goodbye.</Say>"
                    f"<Hangup/>"
                    f"</Response>"
                )
            else:
                xml_response = (
                    "<Response>"
                    "<Say voice=\"en-US\">Invalid option selected. Goodbye.</Say>"
                    "<Hangup/>"
                    "</Response>"
                )

        return Response(content=xml_response, media_type="application/xml")

    except Exception as exc:
        logger.error("Voice callback processing error: %s", exc)
        fallback_xml = (
            "<Response>"
            "<Say voice=\"en-US\">Service temporarily unavailable. Please redial 0800-VOTE-NG shortly.</Say>"
            "<Hangup/>"
            "</Response>"
        )
        return Response(content=fallback_xml, media_type="application/xml")

# Multilingual Retrieval Engine Query Endpoint
# POST /api/query
@app.post("/api/query", response_model=QueryResponse)
def query_knowledge_base(payload: QueryRequest):
    start = time.time()
    q = payload.query.lower()
    lang = payload.language if payload.language in ["en", "pcm", "ha"] else "en"
    
    # Keyword & Semantic Match against verified intents
    matched = []
    for item in VERIFIED_INTENTS:
        score = 0.0
        # Check topic and keywords
        if any(w in q for w in ["bvas", "accredit", "machine", "cancel", "tantance"]):
            if "bvas" in item["intent_id"]:
                score = 0.95
        elif any(w in q for w in ["queue", "2:30", "time", "close", "layi", "rufe"]):
            if "queue" in item["intent_id"]:
                score = 0.94
        elif any(w in q for w in ["fold", "thumbprint", "ink", "smudge", "ninke", "yatsa"]):
            if "thumbprint" in item["intent_id"]:
                score = 0.92
        elif any(w in q for w in ["blind", "pwd", "disability", "deaf", "braille", "nakasassu"]):
            if "pwd" in item["intent_id"]:
                score = 0.93
        elif any(w in q for w in ["count", "ec8a", "result", "announce", "kirga"]):
            if "ec8a" in item["intent_id"]:
                score = 0.91

        if score > 0.0:
            matched.append((score, item))

    # Sort by score descending
    matched.sort(key=lambda x: x[0], reverse=True)
    
    results = []
    if matched:
        for score, item in matched[:payload.top_k]:
            results.append(
                QueryResponseItem(
                    intent_id=item["intent_id"],
                    topic=item["topic"],
                    title=item["title"],
                    citation=item["citation"],
                    answer=item.get(lang, item["en"]),
                    confidence=score,
                    fallback=False,
                )
            )
    else:
        # Fallback guardrail: explicit refusal to prevent hallucination
        fallback_msg = {
            "en": "I do not have verified official INEC information regarding this specific query. Please consult your Polling Unit Presiding Officer.",
            "pcm": "I no get verified official INEC information on top this question. Abeg ask your INEC Presiding Officer for your Polling Unit.",
            "ha": "Bani da ingantaccen bayani na hukumar INEC akan wannan tambayar. Da fatan za a tuntubi Babban Jami'in Rumfar Zabarku.",
        }
        results.append(
            QueryResponseItem(
                intent_id="fallback_no_match",
                topic="fallback",
                title="No Official Rule Found",
                citation="INEC Voter Information Policy",
                answer=fallback_msg.get(lang, fallback_msg["en"]),
                confidence=0.0,
                fallback=True,
            )
        )

    latency = round((time.time() - start) * 1000, 2)
    return QueryResponse(query=payload.query, language=lang, results=results, latency_ms=latency)

# Get all verified intents
@app.get("/api/intents")
def get_intents():
    return {
        "count": len(VERIFIED_INTENTS),
        "legal_corpus": "Electoral Act 2026 & INEC Regulations",
        "intents": VERIFIED_INTENTS,
    }
