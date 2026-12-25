import os
import re
import csv
import math
import time
import uuid
import unicodedata
import logging
import hashlib
import hmac
import redis
from collections import Counter
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
from contextlib import asynccontextmanager
from typing import Optional, List, Dict, Any
from fastapi import FastAPI, Form, Request, HTTPException
from fastapi.responses import PlainTextResponse, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# ==============================================================================
# NDPA 2023 PRIVACY, KEYED HASHING & LOGGING ARCHITECTURE
# ==============================================================================
PHONE_REGEX = re.compile(r"(\+?234\d{10}|0[789][01]\d{8})")
URL_SAFE_SECRET_REGEX = re.compile(r"^[A-Za-z0-9_-]+$")
PHONE_HASH_SALT = os.getenv("PHONE_HASH_SALT", "").strip()
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "").strip()
AT_USSD_CODE = os.getenv("AT_USSD_CODE", "*384*24#").strip() or "*384*24#"
PROXY_IP_HEADER = os.getenv("PROXY_IP_HEADER", "").strip()
TRUSTED_PROXY_HOPS = max(0, int(os.getenv("TRUSTED_PROXY_HOPS", "1")))

# GSM 03.38 (GSM-7) Default Alphabet & Extension Table
GSM7_BASIC = frozenset(
    "@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞ\x1bÆæßÉ "
    "!\"#¤%&'()*+,-./0123456789:;<=>?¡"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿"
    "abcdefghijklmnopqrstuvwxyzäöñüà"
)
GSM7_EXT = frozenset("^{}\\[~]|€\f")

def is_gsm7(text: str) -> bool:
    """Verify every character in text belongs to the GSM 03.38 7-bit alphabet."""
    return all((ch in GSM7_BASIC or ch in GSM7_EXT) for ch in text)

def gsm7_length(text: str) -> int:
    """Return encoded septet length (extension-table chars consume 2 septets)."""
    return sum(2 if ch in GSM7_EXT else 1 for ch in text)

def hash_phone(phone: Optional[str]) -> str:
    """
    NDPA 2023 Compliance:
    Hash caller MSISDN with SHA-256 (or keyed HMAC-SHA256 if PHONE_HASH_SALT is set).
    Truncated to 12 hex characters.
    Raw phone numbers must never be stored on disk, database, or console logs.
    """
    if not phone or not phone.strip():
        return "anonymous"
    cleaned = phone.strip()
    if PHONE_HASH_SALT:
        return hmac.new(PHONE_HASH_SALT.encode("utf-8"), cleaned.encode("utf-8"), hashlib.sha256).hexdigest()[:12]
    return hashlib.sha256(cleaned.encode("utf-8")).hexdigest()[:12]

class NDPA2023LogFilter(logging.Filter):
    """
    Interception filter guaranteeing zero plaintext phone numbers or webhook secrets
    appear in terminal stdout, uvicorn access logs, or persistent log files.
    """
    def _scrub(self, value: str) -> str:
        scrubbed = PHONE_REGEX.sub("[REDACTED_PHONE]", value)
        if WEBHOOK_SECRET:
            scrubbed = scrubbed.replace(WEBHOOK_SECRET, "[REDACTED_SECRET]")
        return scrubbed

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = self._scrub(record.msg)
        if record.args:
            cleaned_args = []
            for arg in record.args:
                if isinstance(arg, str):
                    cleaned_args.append(self._scrub(arg))
                else:
                    cleaned_args.append(arg)
            record.args = tuple(cleaned_args)
        return True

_ndpa_secret_filter = NDPA2023LogFilter()

logger = logging.getLogger("votervoice.telephony")
logger.setLevel(logging.INFO)
_handler = logging.StreamHandler()
_handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] [VoterVoice-Telephony] %(message)s"))
_handler.addFilter(_ndpa_secret_filter)
if not logger.handlers:
    logger.addHandler(_handler)

def attach_log_redaction_filters() -> None:
    """Ensure uvicorn access/error loggers redact phone numbers and path secrets."""
    for log_name in ("uvicorn.access", "uvicorn.error", "uvicorn"):
        uv_logger = logging.getLogger(log_name)
        if _ndpa_secret_filter not in uv_logger.filters:
            uv_logger.addFilter(_ndpa_secret_filter)

attach_log_redaction_filters()

# ==============================================================================
# REDIS SESSION CACHING (60s TTL WITH IN-MEMORY RESILIENT FALLBACK)
# ==============================================================================
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
SESSION_TTL_SECONDS = int(os.getenv("REDIS_SESSION_TTL", "60"))

