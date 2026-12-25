# VoterVoice Naija — Language Support Matrix

This document records the verified language support status across the VoterVoice Naija backend (`backend/main.py`) and FAQ dataset (`backend/data/voter_info_faq_multilingual.csv`).

## Language Support Table

| Language | Code | Tier | USSD Menu (`TOPIC_MENUS` / `USSD_RESPONSES`) | `/api/query` Retrieval & Answer | Answer Text Status | Audio (`0800` / Simulator) | Native Reviewer |
| --- | --- | --- | --- | --- | --- | --- | --- |
| English | `en` | Tier 1 | Supported (`1.*`, GSM-7 `<= 160` septets) | Supported (default) | Verified in `VERIFIED_INTENTS` (`TODO`: legal sign-off in `approved_intents.csv`) | Browser synthesized-voice fallback (`en`); MP3 assets pending | TODO (`UNVERIFIED`) |
| Nigerian Pidgin | `pcm` | Tier 1 | Supported (`2.*`, GSM-7 `<= 160` septets) | Supported (`language="pcm"`) | Draft in `VERIFIED_INTENTS` & fallback (`TODO`: native review) | No MP3 assets yet; transcript shown (no English TTS) | TODO (`UNVERIFIED`) |
| Hausa | `ha` | Tier 1 | Supported (`3.*`, GSM-7 `<= 160` septets) | Supported (`language="ha"`) | Draft in `VERIFIED_INTENTS` & fallback (`TODO`: native review) | No MP3 assets yet; transcript shown (no English TTS) | TODO (`UNVERIFIED`) |
| Yoruba | `yo` | Planned | Not supported | Not served (falls back to `"en"` in `query_knowledge_base`) | Question column seeded in `voter_info_faq_multilingual.csv` (`answer_en` empty; no `VERIFIED_INTENTS` answers) | Not supported | TODO (`UNVERIFIED`) |
| Igbo | `ig` | Planned | Not supported | Not served (falls back to `"en"` in `query_knowledge_base`) | Question column seeded in `voter_info_faq_multilingual.csv` (`answer_en` empty; no `VERIFIED_INTENTS` answers) | Not supported | TODO (`UNVERIFIED`) |

## Notes
- Unknown or unsupported `language` values sent to `POST /api/query` normalize to `"en"` in `backend/main.py`.
- USSD responses are served from static GSM-7 menu strings in `backend/main.py`, not from cosine retrieval.
- Yoruba (`yo`) and Igbo (`ig`) are **planned** only and are not active in USSD menus, `/api/query` answers, or audio playback.
