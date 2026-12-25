# Methodology — VoterVoice Naija (DRAFT)

> **Status:** Draft (`TODO`: final team sign-off). Tooling and documentation were drafted with AI assistance and human-reviewed.

## 1. Data
- **Statutory & regulatory ground truth:** Six curated intents (`VERIFIED_INTENTS` in `backend/main.py`) grounded in Electoral Act 2026 Sections 47(2)–(3), 54, 60 and INEC Regulations 2026 Reg 28 (`TODO`: final legal sign-off in `approved_intents.csv`, and native review for `pcm` and `ha`).
- **Curated FAQ & matching examples:** `backend/data/voter_info_faq_multilingual.csv` (20 multilingual question rows; 5 mapped for matching) and `backend/data/query_examples.csv` (54 author-written matching-only examples, `review_status="unreviewed_query_example"`, never returned in `answer`).
- **Evaluation datasets:** 84 author-written queries in `calibration.csv` (`en`, `pcm`, `ha` across `in_scope`, `misinformation_pvc`, `near_miss`, `unrelated`) and a held-out private evaluation set (`final_test.csv`, `NOT YET MEASURED`).

## 2. Retrieval & Guardrail Approach
- **No generative model:** Zero live LLM calls; all served answers are static curated strings with enforced `[Source: <citation>]` suffixes.
- **Deterministic normalisation (`normalize_text`):** Folds accents and Hausa hooked letters (`ɓ/ɗ/ƙ/ƴ`) to ASCII, lowercases, normalises `2:30`/`2.30` to `230pm`, strips punctuation, and collapses whitespace identically for queries and references.
- **Sparse scoring (`sparse_token_char4_cosine`):** Combines token weights (`0.2` for generic domain terms, `1.0` otherwise) with character 4-grams (`0.35`), taking peak cosine similarity per intent (`retrieve_verified_intents`).
- **Threshold (`0.50`):** Chosen from leave-one-out calibration (`SIMILARITY_THRESHOLD=0.50`). Queries below `0.50` return `fallback_no_match`.
- **Rule-based guardrails:** `is_partisan_query` (`refusal_non_partisan`) and `is_pvc_misinformation_query` (`pvc_mandatory_debunk`) run before retrieval.
- **USSD channel:** Serves static GSM-7 menu strings (`<= 160` septets) with cumulative `text` path replay and 60s Redis TTL.

## 3. Evaluation
Numbers below come strictly from [docs/EVIDENCE.md](EVIDENCE.md):
- **Leave-one-out on 84 author-written queries (`calibration.csv`, threshold `0.50`):**
  - `in_scope` (`n=45`): top-1 **`53.3%`** (`en` `73%`, `pcm` `73%`, `ha` `13%`), wrong-intent **`0.0%`**, false-fallback **`46.7%`**.
  - `near_miss` (`n=20`): **`5.0%`** false-accept (1 borderline row `C072`, score `0.5750`); `unrelated` (`n=10`): **`0.0%`** false-accept.
- **Live `/api/query` (`0.50`, `calibration.csv`):** `en 29/29`, `pcm 28/28`, `ha 26/27`; `p50=0.79ms`, `p95=1.61ms` (note: `in_scope` `45/45` is in-sample due to `query_examples.csv`; LOO `53.3%` is the non-leaking estimate).
- **Held-out set (`final_test.csv`):** `NOT YET MEASURED`.
- **Automated suite:** `93 passed, 1 skipped` (live Redis skipped); `19/19` USSD/simulator contract checks pass; `pip-audit` reports `0` known backend CVEs.

## 4. Limitations & Ethics
- **90% top-1 target NOT met:** Hausa recall (`13%` LOO at `0.50`) and paraphrase coverage remain limited; `yo` and `ig` are planned only and not served.
- **Ethics & privacy:** Strictly non-partisan; caller MSISDNs hashed via `hash_phone` (HMAC-SHA256 when `PHONE_HASH_SALT` set); no audio retention; sandbox demo only.
- **Related documents:** [Model Card](MODEL_CARD.md) | [Safety & Limitations](SAFETY_AND_LIMITATIONS.md) | [Corpus Datasheet](DATASHEET_CORPUS.md).