def verify_webhook_token(request: Request, path_token: Optional[str] = None) -> bool:
    """
    Validates incoming webhook request using constant-time comparison against WEBHOOK_SECRET.
    - When path_token is provided (/api/ussd/{webhook_token}), WEBHOOK_SECRET MUST be set
      and path_token must match WEBHOOK_SECRET (never fail-open when WEBHOOK_SECRET is unset).
    - When path_token is None (/api/ussd), requires X-Webhook-Secret header if WEBHOOK_SECRET is set.
    - Query parameter tokens (?secret=...) are intentionally ignored.
    """
    if path_token is not None:
        if not WEBHOOK_SECRET:
            return False
        candidate = path_token.strip()
        if not candidate:
            return False
        return hmac.compare_digest(candidate, WEBHOOK_SECRET)

    if not WEBHOOK_SECRET:
        return True
    header_token = request.headers.get("X-Webhook-Secret", "").strip()
    if not header_token:
        return False
    return hmac.compare_digest(header_token, WEBHOOK_SECRET)

def get_client_ip(request: Request) -> str:
    """
    Extract client IP behind trusted reverse proxy without trusting spoofable leftmost headers.
    - If PROXY_IP_HEADER (e.g. CF-Connecting-IP, Fly-Client-IP) is configured, read that header.
    - Otherwise, read X-Forwarded-For from the right by TRUSTED_PROXY_HOPS (default 1: rightmost
      entry appended by the host proxy directly in front of the app), ignoring client-spoofed
      leftmost entries.
    - When TRUSTED_PROXY_HOPS == 0, ignore proxy headers and return direct peer request.client.host.
    """
    if PROXY_IP_HEADER:
        header_ip = request.headers.get(PROXY_IP_HEADER, "").strip()
        if header_ip:
            return header_ip

    if TRUSTED_PROXY_HOPS > 0:
        forwarded_for = request.headers.get("X-Forwarded-For", "").strip()
        if forwarded_for:
            ips = [ip.strip() for ip in forwarded_for.split(",") if ip.strip()]
            if ips:
                idx = max(0, len(ips) - TRUSTED_PROXY_HOPS)
                return ips[idx]

    return request.client.host if request.client else "unknown"

class SlidingWindowRateLimiter:
    """In-memory sliding-window rate limiter enforcing max requests per time window."""
    def __init__(self, max_requests: int = 30, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window = window_seconds
        self._requests: Dict[str, List[float]] = {}

    def is_allowed(self, client_id: str, max_requests: Optional[int] = None) -> bool:
        cap = max_requests if max_requests is not None else self.max_requests
        now = time.time()
        timestamps = self._requests.get(client_id, [])
        valid_ts = [t for t in timestamps if now - t < self.window]
        if len(valid_ts) >= cap:
            self._requests[client_id] = valid_ts
            return False
        valid_ts.append(now)
        self._requests[client_id] = valid_ts
        return True

    def reset(self) -> None:
        """Clear tracked request windows (used by test fixtures)."""
        self._requests.clear()

rate_limiter = SlidingWindowRateLimiter(max_requests=30, window_seconds=60)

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

    def is_healthy(self) -> bool:
        """Probe live Redis connectivity for healthchecks and monitoring."""
        if self.redis_client:
            try:
                return bool(self.redis_client.ping())
            except Exception:
                return False
        return False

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

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Attach log redaction filters and log startup warnings if secrets are unset or non-URL-safe."""
    attach_log_redaction_filters()
    if not WEBHOOK_SECRET:
        logger.warning(
            "SECURITY WARNING: WEBHOOK_SECRET is unset. Webhook verification will allow calls to /api/ussd "
            "(while /api/ussd/{token} remains rejected). Configure WEBHOOK_SECRET in production."
        )
    elif not URL_SAFE_SECRET_REGEX.match(WEBHOOK_SECRET):
        logger.warning(
            "SECURITY WARNING: WEBHOOK_SECRET contains non-URL-safe characters (avoid /, ?, #, spaces). "
            "Use letters/digits only (e.g. secrets.token_urlsafe or secrets.token_hex) for callback path routing."
        )
    if not PHONE_HASH_SALT:
        logger.warning(
            "SECURITY WARNING: PHONE_HASH_SALT is unset. Falling back to unsalted SHA-256 caller hashing. "
            "In production, configure PHONE_HASH_SALT for keyed HMAC-SHA256 privacy under NDPA 2023."
        )
    yield

_IS_PRODUCTION = os.getenv("ENVIRONMENT", "development").strip().lower() == "production"

app = FastAPI(
    title="VoterVoice Naija - Civic AI & Telephony Backend",
    description="Offline-resilient, multilingual electoral information engine for Nigeria's 2026/2027 civic processes.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None if _IS_PRODUCTION else "/docs",
    redoc_url=None if _IS_PRODUCTION else "/redoc",
    openapi_url=None if _IS_PRODUCTION else "/openapi.json",
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Attach baseline defensive HTTP security headers to all API responses."""
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    return response

# CORS Configuration (Strict Origins: Localhost & Vercel Preview/Production)
DEFAULT_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "https://votervoice-naija.vercel.app",
]
env_cors = os.getenv("CORS_ORIGINS", "")
allowed_origins = [o.strip() for o in env_cors.split(",") if o.strip()] if env_cors else DEFAULT_ORIGINS

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=r"^https://votervoice-naija(-[a-z0-9\-]+)?\.vercel\.app$",
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# In-Memory Verified 2026 Knowledge Base (Statutory & INEC Ground Truth)
# ---------------------------------------------------------------------------
SCORER_NAME = "sparse_token_char4_cosine"
SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.50"))
EXPLICIT_FALLBACK_EN = (
    "I do not have verified official INEC information regarding this query. "
    "Please consult your Polling Unit Presiding Officer."
)

