# Judges Guide — VoterVoice Naija (DRAFT)

> **Disclaimer:** Independent hackathon prototype. Not affiliated with or endorsed by INEC. Sandbox demo only.

## 1. Try the Demo
- **Web Simulator (Vercel):** `https://<your-vercel-app>.vercel.app` (`TODO`: insert live URL)
- **Backend API (Render):** `https://<your-render-backend>.onrender.com/health` (`TODO`: insert live URL)
- **Pre-demo warm-up:** Open `/health` first and wait for HTTP 200 (Render free tier sleeps after 15 minutes of inactivity and takes ~1 minute to cold-start).
- **Suggested flow:** See [docs/DEMO_SCRIPT.md](DEMO_SCRIPT.md) (`*384*24#` -> `1` -> `2`, simulated `0800` audio, visual voting guide modal, and `/api/query` adversarial test).

## 2. Run Backend Tests Locally (5 Commands)
```bash
git clone https://github.com/emarkees/votervoice-naija.git
cd votervoice-naija && python3 -m venv .venv && .venv/bin/pip install -r backend/requirements-dev.txt
PYTHONPATH=. .venv/bin/pytest backend/tests -q -rs
.venv/bin/pip-audit -r backend/requirements.txt
PYTHONPATH=. .venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

## 3. What Is Simulated vs Real
| Component | Status | Notes |
| --- | --- | --- |
| FastAPI backend (`/api/ussd`, `/api/simulator/ussd`, `/api/query`, `/health`) | **Real** | Runs live logic, cosine retrieval, guardrails, and rate limiting |
| USSD carrier shortcode (`*384*24#`) | **Sandbox** | Africa's Talking sandbox & browser simulator only; no live telco shortcode |
| `0800` voice audio & transcript | **Simulated** | Browser demo (`Simulated 0800 call`), English synthesized voice fallback; MP3s pending |
| Visual Voting Guide modal | **Educational** | Simplified 5-step guide inspired by EC30 PWD; not the official physical INEC poster |
| Yoruba (`yo`) & Igbo (`ig`) | **Planned** | Question rows seeded in CSV only; not served in USSD or `/api/query` |

## 4. Deliverable Locations
See [docs/SUBMISSION_INDEX.md](SUBMISSION_INDEX.md) for the complete index of repo paths and statuses.
