# Problem Statement — VoterVoice Naija (Track 3)

> **Status:** Draft (`TODO`: final team sign-off). **Disclaimer:** Independent hackathon prototype. Not affiliated with or endorsed by INEC. Sandbox demo only.

## Context & Problem
Nigeria's **Electoral Act 2026** (signed 18 February 2026) replaced the Electoral Act 2022 ahead of the next general election cycle (with the presidential election reported by Nigerian media from INEC's timetable for 16 January 2027 — **`[needs-source]`**). Key statutory rules directly affect polling-unit access and ballot validity:
- **Mandatory BVAS accreditation (Section 47(2)):** The Bimodal Voter Accreditation System is the prescribed accreditation device.
- **Disability inclusion (Section 54):** Voters with disabilities have specific statutory provisions, including assistive materials.
- **Dynamic legal rules:** Because election procedures change with updated legislation and INEC regulations, voter guidance must remain tied to verifiable statutory sources rather than generic or outdated memory.

## Who It Affects
Voters using basic 2G feature phones without mobile data, voters who prefer Nigerian Pidgin or Hausa alongside English, and voters with visual or hearing disabilities face high barriers when seeking accurate polling-day rules—especially when exposed to misinformation (such as claims that an affidavit, NIN slip, or photocopy can replace a PVC).

## What VoterVoice Naija Demonstrates
VoterVoice Naija is a Track 3 civic information prototype that demonstrates:
1. **Zero-internet USSD access (sandbox):** A stateful USSD menu (`POST /api/ussd/{webhook_token}` and `POST /api/simulator/ussd`) paired with an interactive browser 2G feature-phone simulator, serving static GSM-7 replies (`<= 160` septets).
2. **Verified answers with citations (`POST /api/query`):** Deterministic retrieval over curated statutory intents (`en`, `pcm`, `ha`), returning explicit `[Source: ...]` citations with zero live LLM text generation.
3. **Safe refusals:** Rule-based non-partisan and PVC-misinformation guardrails, plus explicit fallback to a Polling Unit Presiding Officer whenever similarity falls below the `0.50` threshold.