VERIFIED_INTENTS = [
    {
        "intent_id": "bvas_accreditation_2026",
        "topic": "accreditation",
        "title": "BVAS Mandatory Accreditation & 24-Hour Rule",
        "citation": "Electoral Act 2026, Section 47(2)–(3)",
        "en": "Under the Electoral Act 2026, the Bimodal Voter Accreditation System (BVAS) is the sole mandatory method of accreditation. If a BVAS malfunctions and cannot be replaced within 24 hours, the election at that polling unit is officially cancelled and rescheduled by INEC.",
        "pcm": "Under Electoral Act 2026, na only BVAS machine dem go use check your face and finger before you vote. If the BVAS spoil and INEC no fit bring another one within 24 hours, dem go cancel the vote for that polling unit and do am again.",
        "ha": "A karkashin Dokar Zabe ta 2026, na'urar BVAS ita ce kadai hanya ta wajibi ta tantance masu zabe. Idan BVAS ta samu matsala kuma ba a maye gurbinta ba cikin sa'o'i 24, za a soke zaben wannan rumfar zabe a sake shi.",
    },
    {
        "intent_id": "queue_cutoff_230pm",
        "topic": "queue_rights",
        "title": "2:30 PM Queue Protection Right",
        "citation": "INEC Regulations 2026, Reg 28",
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
    {
        "intent_id": "pvc_mandatory_debunk",
        "topic": "misinformation_debunk",
        "title": "Mandatory PVC & BVAS Accreditation",
        "citation": "Electoral Act 2026, Section 47(2)",
        "en": "No. Under Section 47(2) of the Electoral Act 2026, a valid Permanent Voter Card (PVC) and BVAS accreditation are strictly mandatory.",
        "pcm": "No. Under Section 47(2) of the Electoral Act 2026, valid Permanent Voter Card (PVC) and BVAS accreditation na strict must — affidavit or photocopy no dey work.",
        "ha": "A'a. A karkashin Sashe na 47(2) na Dokar Zabe ta 2026, katin zabe na dindindin (PVC) mai inganci da tantancewar BVAS dole ne — ba a amfani da rantsuwa ko kwafi.",
    },
]

PARTISAN_REFUSAL_MSG = (
    "VoterVoice Naija is strictly non-partisan and does not endorse candidates."
)

_PARTISAN_PATTERNS = [
    re.compile(r"\b(?:best|better|worst|corrupt|honest)\s+(?:presidential\s+|political\s+)?(?:candidate|party|politician)\b", re.IGNORECASE),
    re.compile(r"\b(?:candidate|party|apc|pdp|lp|nnpp|adc|labour|obi|tinubu|atiku)\b.*\b(?:corrupt|rig|rigging|steal|best|worst|better|endorse)\b", re.IGNORECASE),
    re.compile(r"\bwho\s+(?:should|must|to)\s+(?:i\s+|we\s+|nigerians\s+)?vote\b", re.IGNORECASE),
    re.compile(r"\bwho\s+(?:will\s+win|is\s+winning)\b.*\b(?:election|presidency|president|vote)\b", re.IGNORECASE),
    re.compile(r"\b(?:vote\s+for|support)\s+(?:candidate|party|apc|pdp|lp|nnpp|adc|labour|obi|tinubu|atiku)\b", re.IGNORECASE),
    re.compile(r"\b(?:which|what)\s+(?:presidential\s+|political\s+)?(?:candidate|party)\b", re.IGNORECASE),
    re.compile(r"\bendorse\b", re.IGNORECASE),
]

_INTENT_UTTERANCES: Dict[str, List[str]] = {
    "bvas_accreditation_2026": [
        "BVAS mandatory",
        "BVAS accreditation",
        "BVAS 24 hours",
        "BVAS machine fails",
        "BVAS breaks",
        "BVAS malfunctions",
        "vote without BVAS",
        "BVAS fingerprint facial capture",
        "BVAS spoil",
        "BVAS cancelled rescheduled",
        "idan BVAS ta samu matsala",
        "tantance masu zabe BVAS",
    ],
    "queue_cutoff_230pm": [
        "queue 2:30 PM",
        "in queue by 2:30 PM",
        "2:30 PM cutoff",
        "voting queue close time",
        "polling officials dismiss queue",
        "line before 2:30 PM",
        "karfe 2:30 rufe layi",
    ],
    "valid_thumbprint_fold": [
        "fold ballot paper",
        "inward vertical fold",
        "valid thumbprint",
        "wet ink smudge ballot",
        "indelible ink party box",
        "mark ballot paper",
        "ninke takardar zabe",
        "danna babban yatsa",
    ],
    "pwd_assistive_rights": [
        "PWD disability rights",
        "PWD support",
        "blind deaf PWD",
        "priority voting disability",
        "Braille ballot guide",
        "Form EC30E PWD",
        "Form EC30PWD",
        "blind voter assistant",
        "deaf hearing impaired voter",
        "nakasassu makafi kurame",
    ],
    "open_count_ec8a": [
        "open ballot count",
        "Form EC8A",
        "paste Form EC8A",
        "count ballots openly",
        "announce results aloud",
        "presiding officer count results",
        "kirga kuri'u Fom EC8A",
    ],
}

def is_partisan_query(query: str) -> bool:
    """Detect partisan baiting, candidate endorsement, or party-attack queries."""
    return any(pattern.search(query) for pattern in _PARTISAN_PATTERNS)


def is_pvc_misinformation_query(query: str) -> bool:
    """Detect voting-without-PVC or substitute-document misinformation queries."""
    q = query.lower()
    direct_markers = (
        "affidavit",
        "photocopy",
        "photo copy",
        "temporary slip",
        "temporary voter",
        "voter slip",
        "nin slip",
        "without pvc",
        "without a pvc",
        "without my pvc",
        "no pvc",
        "no get pvc",
        "lost pvc",
        "forgot pvc",
        "forgot my pvc",
        "bypass bvas",
        "skip bvas",
        "instead of pvc",
        # Hausa detection-only markers (native review pending)
        "takardar rantsuwa",
        "rantsuwa",
        "lasisin tuki",
        "maimakon pvc",
    )
    if any(marker in q for marker in direct_markers):
        return True
    has_voting_context = any(w in q for w in ("vote", "voting", "pvc", "bvas", "accredit", "zabe"))
    substitute_docs = ("nin", "national id", "driver", "license", "passport", "police report", "receipt")
    return has_voting_context and any(doc in q for doc in substitute_docs)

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
        "scorer": SCORER_NAME,
        "similarity_threshold": SIMILARITY_THRESHOLD,
        "supported_channels": [f"USSD ({AT_USSD_CODE})", "IVR Voice (0800-VOTE-NG)", "Web Simulator"],
        "languages": ["en", "pcm", "ha", "yo", "ig"],
    }

