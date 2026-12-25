# VoterVoice Naija: Full System Scope & Technical Specification

> **Official Competition Track:** #AI4Elections Hackathon (Rise Networks) — **Track 3: Inclusive and Multilingual Electoral / Civic Technology**  
> **Authoritative Version:** 2.0 (November 2026)  
> **Legal Ground Truth:** **Electoral Act 2026** (signed 18 Feb 2026, repealing the 2022 Act) & INEC Regulations Clause 28  
> **Monorepo:** `https://github.com/emarkees/votervoice-naija.git` (Branch: `develop`)  
> **Accompanying Document:** `docs/VoterVoice_Naija_System_Scope_Specification.pdf`

---

## 1. Executive Summary & One-Sentence Pitch

> **The One-Sentence Definition:**  
> **VoterVoice Naija** is a dual-access, zero-data civic technology platform delivering verified multilingual electoral information to Nigerian citizens across basic 2G feature phones (USSD & IVR) and an offline-resilient web simulator, grounded strictly in the **Electoral Act 2026**.

In Nigerian elections, conventional digital civic tools fail because they presuppose high-speed 4G/5G internet, costly data subscriptions, and literacy in formal legal English. This systematically disenfranchises rural voters, illiterate citizens, and Persons with Disabilities (PWDs). VoterVoice Naija bridges this divide by bringing conversational AI down to the lowest common denominator—**basic 2G "Yam" feature phones**—using **telecom USSD (`*384*24#`)** and **toll-free voice calls (`0800-VOTE-NG`)** in **Hausa, Yoruba, Igbo, and Nigerian Pidgin**, accompanied by an interactive browser-based Nokia 2G phone simulator for hackathon judges and an inclusive assistive suite.

---

## 2. The 4 Pillars of Electoral Exclusion (The Problem Solved)

Every single feature, endpoint, and prompt in VoterVoice Naija maps directly to solving one of these four systemic barriers:

1. **Hardware & Connectivity Divide (Over 40% of Rural Adults):**
   - *Problem:* Millions of voting-age Nigerians own basic 2G feature phones ("Yam phones" e.g., Nokia 105, Tecno T301) incapable of running mobile browsers or apps.
   - *Solution:* Works natively over GSM signaling channels (USSD & IVR voice) requiring **zero mobile data** and **zero internet access**.
2. **The Linguistic & Dialectal Chasm (Over 500 Languages):**
   - *Problem:* Over 90% of Nigerian civic tech tools are published strictly in English, alienating millions of citizens who speak indigenous languages.
   - *Solution:* Verifies and delivers electoral rights in **Hausa, Yoruba, Igbo, and Nigerian Pidgin**, translating complex statutory provisions into natural, conversational phrasing.
3. **Text Illiteracy & Oral Culture (Millions of Eligible Voters):**
   - *Problem:* Millions of voters cannot read written text, but possess high oral fluency and engage civically through spoken dialogue.
   - *Solution:* Replaces text screens with **pre-rendered native audio guides** accessible via toll-free phone calls and simple keypad DTMF tones.
4. **Systemic Exclusion of Persons with Disabilities (Over 25 Million PWDs):**
   - *Problem:* Deaf voters lack standardized visual voting procedure guides at polling units; visually impaired voters lack accessible rehearsal mechanisms.
   - *Solution:* Provides an interactive **Digital Form EC30PWD** visual sequence for deaf voters and audio-guided ballot navigation practice.

---

## 3. Real-World Target Beneficiaries & Personas

- **Mallam Musa (Rural Sokoto):** 54-year-old millet farmer, owns a basic 2G phone, speaks Hausa only. Dials `*384*24#` to understand his rights if his biometric thumbprint is not recognized by BVAS, learning how to request facial accreditation under Section 47.
- **Mama Blessing (Warri Market):** 42-year-old trader, basic phone user, speaks Nigerian Pidgin. Calls `0800-VOTE-NG` to learn how to fold her ballot paper inwardly and vertically to prevent wet indelible ink from voiding her vote.
- **Amina (Student in Oyo):** 21-year-old deaf first-time voter. Uses the Digital Form EC30PWD guide on a shared screen, understanding each step from accreditation to casting her ballot independently.

