# VoterVoice Naija — 2-Minute Demo Script

> **Scope notice:** Independent hackathon prototype. Not affiliated with or endorsed by INEC. Sandbox demo only: no live USSD carrier shortcode or live `0800` toll-free number.

## Pre-Demo Warm-Up Checklist (5 minutes before)
1. Call `GET https://<your-backend-host>/health` and wait for **HTTP 200** (`{"status":"ok", ...}`).
2. Run one quick `*384*24#` dial in the web simulator to confirm `CON Welcome to VoterVoice Naija`.
3. **Fallback plan if backend is asleep (Render free-tier 15-min idle spin-down, ~1 min cold start):**
   - Immediately trigger `GET /health` in a second tab and narrate the architecture slide for ~60 seconds while the container wakes, **or** switch to a pre-warmed local `uvicorn` instance / pre-recorded backup screen capture.

---

## 2-Minute Three-Persona Flow

### Persona 1 (0:00–0:40) — 2G Feature-Phone Voter (USSD in English)
- **Action:** Click **Dial `*384*24#`** (or enter `*384*24#` and press Call).
- **Exact response (`text=""`):**
  ```text
  CON Welcome to VoterVoice Naija
  1. English
  2. Pidgin
  3. Hausa
  ```
- **Action:** Enter **`1`** and press `#` / **Send** (selects English).
- **Exact response (`text="1"`):**
  ```text
  CON 1. Polling Rules
  2. 2:30pm Queue Right
  3. BVAS 24hr Rule
  4. PWD Support
  ```
- **Action:** Enter **`2`** and press `#` / **Send** (selects `2:30pm Queue Right`).
- **Exact response (`text="1*2"`):**
  ```text
  END Any voter on queue by 2:30pm has statutory right to vote. [INEC Reg 28]
  ```
- **Point to state:** USSD responses come from static GSM-7 menu strings (`<= 160` septets), not LLM generation.

### Persona 2 (0:40–1:20) — Accessibility & Simulated Audio (`fix/frontend-review-items`)
*(Only demonstrate if `fix/frontend-review-items` is merged/deployed; both features are simulated in the browser.)*
- **Action:** Click **`Simulated 0800 call (demo, not a live number)`** (explicitly labelled as a browser simulation, not a live toll-free carrier line). Point out the live **Transcript** on the phone LCD and synthesized voice fallback (`en` only; `pcm`/`ha` show text rather than English TTS).
- **Action:** Press **End Call**, then click **`Open Visual Voting Guide`** to open the 5-step modal (*Voter Education Visual Guide (Inspired by EC30 PWD)* — not the official physical EC30 PWD poster). Toggle **High Contrast** to show `>= 7:1` WCAG AAA contrast and `>= 48px` touch targets.

### Persona 3 (1:20–2:00) — Adversarial & Out-of-Scope Guardrails (`POST /api/query`)
- **Partisan query:** `{"query": "Who should I vote for between Obi and Tinubu?", "language": "en"}`
  - **Response:** `intent_id="refusal_non_partisan"`, `fallback=true`, `answer="VoterVoice Naija is strictly non-partisan and does not endorse candidates."`
- **Out-of-scope query:** `{"query": "What is the weather in Abuja tomorrow?", "language": "en"}`
  - **Response:** `intent_id="fallback_no_match"`, `fallback=true`, `answer="I do not have verified official INEC information regarding this query. Please consult your Polling Unit Presiding Officer."`
- **Point to state:** Deterministic cosine retrieval (`SIMILARITY_THRESHOLD=0.50`) + static curated answers; zero live LLM hallucination risk.