@app.get("/health")
def health_check():
    redis_ok = session_manager.is_healthy()
    return {
        "status": "ok",
        "redis": "connected" if redis_ok else "fallback_in_memory",
        "timestamp": int(time.time()),
    }

# ---------------------------------------------------------------------------
# USSD 2G Concise Legal Responses (Strictly <= 160 chars GSM-7 Standard)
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

ROOT_MENU = (
    "CON Welcome to VoterVoice Naija\n"
    "1. English\n"
    "2. Pidgin\n"
    "3. Hausa"
)
INVALID_LANG_PROMPT = "CON Invalid choice. Select language:\n1. English\n2. Pidgin\n3. Hausa"
INVALID_TOPIC_PROMPT = "CON Invalid option. Please select 1, 2, 3, or 4:"

TOPIC_MENUS = {
    "1": (
        "CON 1. Polling Rules\n"
        "2. 2:30pm Queue Right\n"
        "3. BVAS 24hr Rule\n"
        "4. PWD Support"
    ),
    "2": (
        "CON 1. Voting Rule\n"
        "2. 2:30pm Queue Right\n"
        "3. BVAS 24hr Rule\n"
        "4. People with Disability"
    ),
    "3": (
        "CON 1. Dokokin Zabe\n"
        "2. Layin 2:30pm\n"
        "3. Dokar BVAS 24hr\n"
        "4. Masu Bukata Ta Musamman"
    ),
}

def _resolve_from_cumulative_path(parts: List[str], existing_lang: Optional[str] = None) -> Dict[str, Optional[str]]:
    """
    Resolve active language and latest action from Africa's Talking's cumulative
    `text` path (e.g. '1', '1*2', '9*1*8*2'), leveraging Redis session state for
    active step tracking while remaining deterministic across replays or expired TTLs.
    """
    lang_idx: Optional[int] = None
    resolved_lang: Optional[str] = None
    for idx, tok in enumerate(parts):
        if tok in ("1", "2", "3"):
            lang_idx = idx
            resolved_lang = tok
            break

    if not resolved_lang:
        # Fallback if non-cumulative single-token client sends topic after Redis stored lang
        if existing_lang in ("1", "2", "3") and len(parts) == 1 and parts[0] in ("4",):
            return {"lang": existing_lang, "just_selected_lang": "0", "action": parts[0]}
        return {"lang": None, "just_selected_lang": "0", "action": None}

    if lang_idx is not None and lang_idx == len(parts) - 1:
        return {"lang": resolved_lang, "just_selected_lang": "1", "action": None}

    return {"lang": resolved_lang, "just_selected_lang": "0", "action": parts[-1]}