---

## 4. The 5 Core Capabilities (What It Does)

### Capability 1: 2G USSD Fast-Track Gateway (`*384*24#`)
- **Protocol:** GSM USSD Signaling (Africa's Talking Sandbox / Web Dialer).
- **Behavior:** Dials `*384*24#` &rarr; Session opens with `CON` menu (Language selection: 1. English, 2. Pidgin, 3. Hausa) &rarr; Topic menu (1. Accreditation & BVAS, 2. Voting Hours, 3. Ballot Secrecy) &rarr; Returns verified statutory text terminated with `END`.
- **Constraint:** All USSD messages strictly formatted to under **160 characters** to prevent GSM packet fragmentation.

### Capability 2: Toll-Free IVR Voice Service (`0800-VOTE-NG`)
- **Protocol:** Inbound Voice Call (Africa's Talking Voice API / SIP).
- **Economics:** 100% free for the caller via telecom reverse-billing.
- **Architecture:** Callers select language via keypad tones (DTMF), speak their question, and listen to **curated, pre-rendered native audio clips** in Hausa and Pidgin. Pure retrieval avoids phone call latency and eliminates ungrounded hallucinations.

### Capability 3: Browser-Based 2G Nokia Phone Simulator
- **Frontend:** Next.js 14 App Router + Tailwind CSS (`frontend/src/components/PhoneSimulator.tsx`).
- **Purpose:** Hackathon judges outside Nigeria cannot dial live African telco shortcodes. The simulator lets judges interact with a realistic vintage Nokia feature phone, dialing `*384*24#` or `0800` directly in the browser and making live requests to the backend.

### Capability 4: PWD Inclusive Assistive Suite
- **Digital Form EC30PWD:** High-contrast step-by-step visual voting procedure modal designed for deaf and non-literate voters, based on official INEC PWD posters.
- **Audio Ballot Rehearsal:** Spoken layout rehearsal for visually impaired voters.
- **Accessibility:** Designed to meet WCAG 2.1 AA with high-contrast mode (>= 7:1 ratio) and 48px touch targets.

### Capability 5: Multilingual Grounded Intent Retrieval Engine
- **Model:** Semantic dense embeddings using `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`.
- **Corpus:** 25 verified electoral intents mapped directly to clauses in the **Electoral Act 2026** and INEC Guidelines.
- **Guardrail:** Cosine similarity threshold at **0.65**. If similarity < 0.65, refuses hallucination: *"I do not have verified official INEC information on this query."*

---

## 5. System Architecture & Endpoints

```
[Citizen Touchpoints]
      |
      +---> 2G Feature Phone (USSD *384*24#)
      +---> Toll-Free Voice Call (0800)
      +---> Web Browser Nokia 2G Simulator
      |
      v
[Gateway & Security Layer]
      |
      +---> Africa's Talking Webhooks / Next.js API
      +---> FastAPI Backend (Python 3.11 Asynchronous)
      +---> NDPA 2023 SHA-256 Caller Phone Hashing (Zero Raw MSISDN Storage)
      |
      v
[AI Semantic Matching Engine]
      |
      +---> Multilingual Embeddings (paraphrase-multilingual-MiniLM-L12-v2)
      +---> Cosine Similarity Check (Threshold >= 0.65)
      |
      v
[Ground Truth Stores]
      |
      +---> Electoral Act 2026 Corpus & Citations
      +---> Pre-Rendered Native Audio Bank (Hausa & Nigerian Pidgin)
```

### Data Contracts
1. **USSD Production Webhook (`POST /api/ussd` & `POST /api/ussd/{webhook_token}`):**
   - **Request Form Data:** `sessionId`, `serviceCode`, `phoneNumber`, `text`
   - **Auth:** When `WEBHOOK_SECRET` is configured (use URL-safe letters/digits only, e.g., `secrets.token_hex(16)` or `secrets.token_urlsafe(24)`, and rotate after demos), requests must supply either the `X-Webhook-Secret` header on `/api/ussd` or the secret callback path (`/api/ussd/<WEBHOOK_SECRET>` for Africa's Talking dashboard URL field). If `WEBHOOK_SECRET` is unset, `POST /api/ussd/{anything}` is strictly rejected (`401`).
   - **Rate Limit:** Keyed per `sessionId` (30 requests/minute) so shared carrier egress IPs do not throttle concurrent callers.
   - **Response Format:** Plain text (`GSM-7` only) starting with `CON ` (continue session) or `END ` (terminate session), length <= 160 septets.
2. **Web Simulator USSD Endpoint (`POST /api/simulator/ussd`):**
   - **Consumers:** Browser-based 2G Nokia Web Simulator (`frontend/src/components/PhoneSimulator.tsx`), which cannot hold server-side webhook secrets.
   - **Request Form Data or JSON:** `sessionId`, `serviceCode`, `phoneNumber`, `text`
   - **Auth & Rate Limit:** Public endpoint (no webhook secret required); protected via trusted-proxy client IP extraction (`PROXY_IP_HEADER` if set, otherwise `X-Forwarded-For` indexed from the right by `TRUSTED_PROXY_HOPS=1` so client-spoofed leftmost entries cannot reset limits) keyed per `client_ip:sessionId` (30 req/min) plus a shared-IP burst limit (300 req/min per `client_ip`) so judges on shared Wi-Fi do not throttle each other.
   - **Response Format:** Plain text (`GSM-7` only) starting with `CON ` or `END `, length <= 160 septets.
3. **Intent Query API (`POST /api/query`):**
   - **Request JSON:** `{"query": "wetin be BVAS", "language": "pcm"}`
   - **Response JSON:** `{"intent_id": "bvas_failure", "confidence": 0.88, "answer": "...", "citation": "Electoral Act 2026, Section 47", "audio_url": "/audio/pcm/bvas.mp3"}`

---

## 6. Statutory Legal Pillars (Electoral Act 2026)

> [!IMPORTANT]
> The **Electoral Act 2022 was repealed and re-enacted as the Electoral Act 2026** (signed into law on 18 February 2026). All system prompts and outputs MUST strictly reflect the 2026 statute:

1. **BVAS Mandatory Accreditation (Sections 47 & 51):**  
   The Bimodal Voter Accreditation System (BVAS) is the SOLE mandatory accreditation method. If a BVAS malfunctions and a replacement cannot be deployed within 24 hours, the election at that polling unit is cancelled and rescheduled.
2. **2:30 PM Queue Protection Right (INEC Regulations Clause 28):**  
   Voting queues officially close at 2:30 PM. Any voter standing in line by 2:30 PM has an inviolable statutory right to be accredited and vote. Polling officials cannot dismiss queued voters.
3. **Inward Vertical Ballot Fold (INEC Voter Education):**  
   Voters must fold their ballot inwardly and vertically to prevent wet indelible ink from smudging into an adjacent candidate's box, which would invalidate the vote.
4. **PWD Accommodations (Section 54 & INEC PWD Framework):**  
   Voters with disabilities have priority voting rights, access to the Braille ballot guide (Form EC30E PWD), the EC30PWD poster, and the right to choose an assistant of their choice.
5. **Open Count Witnessing & Form EC8A (Section 60):**  
   Presiding Officers must count ballots publicly in front of voters, announce scores aloud, record them on Form EC8A, and paste a completed copy visibly on the polling unit wall before collation transit.
6. **Presidential Election Date:**  
   Officially rescheduled by INEC to **Saturday, 16 January 2027**.

---

## 7. Non-Negotiable Red Lines (What Agents Must NEVER Build)

> [!CAUTION]
> Violating any of these non-negotiables leads to immediate disqualification:

1. **NO Live INEC System Probing:** Never attempt to connect to, scrape, or probe INEC live enrollment or IREV databases. Use synthetic/static data only.
2. **NO Voting over Phone or Internet:** Electronic voting is illegal under Nigerian law. VoterVoice is strictly an informational and protection service.
3. **NO Real-Time Crowdsourced Result Collation:** Never build crowdsourced vote tallying or unofficial election result declarations. Stage 5 is strictly public count education.
4. **NO Unverified Live LLM Text Generation:** Never allow an LLM to generate spontaneous unconstrained answers on phone lines. Unconstrained LLMs hallucinate dates and legal clauses. Use pure intent matching and verified text only.
5. **NO Storing Raw Phone Numbers or Audio:** Under the Nigeria Data Protection Act (NDPA 2023), raw caller numbers must be hashed immediately with SHA-256. Zero voice recordings may be saved on disk.
6. **NO Partisan Recommendations:** The bot must strictly refuse questions asking who to vote for, candidate evaluations, or party comparisons: *"VoterVoice Naija is non-partisan and does not endorse candidates."*

---

## 8. Master Agent System Prompt (Copy-Paste for LLMs)

Copy and paste this prompt when instructing AI coding assistants (ChatGPT, Claude, Cursor, Antigravity):

```text
You are an expert full-stack civic engineer working on VoterVoice Naija for Track 3 of the #AI4Elections Hackathon (Rise Networks).

PROJECT IDENTITY & MISSION:
VoterVoice Naija is a zero-data, dual-access civic tech platform delivering verified multilingual electoral information across basic 2G feature phones (USSD *384*24# & IVR Voice 0800) and an accessible Next.js web simulator for voters in Nigeria. Languages: English, Nigerian Pidgin, Hausa, Yoruba, Igbo.

STRICT LEGAL BASE:
You MUST ground all electoral rules exclusively in the Electoral Act 2026 (signed 18 Feb 2026) and INEC Published Guidelines. NEVER cite the repealed 2022 Act.
• BVAS is the sole mandatory accreditation device; if not replaced in 24 hours, PU election is rerun (Sec 47 & 51).
• Any voter in queue by 2:30 PM has an inviolable right to vote (INEC Guidelines Clause 28).
• Inward vertical fold prevents wet indelible ink smudging into adjacent party boxes (INEC Manual).
• PWDs have priority voting, Braille guides (EC30E PWD), and right to choose an escort (Sec 54).
• Open count witnessing, loud announcements, and Form EC8A wall pasting are mandatory (Sec 60).
• Presidential election date is Saturday, 16 January 2027.

ARCHITECTURE & DATA CONTRACTS:
1. Backend: FastAPI (Python 3.11). Exposes POST /api/ussd (Form Data: sessionId, serviceCode, phoneNumber, text returning CON/END strings under 160 chars) and POST /api/query (JSON: query, language returning cited answers).
2. AI Engine: Pure intent retrieval using sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 over 25 verified intents. If cosine similarity < 0.65, return fallback: "I do not have verified official INEC information on this query."
3. Frontend: Next.js 14 App Router + Tailwind CSS. Features interactive 2G Nokia phone simulator, Digital Form EC30PWD modal for deaf voters, and high-contrast WCAG 2.1 AA mode (contrast >= 7:1).
4. Privacy (NDPA 2023): Immediately hash incoming phone numbers with SHA-256. Store zero raw phone numbers or voice audio.
5. Red Lines: Zero live LLM text generation on phone lines (pre-rendered native audio only). Zero live INEC system probing. Zero voting over phone/web. Zero crowdsourced result tallying. Strictly non-partisan.
```

---

## 9. Team Member Ownership & Verification

| Member | Role | Primary Deliverables (Sprint Nov 26 - Nov 30) |
| :--- | :--- | :--- |
| **Adeyemi Olusola** | Lead AI & Speech Systems Engineer | Multilingual MiniLM intent retrieval, 0.65 threshold, 15-test evaluation benchmark |
| **Olalekan Olatunbosun** | Telephony, USSD & Backend Engineer | FastAPI USSD webhook (`*384*24#`), Africa's Talking integration, SHA-256 NDPA privacy |
| **Martha Onweye** | Accessibility UI/UX & Web Simulator | Next.js 2G Nokia phone simulator, Digital Form EC30PWD modal, WCAG 2.1 AA contrast |
| **Richard Obodo** | Civic Research & Content Translation | 25 verified intents in Pidgin & Hausa, 10 native audio clips, 2-minute demo video script |
