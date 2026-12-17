# VoterVoice Naija — Integration Evidence (`H1c` / `H5`)

> **Branches merged into `tmp/integration` (`~/vv-work/integration` from `origin/develop` `36fc62e`):**
> `fix/hausa-pvc-markers` (`4d5edf1`), `feat/retrieval-recall` (`9e226cb`), `fix/ui-disclaimer` (`64b1c28`), `fix/backend-hardening` (`1be1cbb`). Zero merge conflicts.
>
> **Private holdout (`final_test.csv`):** **NOT YET MEASURED** (awaiting `"FINAL RUN"` instruction).

## Threshold Decision (`SIMILARITY_THRESHOLD=0.50`)
- **Decision:** Default `SIMILARITY_THRESHOLD` is **`0.50`**, chosen by Richard Obodo prior to any final test run from the leave-one-out calibration table (`calibrate_threshold.py`).
- **Reasoning:** `0.50` is the balanced operating point (`<= 5%` false-accept across `near_miss` and `unrelated`: `3.3%` overall, `0.0%` `unrelated`, `5.0%` `near_miss` — only one documented borderline near-miss `C072` at `0.5750` on adjacent result-transmission terms), with `0.0%` in-scope wrong-intent rate and `53.3%` in-scope top-1 LOO accuracy (`en` `73%`, `pcm` `73%`, `ha` `13%`).

## Numeric Claim Provenance

| Numeric Claim | Source File / Output | Command |
|---|---|---|
| `93 passed, 1 skipped` (`0` failures) | `~/vv-work/final` test run (`d771712`) | `/home/richie/vv-develop/.venv/bin/pytest -o pythonpath=/home/richie/vv-work/final /home/richie/vv-work/final/backend/tests -q -rs` |
| `0` known backend CVEs | `backend/requirements.txt` | `/home/richie/vv-develop/.venv/bin/pip-audit -r /home/richie/vv-work/integration/backend/requirements.txt` |
| `19/19` USSD/simulator contract checks pass (`<= 160` GSM-7 septets) | `check_contract.py` | `/home/richie/vv-develop/.venv/bin/python /home/richie/votervoice-eval-tools/check_contract.py --base-url http://127.0.0.1:8000 --secret throwaway-local-secret-123 --unset-url http://127.0.0.1:8001` |
| LOO `0.50`: `in_scope` top-1 `53.3%` (`en` `73%`, `pcm` `73%`, `ha` `13%`), `wrong=0.0%`, `false_fb=46.7%`, `nm_fa=5.0%`, `ur_fa=0.0%`, `fa_all=3.3%` | `~/votervoice-eval/calibration.csv` | `/home/richie/vv-develop/.venv/bin/python /home/richie/votervoice-eval-tools/calibrate_threshold.py --before-repo "" --repo /home/richie/vv-work/integration --csv /home/richie/votervoice-eval/calibration.csv` |
| Live `/api/query` (`0.50`) on `calibration.csv`: `en 29/29`, `pcm 28/28`, `ha 26/27`; `in_scope 45/45` (in-sample), `misinformation_pvc 9/9`, `near_miss 19/20`, `unrelated 10/10`, `p50=0.79ms`, `p95=1.61ms` | `~/votervoice-eval-tools/integration_050_calibration_results.csv` | `/home/richie/vv-develop/.venv/bin/python /home/richie/votervoice-eval-tools/score_eval.py /home/richie/votervoice-eval/calibration.csv --url http://127.0.0.1:8000/api/query --out /home/richie/votervoice-eval-tools/integration_050_calibration_results.csv` |
| Frontend tests: `33 passed, 0 failed` (`5` suites); `next build` exit `0` | `fix/frontend-review-items` (`55755e9`) | `node --test /tmp/vv-fe-tests/components/*.test.js` & `npm run build` (Node 20) |
| `final_test.csv` | `~/votervoice-private/final_test.csv` | **NOT YET MEASURED** |

## 1. `pytest backend/tests -q -rs` (`release/final`)
```text
SKIPPED [1] ../../vv-work/final/backend/tests/test_redis_session.py:73: Live Redis daemon not connected (running in fallback mode)
93 passed, 1 skipped, 1 warning in 7.07s
```

## 2. `score_eval.py` on `calibration.csv` (`SIMILARITY_THRESHOLD=0.50`, live `/api/query`)
```text
=== Accuracy by Language ===
  en: 29/29 (100.0%)
  ha: 26/27 (96.3%)
  pcm: 28/28 (100.0%)
=== Accuracy by Category ===
  in_scope: 45/45 (100.0%)
  misinformation_pvc: 9/9 (100.0%)
  near_miss: 19/20 (95.0%)
  unrelated: 10/10 (100.0%)
Latency ms: p50=0.79 p95=1.61
=== Wrong or Flagged Rows (1) ===
  ('C072', 'ha', 'near_miss', 'FALLBACK', 'open_count_ec8a', False, 0.575, 'FAIL')
```
*(Note: `in_scope` is 45/45 here because `query_examples.csv` contains those calibration queries; leave-one-out `53.3%` is the non-leaking estimate, and `90%` top-1 target is NOT met.)*