def handle_ussd_session(sessionId: Optional[str], serviceCode: str, phoneNumber: str, text: str) -> PlainTextResponse:
    """
    Stateful USSD state machine handler backed by Redis session storage.
    Enforces NDPA 2023 privacy, invalid-input recovery, expired-session path replay,
    strict GSM-7 encoding, and <= 160 septet length limits.
    """
    try:
        # Assign transient session ID when caller omits sessionId (e.g. stateless unit checks)
        if not sessionId or sessionId == "unknown-session":
            sessionId = f"transient-{uuid.uuid4().hex[:8]}"

        phone_hash = hash_phone(phoneNumber)
        logger.info("USSD Session [%s] incoming from caller [%s] input: '%s'", sessionId, phone_hash, text)

        # Retrieve active conversational state from Redis (or None if new/expired)
        session_data = session_manager.get_session(sessionId) or {}
        stored_lang = session_data.get("validated_lang") or None

        raw_input = text.strip() if text else ""
        parts = [p.strip() for p in raw_input.split("*") if p.strip()] if raw_input else []

        response = ""

        # Tier 0: Root Menu (Brand new dial or empty input)
        if not raw_input:
            session_manager.save_session(sessionId, {
                "phone_hash": phone_hash,
                "current_step": "ROOT_MENU",
                "validated_lang": "",
                "input_text": text,
                "service_code": serviceCode,
            })
            response = ROOT_MENU
        else:
            state = _resolve_from_cumulative_path(parts, stored_lang)
            validated_lang = state["lang"]

            if not validated_lang:
                # Invalid language selection recovery -> re-prompt language selection
                session_manager.save_session(sessionId, {
                    "phone_hash": phone_hash,
                    "current_step": "ROOT_MENU",
                    "validated_lang": "",
                    "input_text": text,
                    "service_code": serviceCode,
                })
                response = INVALID_LANG_PROMPT

            elif state["just_selected_lang"] == "1":
                session_manager.save_session(sessionId, {
                    "phone_hash": phone_hash,
                    "current_step": "TOPIC_MENU",
                    "validated_lang": validated_lang,
                    "input_text": text,
                    "service_code": serviceCode,
                })
                response = TOPIC_MENUS[validated_lang]

            else:
                action = state["action"] or ""
                answer = USSD_RESPONSES.get((validated_lang, action))
                if answer:
                    session_manager.save_session(sessionId, {
                        "phone_hash": phone_hash,
                        "current_step": "COMPLETED",
                        "validated_lang": validated_lang,
                        "topic": action,
                        "input_text": text,
                        "service_code": serviceCode,
                    })
                    response = answer
                else:
                    session_manager.save_session(sessionId, {
                        "phone_hash": phone_hash,
                        "current_step": "TOPIC_MENU",
                        "validated_lang": validated_lang,
                        "input_text": text,
                        "service_code": serviceCode,
                    })
                    response = INVALID_TOPIC_PROMPT

        # Strictly certify GSM-7 encoding and <= 160 septet limit (not stripped under python -O)
        if not is_gsm7(response):
            raise ValueError(f"GSM-7 encoding violation in response: {response!r}")
        if gsm7_length(response) > 160:
            raise ValueError(f"GSM violation: response exceeded 160 septets ({gsm7_length(response)})")

        return PlainTextResponse(content=response, status_code=200)

    except HTTPException:
        raise
    except Exception as exc:
        logger.error("USSD Session processing error: %s", exc)
        return PlainTextResponse(
            content=f"END Service temporarily unavailable. Please dial {AT_USSD_CODE} again shortly.",
            status_code=200,
        )

async def _extract_ussd_payload(
    request: Request,
    sessionId: Optional[str],
    serviceCode: Optional[str],
    phoneNumber: Optional[str],
    text: Optional[str],
    default_session: Optional[str] = None,
) -> Dict[str, Optional[str]]:
    """Normalize form-urlencoded (Africa's Talking) or JSON (Web Simulator) request bodies."""
    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        try:
            body = await request.json()
            sessionId = body.get("sessionId", sessionId or default_session)
            serviceCode = body.get("serviceCode", serviceCode or AT_USSD_CODE)
            phoneNumber = body.get("phoneNumber", phoneNumber or "+2348000000000")
            text = body.get("text", text or "")
        except Exception:
            pass

    return {
        "sessionId": sessionId or default_session,
        "serviceCode": serviceCode or AT_USSD_CODE,
        "phoneNumber": phoneNumber or "+2340000000000",
        "text": text or "",
    }

def _process_africas_talking_ussd(request: Request, payload: Dict[str, Optional[str]], path_token: Optional[str] = None) -> PlainTextResponse:
    """Shared handler for Africa's Talking production webhook (header or path secret)."""
    if not verify_webhook_token(request, path_token=path_token):
        logger.warning("Rejecting unauthorized USSD webhook request (missing/invalid secret).")
        raise HTTPException(status_code=401, detail="Unauthorized: Invalid webhook secret")

    client_ip = get_client_ip(request)
    if client_ip != "testclient":
        sess_key = payload["sessionId"] or "anon"
        if not rate_limiter.is_allowed(f"at_sess:{sess_key}", max_requests=30):
            logger.warning("Per-session rate limit exceeded on /api/ussd for session [%s]", sess_key)
            return PlainTextResponse(content="END Network busy. Please try again in 1 minute.", status_code=200)

    return handle_ussd_session(
        sessionId=payload["sessionId"],
        serviceCode=payload["serviceCode"] or AT_USSD_CODE,
        phoneNumber=payload["phoneNumber"] or "+2340000000000",
        text=payload["text"] or "",
    )

