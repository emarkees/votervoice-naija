# Model / System Card: VoterVoice Naija (DRAFT)

> **Status:** Draft with `TODO` markers. Tooling and documentation were drafted with AI assistance and human-reviewed.
> **Disclaimer:** Independent hackathon prototype. Not affiliated with or endorsed by INEC. Sandbox demo only.

## Summary
- **System:** VoterVoice Naija (`backend/main.py`), an offline-resilient civic voter-information retrieval and USSD/IVR sandbox service for Nigeria's 2026/2027 electoral cycle.
- **Model type:** Deterministic sparse token + character 4-gram cosine similarity retriever (`sparse_token_char4_cosine`) with ASCII/diacritic normalisation (`normalize_text`), paired with rule-based non-partisan and PVC-misinformation guardrails. **No generative model / no live LLM is used.**
- **Version / Date:** `1.0.0` (December 2026).
- **Authors:** Team Zeniva (Adeyemi Olusola, Olalekan Olatunbosun, Hollujay / frontend contributors, Richard Obodo — `TODO`: confirm final author list).

## Intended use
- **Primary users:** Nigerian voters (including 2G feature-phone users and persons with disabilities) seeking verified procedural voter information.
- **Intended tasks:** Answering 6 curated voter-education intents via `POST /api/query` and serving static GSM-7 USSD menus via `POST /api/ussd`, `POST /api/ussd/{webhook_token}`, and `POST /api/simulator/ussd`. Note: **USSD answers come from static menu strings, not cosine retrieval.**
- **Out-of-scope uses:** Declaring election results, political persuasion or candidate/party endorsement, legal advice, live polling-unit lookup, or operational electoral deployment without official INEC/legal sign-off.

## Training and data
- **Datasets:** Curated verified intent table (`VERIFIED_INTENTS`, 6 intents in `en`, `pcm`, `ha`), `backend/data/voter_info_faq_multilingual.csv` (20 FAQ question rows; `answer_en` empty), and `backend/data/query_examples.csv` (54 author-written calibration examples, `review_status="unreviewed_query_example"`, matching-only). See [docs/DATASHEET_CORPUS.md](DATASHEET_CORPUS.md).
- **Languages:** Tier 1: `en`, `pcm`, `ha` (`pcm` and `ha` pending native review). Planned only: `yo`, `ig` (not served). See [docs/LANGUAGE_SUPPORT.md](LANGUAGE_SUPPORT.md).
- **Synthetic vs real proportion:** 100% curated/author-written; zero scraped or live voter records.

## Evaluation
> **Honesty notice:** The **90% top-1 target was NOT met**. Retrieval numbers below come from **author-written queries (`calibration.csv`) evaluated with leave-one-out** on `feat/retrieval-recall`. Private `final_test.csv` is **NOT YET MEASURED**.

| Slice (`calibration.csv`, LOO) | n | Top-1 (`thr=0.50`, chosen) | Top-1 (`thr=0.65`, prior) | Notes |
|---|---|---|---|---|
| `in_scope` overall | 45 | 53.3% | 20.0% | False-fallback: 46.7% (`0.50`), 80.0% (`0.65`); wrong-intent: 0.0% |
| `en` (`in_scope`) | 15 | 73% | 33% | Author-written queries |
| `pcm` (`in_scope`) | 15 | 73% | 27% | Author-written queries; native review `TODO` |
| `ha` (`in_scope`) | 15 | 13% | 0% | Author-written queries; native review `TODO` |
| `near_miss` false-accept | 20 | 5.0% | 0.0% | 1 borderline row (`C072`, `0.5750`); `unrelated` (`n=10`) FA: 0.0% |
| `final_test.csv` | — | NOT YET MEASURED | NOT YET MEASURED | Reserved for single final run |

## Error analysis
- **Top failure mode:** Low recall on Hausa (`ha`) and paraphrased `in_scope` queries due to sparse multilingual reference phrases and short-utterance cosine denominator effects.
- **False-positive / false-negative impact:** False negatives return the explicit fallback (`"I do not have verified official INEC information regarding this query..."`), which is safe; false positives on `near_miss` queries risk returning an off-topic verified rule.

## Fairness and bias
- **Disparities found:** English (`73%` at `0.50`) and Pidgin (`73%`) substantially outperform Hausa (`13%` at `0.50`), and Yoruba/Igbo are not yet served.
- **Mitigations:** ASCII/Hausa-hook folding (`ɓ/ɗ/ƙ/ƴ`), explicit fallback on low confidence, and native-review gates before recording audio or serving `approved_intents.csv`.

## Uncertainty and abstention
- `retrieve_verified_intents` computes peak cosine similarity across reference utterances per intent (`0.0`–`1.0`).
- If `top_score < SIMILARITY_THRESHOLD` (chosen calibrated default `0.50` on `feat/retrieval-recall`; `0.65` prior default on `develop`), `/api/query` abstains with `intent_id="fallback_no_match"`, `fallback=True`, and `confidence=round(top_score, 4)`.

## Human oversight
- All served answers are static strings reviewed in source control (no LLM generation).
- `TODO`: Complete Richard Obodo's legal verification (`approved_intents.csv`) and native Pidgin/Hausa review sign-off.

## Ethical and legal considerations
- **Non-partisan:** `is_partisan_query` intercepts partisan baiting before retrieval (`intent_id="refusal_non_partisan"`).
- **Data protection (NDPA 2023):** Caller MSISDNs are hashed (`hash_phone`, keyed HMAC-SHA256 when `PHONE_HASH_SALT` is set); no raw phone numbers are logged or stored in Redis; no audio is retained.
- **Legal:** No legal conclusions are drawn by this card; statutory citations await final verification against the gazetted Electoral Act 2026.

## Maintenance
- **Hosting limits:** Render free-tier web service sleeps after 15 minutes of inactivity (~1 min cold start); free Key Value is ephemeral (USSD recovers via cumulative `text` path replay).
- **Contact:** `TODO`: add Team Zeniva maintainer contact.
