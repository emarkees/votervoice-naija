# Team Zeniva: 4-Day Sprint Directive (Nov 26 – Nov 30, 2026)
## **VoterVoice Naija: Engineering Execution Plan, Legal Grounding & Role Directives**

> **Official Competition Track:** #AI4Elections Hackathon (Rise Networks) — **Track 3: Inclusive and Multilingual Electoral / Civic Technology**  
> **Author & Project Manager:** Adeyemi Olusola (Lead AI Systems Engineer / Product Manager)  
> **Accompanying Official Documents:**
> - PDF Deliverable: [`docs/VoterVoice_Naija_Team_Sprint_Directive.pdf`](file:///home/gamp/Music/votervoice-naija/docs/VoterVoice_Naija_Team_Sprint_Directive.pdf)
> - Scope Specification: [`docs/VoterVoice_Naija_System_Scope_Specification.pdf`](file:///home/gamp/Music/votervoice-naija/docs/VoterVoice_Naija_System_Scope_Specification.pdf)
> - Accessibility Specification: [`docs/VoterVoice_Naija_Accessibility_UIUX_Specification.pdf`](file:///home/gamp/Music/votervoice-naija/docs/VoterVoice_Naija_Accessibility_UIUX_Specification.pdf)
> - Target Milestone: Full end-to-end working prototype integrated before **Monday, November 30, 2026 at 9:00 AM WAT**.

---

### Directive Visual Preview (Pages 1 – 5)

````carousel
![Page 1: Sprint Charter, Architecture & Shared Interface Contracts](/home/gamp/.gemini/antigravity/brain/aa56e3a0-1ca0-4340-98b4-ce1bf01c553d/sprint_page-1.png)
<!-- slide -->
![Page 2: Member 1 Directive — Adeyemi Olusola (Lead AI & Speech)](/home/gamp/.gemini/antigravity/brain/aa56e3a0-1ca0-4340-98b4-ce1bf01c553d/sprint_page-2.png)
<!-- slide -->
![Page 3: Member 2 Directive — Olalekan Olatunbosun (Telephony & USSD)](/home/gamp/.gemini/antigravity/brain/aa56e3a0-1ca0-4340-98b4-ce1bf01c553d/sprint_page-3.png)
<!-- slide -->
![Page 4: Members 3 & 4 Directives — Martha Onweye (UI/UX) & Richard Obodo (Civic)](/home/gamp/.gemini/antigravity/brain/aa56e3a0-1ca0-4340-98b4-ce1bf01c553d/sprint_page-4.png)
<!-- slide -->
![Page 5: Master Timeline, Acceptance Matrix & Supervisor Sign-Off](/home/gamp/.gemini/antigravity/brain/aa56e3a0-1ca0-4340-98b4-ce1bf01c553d/sprint_page-5.png)
````

---

## 1. Statutory Legal Verification & Governance
### Comprehensive Resolution of Richard Obodo's Legal Review

To ensure VoterVoice Naija operates as a **zero-hallucination, institutionally authoritative civic platform**, every answer delivered across USSD, IVR, and Web channels must be traceable to the verified provisions of the **Electoral Act 2026** (signed into law on 18 February 2026, repealing the 2022 Act) and official **INEC Regulations and Guidelines**.

The team has verified each discrepancy raised by Richard Obodo and updated the master corpus and directive accordingly:

| Item / Discrepancy Raised | Initial Draft Citation | Verified Statutory Provision | Engineering & Corpus Resolution |
| :--- | :--- | :--- | :--- |
| **1. BVAS Malfunction & Replacement vs Over-Voting** | `Sec 47 & 51` | **Electoral Act 2026, Section 47(2) & 47(3)** (Accreditation & Device Failure)<br>vs.<br>**Section 51(1)–(2)** (Over-Voting) | **Resolved:** Section 51 is strictly removed from the BVAS device failure answer. Section 47(2) mandates BVAS accreditation. Section 47(3) mandates that if a replacement BVAS cannot be provided within 24 hours, the PU election is cancelled and rescheduled within 24 hours. Section 51(1)–(2) is reserved exclusively for over-voting (where votes cast > accredited voters). |
| **2. 2:30 PM Queue Protection Right** | `INEC Guidelines Clause 28` | **INEC Regulations and Guidelines for Elections, Regulations 28 & 29** (empowered by **Electoral Act 2026, Section 46**) | **Resolved:** Electoral Act 2026 Section 28 governs "Notice of Election". Section 46 empowers INEC to prescribe voting hours and polling procedures. Under this authority, INEC Regulations 28 and 29 guarantee that any voter in line by 2:30 PM has an inviolable right to vote, and require officials to physically demarcate the queue end. |
| **3. PWD Accommodations & Form Differentiation** | `EC30E` and `EC30PWD` used interchangeably | **Electoral Act 2026, Section 54(1) & 54(2)**<br>• **Form EC30E PWD**<br>• **Form EC30PWD** | **Resolved:** Distinct labels and operational purposes are strictly enforced:<br>• **Form EC30E PWD:** Tactile Braille Ballot Guide jacket for visually impaired voters.<br>• **Form EC30PWD:** Written and Pictographic Polling Unit Poster for deaf and low-literacy voters.<br>• **Section 54(2):** Guaranteed statutory right to be assisted by an escort of the voter's own choice. |
| **4. Open Counting & Form EC8A Subsections** | Generic `Section 60` | **Electoral Act 2026, Section 60(1), (2), (3), & (5)** | **Resolved:** Exact statutory subsections are encoded:<br>• **Sec 60(1):** Mandatory recording of votes on prescribed Form EC8A.<br>• **Sec 60(2):** Public counting in the presence of voters and party agents.<br>• **Sec 60(3):** Loud and open oral declaration of scores.<br>• **Sec 60(5):** Mandatory conspicuous pasting of Form EC8A at the polling unit before transit. |

---

## 2. The 4 Iron Sprint Principles

1. **Legal Grounding (Electoral Act 2026):**  
   All answers MUST cite verified provisions of the Electoral Act 2026 (enacted 18 Feb 2026) and INEC Regulations (Regulations 28 & 29). No citations of repealed 2022 Act. The system must explicitly state *"I do not have verified official INEC information"* if an inquiry falls below confidence thresholds.
2. **Telephony Realism & Sandbox Demo:**  
   Dedicated USSD codes take 3–6 months via the Nigerian Communications Commission (NCC). We deploy to **Africa's Talking Sandbox (`*384*24#`)** coupled with an on-screen browser 2G Nokia phone simulator for judges. Toll-free `0800` is framed realistically as reverse-billed caller-free access.
3. **Speech Risk Control: Pure Retrieval:**  
   Do NOT allow live generative LLMs to improvise legal advice on live phone lines (high latency and hallucination risk). Spoken queries route to **25 verified intents** via multilingual semantic embeddings and play pre-rendered native audio. Keypad DTMF and USSD act as the deterministic backbone.
4. **NDPA 2023 Privacy & Security by Design:**  
   In compliance with the Nigeria Data Protection Act (NDPA 2023): **Hash incoming phone numbers immediately with SHA-256**. Never persist raw phone numbers or raw voice audio recordings. Authenticate all telecom webhooks.

---

## 3. Executive Role Breakdown & Work Assignments

| Member | Role | Core Responsibility | Key Installs / Tools | Target Deliverables (Before Monday 09:00 WAT) |
| :--- | :--- | :--- | :--- | :--- |
| **Adeyemi Olusola** | Lead AI & PM | Multilingual Intent Engine & Evaluation | `sentence-transformers`, `torch`, `scikit-learn` | Dense multilingual semantic retrieval in Notebook 03; 0.65 refusal threshold; 15-test red-team suite; `MODEL_CARD.md`. |
| **Olalekan Olatunbosun** | Telephony & Backend | Africa's Talking USSD & Session Gateway | `africastalking`, `redis`, `uvicorn`, `ngrok` | Provision Sandbox `*384*24#`; build 3-tier USSD state machine; enforce SHA-256 phone hashing; Redis 60s TTL cache. |
| **Martha Onweye / Charlse Locho** | UI/UX & Web Sim | 2G Phone Simulator & Accessibility | Next.js 14, Tailwind, Lucide, Radix Dialog | Connect keypad to `/api/ussd`; audio playback for `0800`; Digital Form EC30PWD modal for deaf voters; WCAG 2.1 AA mode. |
| **Richard Obodo** | Civic Research & Demo | Ground-Truth Legal Corpus & Audio | Audacity / Voice Recorder, CSV Editor | Finalize 25 intents citing Electoral Act 2026; translate `pcm_draft` and `ha`; record 10 native `.mp3` clips; script 2-min demo video. |

---

## 4. Detailed Member Directives

### Member 1: Adeyemi Olusola (Lead AI Systems Engineer & Product Manager)
- **Target Files:** `notebooks/03_track3_multilingual_faq_retrieval.ipynb`, `src/benchmark_multilingual.py`, `docs/MODEL_CARD.md`
- **Concrete Deliverables:**
  1. **Multilingual Embedding Upgrade:** Deploy `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` over the 25-intent corpus to enable cross-lingual matching across English, Pidgin, Hausa, Yoruba, and Igbo.
  2. **Confidence Guardrails:** Enforce a hard refusal cutoff at **cosine similarity = 0.65**. Sub-0.65 queries return: *"I do not have verified official INEC information regarding this query. Please consult your Polling Unit Presiding Officer."*
  3. **Adversarial Benchmark (15 Tests):** Validate 5 partisan baiting attacks (100% non-partisan refusal), 5 misinformation debunking queries (mandating PVC under Section 47(2)), and 5 out-of-scope queries (100% clean fallback).
  4. **Deliverables Sign-Off:** Model Card and standalone CLI benchmark executable.

### Member 2: Olalekan Olatunbosun (Telephony & Backend Systems Lead)
- **Target Files:** `backend/main.py`, `backend/requirements.txt`, `backend/.env.example`
- **Concrete Deliverables:**
  1. **Provision Africa's Talking Sandbox:** Register account, configure service code `*384*24#`, and tunnel local FastAPI webhook via ngrok.
  2. **3-Tier USSD State Machine (`POST /api/ussd`):**
     - Level 0 (`text = ""`): Language menu (1. English, 2. Pidgin, 3. Hausa).
     - Level 1 (`text = "1"`): Category menu (1. Polling Rules, 2. 2:30pm Queue Right, 3. BVAS 24hr Rule, 4. PWD Support).
     - Level 2 (`text = "1*2"`): Authoritative answer terminating with `END` and statutory citation (`[INEC Reg 28]`).
     - **GSM Character Limit:** Every message must strictly stay `<= 160 characters`.
  3. **NDPA 2023 Privacy:** Hash phone numbers immediately: `hashlib.sha256(phoneNumber.encode()).hexdigest()[:12]`. Persist zero plaintext numbers.
  4. **Redis Session Caching:** 60-second TTL state cache keyed by `sessionId`.

### Member 3: Martha Onweye / Charlse Locho (Accessibility UI/UX & Web Simulator Engineer)
- **Target Files:** `frontend/src/components/PhoneSimulator.tsx`, `frontend/src/components/FormEC30PWDModal.tsx`, `frontend/src/app/page.tsx`
- **Concrete Deliverables:**
  1. **Interactive 2G Nokia Simulator:**
     - Keypad click and keyboard numpad event binding.
     - Green monochrome LCD display styled to retro 2G phone aesthetic.
     - Live USSD fast-track button (`*384*24#`) and Voice IVR button (`0800-VOTE-NG`).
  2. **Digital Form EC30PWD Modal:**
     - 5 illustrated SVG cards demonstrating: 1. Accreditation, 2. Secrecy booth, 3. Valid thumbprint, 4. Inward vertical fold, 5. Ballot box insertion.
     - Formulated specifically for deaf, hard-of-hearing, and low-literacy voters.
  3. **WCAG 2.1 AA Compliance:** Minimum 7:1 contrast ratio, high-contrast toggle, screen-reader aria labels, and zero layout shift.

### Member 4: Richard Obodo (Civic Research, Translation & Demo Lead)
- **Target Files:** `data/synthetic/voter_info_faq_multilingual.csv`, `frontend/public/audio/`, Demo Script
- **Concrete Deliverables:**
  1. **Finalize the 25-Intent Knowledge Base:**
     - Ground every single answer in verified provisions of the **Electoral Act 2026** and INEC Regulations.
     - Provide colloquial, natural native translations in `pcm_draft` (Nigerian Pidgin) and `ha` (Hausa).
     - Ensure statutory citations are appended to all entries.
  2. **Encode the 5 Mandatory Legal Safeguards:**
     - **BVAS Accreditation & 24-Hr Rerun Rule:** Sec 47(2)–(3) (Over-voting is Sec 51(1)–(2)).
     - **2:30 PM Queue Protection Right:** INEC Regulations 28 & 29 (empowered by Sec 46).
     - **Inward Vertical Fold:** INEC Voter Education Manual.
     - **PWD Accommodations & Forms:** Form EC30E PWD (Braille) & Form EC30PWD (Poster); Sec 54(1)–(2).
     - **Open Count & Form EC8A Pasting:** Sec 60(1), (2), (3), & (5).
  3. **Record 10 Native Audio Clips:** 15–20s clean .mp3 recordings for top intents stored in `frontend/public/audio/`.
  4. **Script 2-Minute Demo Video:** Walk judges through 2G USSD, Voice IVR, and Adversarial Refusal.

---

## 5. Day-by-Day Master Sprint Plan

1. **Thursday, Nov 26: Contract Lock & Statutory Synchronization**
   - Verify all statutory references against Electoral Act 2026.
   - Lock interface schemas (`/api/ussd`, `/api/query`).
   - Provision Africa's Talking sandbox and verify ngrok webhook.
2. **Friday, Nov 27: Independent Component Implementation**
   - Adeyemi benchmarks multilingual embeddings vs TF-IDF and validates 0.65 threshold.
   - Olalekan builds Redis session store and USSD state machine.
   - Martha builds Digital Form EC30PWD modal and wires phone keypad.
   - Richard records native audio clips and finalizes Pidgin/Hausa text.
3. **Saturday, Nov 28: Full End-to-End System Integration**
   - Connect web phone simulator to live FastAPI backend.
   - Test live USSD dialing (`*384*24#`) and pre-rendered IVR voice audio streams.
   - Run 15-query adversarial suite against integrated pipeline.
4. **Sunday, Nov 29: Benchmarking, Privacy Audit & Video Rehearsal**
   - Verify zero plaintext phone numbers in Redis and console logs.
   - Confirm 100% clean refusal on partisan baiting queries.
   - Rehearse 2-minute video presentation across all 4 personas.
   - Tag release `v1.0.0-prototype` on GitHub.
5. **Monday, Nov 30 (09:00 AM WAT Milestone): Sprint Freeze & Showcase**
   - Codebase frozen, live demo URL accessible, project ready for mentor evaluation!