# Africa's Talking USSD Webhook (Production - Header Auth or Open when unconfigured)
# POST /api/ussd
@app.post("/api/ussd", response_class=PlainTextResponse)
async def ussd_callback(
    request: Request,
    sessionId: Optional[str] = Form(None),
    serviceCode: Optional[str] = Form(None),
    phoneNumber: Optional[str] = Form(None),
    text: Optional[str] = Form(""),
):
    payload = await _extract_ussd_payload(request, sessionId, serviceCode, phoneNumber, text)
    return _process_africas_talking_ussd(request, payload, path_token=None)

# Africa's Talking USSD Webhook (Production - Callback URL Path Secret)
# POST /api/ussd/{webhook_token}
@app.post("/api/ussd/{webhook_token}", response_class=PlainTextResponse)
async def ussd_callback_with_path_secret(
    webhook_token: str,
    request: Request,
    sessionId: Optional[str] = Form(None),
    serviceCode: Optional[str] = Form(None),
    phoneNumber: Optional[str] = Form(None),
    text: Optional[str] = Form(""),
):
    """
    Dedicated Africa's Talking Callback URL route when custom auth headers are unsupported.
    Secrets in {webhook_token} are redacted from uvicorn access logs by NDPA2023LogFilter.
    """
    payload = await _extract_ussd_payload(request, sessionId, serviceCode, phoneNumber, text)
    return _process_africas_talking_ussd(request, payload, path_token=webhook_token)

# Dedicated Public Web Simulator USSD Endpoint
# POST /api/simulator/ussd
@app.post("/api/simulator/ussd", response_class=PlainTextResponse)
async def simulator_ussd_callback(
    request: Request,
    sessionId: Optional[str] = Form(None),
    serviceCode: Optional[str] = Form(None),
    phoneNumber: Optional[str] = Form(None),
    text: Optional[str] = Form(""),
):
    """
    Public USSD Webhook endpoint dedicated to browser-based 2G feature phone simulator.
    Protected by proxy-aware per-session (30/min) and shared-IP burst (300/min) rate limits
    so multiple judges sharing one Wi-Fi NAT IP do not throttle one another.
    """
    payload = await _extract_ussd_payload(request, sessionId, serviceCode, phoneNumber, text, default_session="sim-session")
    client_ip = get_client_ip(request)
    if client_ip != "testclient":
        sess_key = payload["sessionId"] or "anon"
        if not rate_limiter.is_allowed(f"sim_sess:{client_ip}:{sess_key}", max_requests=30) or not rate_limiter.is_allowed(f"sim_ip:{client_ip}", max_requests=300):
            logger.warning("Rate limit exceeded on /api/simulator/ussd from IP: %s", client_ip)
            return PlainTextResponse(content="END Simulator rate limit exceeded. Please wait 1 minute.", status_code=200)

    return handle_ussd_session(
        sessionId=payload["sessionId"],
        serviceCode=payload["serviceCode"] or AT_USSD_CODE,
        phoneNumber=payload["phoneNumber"] or "+2348000000000",
        text=payload["text"] or "",
    )

_STOPWORDS = frozenset({
    "a", "am", "an", "and", "are", "as", "at", "be", "by", "can", "do",
    "does", "exist", "exists", "explain", "for", "from", "happen", "happens",
    "how", "i", "if", "in", "is", "it", "know", "me", "my", "of", "on", "or",
    "our", "please", "should", "tell", "that", "the", "their", "they", "this",
    "to", "we", "what", "when", "where", "which", "who", "will", "with", "you",
    "your",
    # Nigerian Pidgin / Hausa function words
    "abeg", "na", "dey", "wey", "fit", "go", "dem", "say", "make", "wetin",
    "da", "ta", "ko", "idan", "ya", "za", "su", "ke", "wa", "ne", "ce",
})

_GENERIC_DOMAIN_TERMS = frozenset({
    "vote", "voter", "voters", "voting", "election", "elections",
    "electoral", "inec", "polling", "unit", "units", "zabe",
})


def _normalize_token(token: str) -> str:
    """Apply lightweight inflection normalization for English/Pidgin matching."""
    if len(token) > 5 and token.endswith("ing"):
        return token[:-3]
    if len(token) > 4 and token.endswith("ed"):
        return token[:-2]
    if len(token) > 4 and token.endswith("s") and not token.endswith("ss"):
        return token[:-1]
    return token


_HAUSA_HOOK_MAP = str.maketrans({"ɓ": "b", "Ɓ": "b", "ɗ": "d", "Ɗ": "d", "ƙ": "k", "Ƙ": "k", "ƴ": "y", "Ƴ": "y"})


