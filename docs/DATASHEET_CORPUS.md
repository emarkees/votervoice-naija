# Datasheet: VoterVoice Naija Corpus & Query Examples (DRAFT)

> **Status:** Draft with `TODO` markers. Tooling and documentation were drafted with AI assistance and human-reviewed.

1. **Motivation:** Created by Team Zeniva for the #AI4Elections Hackathon 2026 (Track 3) to ground multilingual voter-information retrieval (`backend/data/voter_info_faq_multilingual.csv` and `backend/data/query_examples.csv`) without live LLM generation.
2. **Composition:**
   - `backend/data/voter_info_faq_multilingual.csv`: 20 rows (`faq_id`, `topic`, `en`, `pcm_draft`, `ha`, `yo`, `ig`, `answer_en`). `answer_en` is empty in all 20 rows; 5 rows (`FAQ-006`, `009`, `010`, `011`, `018`) are mapped into `_FAQ_INTENT_MAP` for matching.
   - `backend/data/query_examples.csv`: 54 rows (`intent_id`, `language`, `text`, `source`, `review_status`), derived from the `in_scope` (45) and `misinformation_pvc` (9) rows of author-written `calibration.csv`, all marked `review_status="unreviewed_query_example"`. Used for cosine matching only; never returned in `answer`.
   - `VERIFIED_INTENTS` (`backend/main.py`): 6 static intent records (`en`, `pcm`, `ha`).
   - **Personal/sensitive data:** None (100% synthetic/author-written).
3. **Collection process:** Author-written by Team Zeniva (`TODO`: record exact dates and native-reviewer sign-offs).
4. **Preprocessing:** UTF-8 CSVs; at query/index time, `normalize_text` folds accents and Hausa hooked letters (`ɓ/ɗ/ƙ/ƴ`) to ASCII, lowercases, strips punctuation, and collapses whitespace.
5. **Uses:** Intended for matching voter questions to 6 curated intents (`en`, `pcm`, `ha`). Must **not** be used to train generative models, declare results, or serve unreviewed `yo`/`ig` answers.
6. **Distribution:** MIT-licensed repository (`TODO`: confirm dataset licence header).
7. **Maintenance:** Maintained by Team Zeniva (`TODO`: add maintainer contact). Errors reported via GitHub issues.
8. **Known limitations and biases:** Small sample size (54 query examples across 6 intents); `pcm` and `ha` are pending native review; `yo` and `ig` have question rows only and are not served; `calibration.csv` is author-written and evaluated leave-one-out (`final_test.csv` is `NOT YET MEASURED`).
