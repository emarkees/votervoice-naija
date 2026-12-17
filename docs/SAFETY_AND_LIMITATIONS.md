# Safety, Privacy and Limitations Statement (DRAFT)

> **Status:** Draft with `TODO` markers. Tooling and documentation were drafted with AI assistance and human-reviewed.

## 1. Compliance with hackathon rules
- [x] No live/institutional electoral system accessed or tested (sandbox demo only)
- [x] Only synthetic, public, or author-written data used
- [x] Nonpartisan; no persuasion or microtargeting (`is_partisan_query` guardrail)
- [x] Human oversight for consequential decisions (static curated answers; no live LLM)

## 2. Risk register
| Risk | Who could be harmed | Likelihood | Impact | Mitigation | Residual |
|---|---|---|---|---|---|
| False positive (wrong/near-miss intent returned) | Voters | Low | Medium | Hard similarity cutoff (`SIMILARITY_THRESHOLD=0.50`), no LLM generation, explicit fallback | `5%` `near_miss` FA at `0.50` (`C072`, `0%` `unrelated` FA) |
| False negative (in-scope query falls back) | Hausa & paraphrase voters | High (`46.7%` at `0.50`, `80%` at `0.65`) | Low–Medium | Explicit fallback directs voter to Presiding Officer; USSD static menus remain unaffected | High on `ha` until paraphrase/native expansion |
| Bias against language/group | Hausa, Yoruba, Igbo speakers | High | Medium | Tiered disclosure (`docs/LANGUAGE_SUPPORT.md`); `yo`/`ig` disabled; `pcm`/`ha` audio gated on native review | `yo`/`ig` unserved |
| Privacy breach / re-identification | Callers | Low | High | `hash_phone()` (HMAC-SHA256 with `PHONE_HASH_SALT`), `NDPA2023LogFilter`, 60s Redis TTL, no audio retention | Unsalted SHA-256 if `PHONE_HASH_SALT` unset |
| Misuse / edge log exposure | Demo operators | Low | Medium | `WEBHOOK_SECRET` rejected in query string; path secret rotated after demos | Edge logs may record path token during demo |
| Adversarial manipulation (partisan / PVC misinfo) | Voters | Medium | High | Regex partisan refusal + PVC-misinfo interception prior to retrieval | Uncovered Hausa/slang variants |
| Over-reliance by users | Voters | Medium | Medium | Footer & modal disclaimers; explicit non-affiliation with INEC | User perception |

## 3. Privacy and data protection
- **Personal data collected:** Caller MSISDN (`phoneNumber` / `callerNumber`) is received on USSD/IVR webhooks and hashed immediately (`hash_phone`, 12-hex digest) before logging or Redis storage.
- **Retention & safeguards:** Ephemeral Redis session TTL is `60` seconds; no database disk persistence; no audio is recorded or retained; synthetic `+2348000000000` is used in web simulator and tests.

## 4. Known limitations
- **90% top-1 target NOT met:** Leave-one-out calibration on author-written `calibration.csv` achieved `53.3%` in-scope top-1 at the chosen `0.50` threshold (`20.0%` at `0.65`). `final_test.csv` is `NOT YET MEASURED`.
- **USSD vs `/api/query`:** USSD answers come from static GSM-7 menu strings (`<= 160` septets), not cosine retrieval.
- **Sandbox only:** No live INEC integration, no live `*384*24#` carrier shortcode, and no live `0800` toll-free carrier line.
- **Hosting:** Render free-tier web service sleeps after 15 minutes of inactivity; free Key Value is ephemeral.
- **Frontend dependency advisories (`next@14.2.4`):** `npm audit --omit=dev` reports advisories on `next@14.2.4` (including Middleware Auth Bypass `GHSA-f82v-jwr5-mffw`, Image Optimization AVIF/SVG RCE `GHSA-2xp9-vwfh-vxw4` / `GHSA-2464-fhr4-w9xw`, Server Actions DoS/SSRF, and transitive `postcss` advisories). Code inspection (`git grep`) confirms this prototype does not use `middleware.ts`, `next/image` `remotePatterns`, Server Actions (`"use server"`), `rewrites`, or `beforeInteractive`, and renders as a static client app (`Route /`). Upgrading to `next@14.2.35` is tracked as a post-hackathon maintenance item (`npm install` workspace upgrade stalled locally).

## 5. Conditions for further testing
- `TODO`: Legal wording sign-off in `approved_intents.csv` against the gazetted Electoral Act 2026.
- `TODO`: Native speaker review for Nigerian Pidgin (`pcm`) and Hausa (`ha`) answers and audio scripts.
- `TODO`: Independent security review, larger real-user evaluation sample, and official INEC/partner sign-off.

## 6. Statement
"This prototype is not approved for operational electoral deployment." Signed: `TODO` (Team Zeniva representative), `TODO` (Date).