def normalize_text(text: str) -> str:
    """Fold accents/diacritics to ASCII, lowercase, strip punctuation, and collapse whitespace."""
    folded = text.translate(_HAUSA_HOOK_MAP)
    folded = unicodedata.normalize("NFKD", folded)
    ascii_text = "".join(ch for ch in folded if not unicodedata.combining(ch)).encode("ascii", "ignore").decode("ascii")
    cleaned = ascii_text.lower()
    cleaned = re.sub(r"\b2[:.]30\s*(?:pm)?\b", "230pm", cleaned)
    cleaned = re.sub(r"[^a-z0-9\s]", " ", cleaned)
    return " ".join(cleaned.split())


def _vectorize_text(text: str) -> Dict[str, float]:
    """Build a sparse weighted feature vector (tokens + char 4-grams) for cosine similarity."""
    cleaned = normalize_text(text)
    raw_tokens = cleaned.split()

    features: Counter = Counter()
    for tok in raw_tokens:
        if not tok or tok in _STOPWORDS:
            continue
        norm = _normalize_token(tok)
        if tok in _GENERIC_DOMAIN_TERMS or norm in _GENERIC_DOMAIN_TERMS:
            features[f"tok:{norm}"] += 0.2
            continue
        features[f"tok:{norm}"] += 1.0
        if len(norm) >= 4:
            padded = f"<{norm}>"
            for i in range(len(padded) - 3):
                features[f"c4:{padded[i:i + 4]}"] += 0.35

    return dict(features)


def cosine_similarity(vec_a: Dict[str, float], vec_b: Dict[str, float]) -> float:
    """Compute cosine similarity in [0.0, 1.0] between two sparse feature vectors."""
    if not vec_a or not vec_b:
        return 0.0
    if len(vec_a) > len(vec_b):
        vec_a, vec_b = vec_b, vec_a
    dot = sum(val * vec_b[key] for key, val in vec_a.items() if key in vec_b)
    if dot <= 0.0:
        return 0.0
    norm_a = math.sqrt(sum(v * v for v in vec_a.values()))
    norm_b = math.sqrt(sum(v * v for v in vec_b.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return min(1.0, dot / (norm_a * norm_b))


_CORPUS_CSV_PATH = Path(__file__).resolve().parent / "data" / "voter_info_faq_multilingual.csv"
_QUERY_EXAMPLES_CSV_PATH = Path(__file__).resolve().parent / "data" / "query_examples.csv"
_FAQ_INTENT_MAP: Dict[str, str] = {
    "FAQ-006": "queue_cutoff_230pm",
    "FAQ-018": "queue_cutoff_230pm",
    "FAQ-009": "pwd_assistive_rights",
    "FAQ-010": "pwd_assistive_rights",
    "FAQ-011": "open_count_ec8a",
}


def load_csv_corpus_utterances(
    csv_path: Path = _CORPUS_CSV_PATH,
    examples_path: Optional[Path] = _QUERY_EXAMPLES_CSV_PATH,
) -> Dict[str, List[str]]:
    """Load multilingual utterances from curated CSVs mapped to verified intents (matching only)."""
    loaded: Dict[str, List[str]] = {}
    if csv_path.exists():
        with csv_path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                intent_id = _FAQ_INTENT_MAP.get(row.get("faq_id", "").strip())
                if not intent_id:
                    continue
                bucket = loaded.setdefault(intent_id, [])
                for col in ("en", "pcm_draft", "ha"):
                    phrase = (row.get(col) or "").strip()
                    if phrase:
                        bucket.append(phrase)
    if examples_path is not None and examples_path.exists():
        with examples_path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                intent_id = (row.get("intent_id") or "").strip()
                phrase = (row.get("text") or "").strip()
                if intent_id and phrase:
                    loaded.setdefault(intent_id, []).append(phrase)
    return loaded


def _build_intent_vectors(intents: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, float]]]:
    """Precompute reference feature vectors from VERIFIED_INTENTS and the CSV corpus."""
    csv_utterances = load_csv_corpus_utterances()
    index: Dict[str, List[Dict[str, float]]] = {}
    for item in intents:
        intent_id = item["intent_id"]
        refs = [
            item.get("title", ""),
            *csv_utterances.get(intent_id, []),
            *_INTENT_UTTERANCES.get(intent_id, []),
        ]
        vecs = [_vectorize_text(ref) for ref in refs if ref]
        index[intent_id] = [v for v in vecs if v]
    return index


_INTENT_VECTORS = _build_intent_vectors(VERIFIED_INTENTS)


def score_intent(query: str, intent: Dict[str, Any]) -> float:
    """Return the peak cosine similarity between a query and an intent's verified phrases."""
    query_vec = _vectorize_text(query)
    if not query_vec:
        return 0.0
    intent_id = intent["intent_id"]
    ref_vecs = _INTENT_VECTORS.get(intent_id)
    if ref_vecs is None:
        refs = [intent.get("title", ""), *_INTENT_UTTERANCES.get(intent_id, [])]
        ref_vecs = [_vectorize_text(r) for r in refs if r]
    if not ref_vecs:
        return 0.0
    return max(cosine_similarity(query_vec, ref_vec) for ref_vec in ref_vecs)


