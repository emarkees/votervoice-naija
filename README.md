# 🗳️ VoterVoice Naija
### *Inclusive, Multilingual & Offline-Resilient Civic Technology for All Nigerians*

[![Hackathon: #AI4Elections](https://img.shields.io/badge/Hackathon-%23AI4Elections%20Track%203-008751?style=for-the-badge)](https://ai4elections.risenetworks.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-E07A5F?style=for-the-badge)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-0284C7?style=for-the-badge&logo=python)](https://python.org)
[![Next.js 14](https://img.shields.io/badge/Next.js-14-000000?style=for-the-badge&logo=nextdotjs)](https://nextjs.org)

**VoterVoice Naija** is designed to widen electoral access by delivering verified statutory information and ballot-protection guidance to rural, non-literate, and PWD citizens across Nigeria.

Built as a **prototype demonstrated on the Africa's Talking Sandbox** (`*384*24#` USSD and toll-free IVR voice concepts) alongside an interactive browser-based 2G feature-phone simulator, the platform delivers verified intent retrieval in **English, Nigerian Pidgin, and Hausa** (with **Yoruba** and **Igbo** seeded in the curated FAQ dataset for expansion). All answers are strictly grounded in the **Electoral Act 2026** and INEC Regulations, with zero live LLM text generation.

---

## 📁 Repository Structure (Monorepo)

```
votervoice-naija/
├── docs/
│   ├── SYSTEM_SCOPE_SPECIFICATION.md               # System Scope & Architecture Blueprint
│   ├── VoterVoice_Naija_System_Scope_Specification.pdf
│   ├── VoterVoice_Naija_Team_Sprint_Directive.pdf
│   └── VoterVoice_Naija_Track3_Pitch.pdf           # Official Hackathon Proposal
├── backend/                                        # FastAPI Telephony & Grounded Retrieval Service
│   ├── data/
│   │   └── voter_info_faq_multilingual.csv         # Curated multilingual electoral FAQ corpus
│   ├── tests/                                      # Pytest contract, privacy, session, IVR & guardrail suites
│   ├── main.py                                     # Unified FastAPI app (/api/ussd, /api/simulator/ussd, /api/query, /api/intents)
│   ├── Dockerfile
│   ├── .env.example
│   ├── requirements.txt
│   └── requirements-dev.txt
├── frontend/                                       # Next.js 14 + Tailwind CSS (v4) Web Simulator
│   ├── src/
│   │   ├── app/                                    # App Router (Home & Layout)
│   │   └── components/
│   │       ├── PhoneSimulator.tsx                  # 2G Feature Phone Interactive Emulator
│   │       └── voiceAudioEngine.ts                 # Multilingual IVR / Web Audio guidance engine
│   ├── package.json
│   ├── postcss.config.mjs
│   └── tsconfig.json
├── docker-compose.yml                              # Full-stack container orchestration
├── render.yaml                                     # Render backend deployment blueprint
├── vercel.json                                     # Root configuration for Vercel deployment
└── .gitignore
```

---

## 🚀 Quickstart: Deploying to Vercel (Live Prototype Link)

To deploy the web simulator prototype on Vercel:

1. Push your reviewed PR branch into `develop` (every push to `develop` deploys to Vercel) or `main`.
2. Go to **[vercel.com/new](https://vercel.com/new)** and import your `votervoice-naija` repository.
3. In **Project Settings**:
   * **Root Directory:** Select `frontend` (or leave root as `vercel.json` automatically targets `frontend`).
   * **Framework Preset:** `Next.js`
4. Click **Deploy**. Vercel will build and assign you a live URL (e.g., `https://votervoice-naija.vercel.app`).

---

## 💻 Local Development Setup

### 1. Frontend Web Simulator (Member 3)
```bash
cd frontend
npm install
npm run dev
# Open http://localhost:3000 to test the on-screen 2G feature phone simulator
```

### 2. Backend Telephony & Retrieval API (Members 1 & 2)
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --port 8000
```

---

## 👥 Team Zeniva — Roles & Responsibilities

* **Adeyemi Olusola (Product Manager & Lead AI/Speech Systems Engineer):** Overall product architecture, multilingual intent retrieval pipeline (`sparse_token_char4_cosine` cosine-similarity guardrail for English, Nigerian Pidgin, and Hausa), and vector grounding on the *Electoral Act 2026* with anti-hallucination guardrails.
* **Olalekan Olatunbosun (Telephony, USSD & Backend Engineer):** Real-time telecom infrastructure, Africa's Talking USSD & voice callback webhooks, Redis session caching for stateful multi-turn sessions, NDPA 2023 privacy hashing, and FastAPI service integration.
* **Martha Onweye / Charlse Locho (Accessibility UI/UX & Web Simulator Engineer):** Next.js 14 web application, interactive on-screen 2G feature-phone emulator, WCAG 2.1 AA design standards, and PWD suite (digital Form EC30PWD).
* **Richard Obodo (Civic Research, Content Translation & Demo Lead):** Ground-truth INEC legal research, native translation quality auditing (English, Nigerian Pidgin, Hausa; Yoruba/Igbo dataset curation), ballot-protection testing, and producing the mandatory 2-minute demonstration video.

---

## 📜 Official Pitch & Specification Documents
For the complete technical blueprint, legal guardrails (**Electoral Act 2026, Sections 47, 51, 54, 60** & **INEC Regulations 2026, Reg 28**), and human-centric design system, see:
* [`docs/SYSTEM_SCOPE_SPECIFICATION.md`](docs/SYSTEM_SCOPE_SPECIFICATION.md)
* [`docs/VoterVoice_Naija_Track3_Pitch.pdf`](docs/VoterVoice_Naija_Track3_Pitch.pdf)

---

## ⚖️ License
Distributed under the [MIT License](LICENSE). Built for the #AI4Elections Hackathon organized by Rise Networks and partners.