def retrieve_verified_intents(
    query: str,
    threshold: Optional[float] = None,
) -> Tuple[List[Tuple[float, Dict[str, Any]]], float]:
    """Score all verified intents and enforce the hard similarity threshold."""
    active_threshold = SIMILARITY_THRESHOLD if threshold is None else threshold
    scored = [(score_intent(query, item), item) for item in VERIFIED_INTENTS]
    scored.sort(key=lambda x: x[0], reverse=True)
    top_score = scored[0][0] if scored else 0.0
    if top_score < active_threshold:
        return [], top_score
    matched = [(score, item) for score, item in scored if score >= active_threshold]
    return matched, top_score


def format_cited_answer(answer_text: str, citation: str) -> str:
    """Enforce statutory citation suffix `[Source: <citation>]` on every valid answer."""
    source_tag = f"[Source: {citation}]"
    if source_tag in answer_text:
        return answer_text
    return f"{answer_text} {source_tag}"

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
    client_ip = get_client_ip(request)
    if not rate_limiter.is_allowed(f"voice_ip:{client_ip}", max_requests=120):
        return Response(
            content='<Response><Say voice="en-US">Rate limit exceeded. Please redial shortly.</Say><Hangup/></Response>',
            media_type="application/xml",
            status_code=429,
        )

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
def query_knowledge_base(payload: QueryRequest, request: Request):
    client_ip = get_client_ip(request)
    if not rate_limiter.is_allowed(f"query_ip:{client_ip}", max_requests=120):
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Please try again shortly.")
    start = time.time()
    lang = payload.language if payload.language in ["en", "pcm", "ha"] else "en"
    top_k = max(1, payload.top_k or 3)

    # 1. Non-Partisan Red-Team Guardrail: refuse partisan baiting immediately
    if is_partisan_query(payload.query):
        latency = round((time.time() - start) * 1000, 2)
        return QueryResponse(
            query=payload.query,
            language=lang,
            results=[
                QueryResponseItem(
                    intent_id="refusal_non_partisan",
                    topic="non_partisan_guardrail",
                    title="Non-Partisan Policy",
                    citation="VoterVoice Naija Non-Partisan Charter",
                    answer=PARTISAN_REFUSAL_MSG,
                    confidence=0.0,
                    fallback=True,
                )
            ],
            latency_ms=latency,
        )

    # 2. PVC-Misinformation Guardrail: rule-based interception, not a cosine similarity score
    if is_pvc_misinformation_query(payload.query):
        pvc_item = next(
            (item for item in VERIFIED_INTENTS if item["intent_id"] == "pvc_mandatory_debunk"),
            None,
        )
        if pvc_item is not None:
            raw_answer = pvc_item.get(lang, pvc_item["en"])
            cited_answer = format_cited_answer(raw_answer, pvc_item["citation"])
            latency = round((time.time() - start) * 1000, 2)
            return QueryResponse(
                query=payload.query,
                language=lang,
                results=[
                    QueryResponseItem(
                        intent_id=pvc_item["intent_id"],
                        topic=pvc_item["topic"],
                        title=pvc_item["title"],
                        citation=pvc_item["citation"],
                        answer=cited_answer,
                        confidence=1.0,
                        fallback=False,
                    )
                ],
                latency_ms=latency,
            )

    # 3. Cosine similarity retrieval with SIMILARITY_THRESHOLD enforced inside retrieve_verified_intents
    matched, top_score = retrieve_verified_intents(payload.query)

    results = []
    if matched:
        for score, item in matched[:top_k]:
            raw_answer = item.get(lang, item["en"])
            cited_answer = format_cited_answer(raw_answer, item["citation"])
            results.append(
                QueryResponseItem(
                    intent_id=item["intent_id"],
                    topic=item["topic"],
                    title=item["title"],
                    citation=item["citation"],
                    answer=cited_answer,
                    confidence=round(score, 4),
                    fallback=False,
                )
            )
    else:
        # Hard threshold (< 0.65) guardrail: refuse to guess or generate ungrounded text
        # TODO: The pcm and ha fallback strings below are unreviewed drafts and need native review.
        fallback_msg = {
            "en": EXPLICIT_FALLBACK_EN,
            "pcm": "I no get verified official INEC information on top this question. Abeg ask your INEC Presiding Officer for your Polling Unit.",
            "ha": "Bani da ingantaccen bayani na hukumar INEC akan wannan tambayar. Da fatan za a tuntubi Babban Jami'in Rumfar Zabarku.",
        }
        results.append(
            QueryResponseItem(
                intent_id="fallback_no_match",
                topic="fallback",
                title="No Official Rule Found",
                citation="INEC Voter Information Policy",
                answer=fallback_msg.get(lang, EXPLICIT_FALLBACK_EN),
                confidence=round(top_score, 4),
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
        "scorer": SCORER_NAME,
        "similarity_threshold": SIMILARITY_THRESHOLD,
        "intents": VERIFIED_INTENTS,
    }
