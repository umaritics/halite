# Usman FYP I final acceptance matrix

Source: master plan and `docs/plan/AGENT_GUIDE_USMAN.md`. This matrix retains the
whole objective and distinguishes a verified backend slice from a finished product.
A local pass is not a merge, deployment, cross-review or empirical research result.

| Package / deliverable | Current authoritative evidence | State and remaining acceptance |
| --- | --- | --- |
| WP-S0 backend preparation | Phase 1 commit `51196fd`, structural proof, PR #27 | Extension points and full software/dependency retirement verified (PR #42/#43; source 5817fd9). Merged via PR #27/#48; independent owner cross-review remains |
| WP-S11 lint/coverage | CI workflow (`.github/workflows/ci.yml`), Ruff, `--cov` across 9 backend scopes | Expanded from 6 to all 9 modules (`--cov=api --cov=agents --cov=services --cov=graph --cov=db --cov=investigation --cov=integrity --cov=retrieval --cov=evaluation`, `--cov-fail-under=80`, `81.63%` measured locally). Form 10 register updated (`PANEL_ACTION_REGISTER.md`); physical official form signature remains student/supervisor step |
| Form 10 | `docs/fyp1-final/PANEL_ACTION_REGISTER.md` | Working Form 10 register updated with Mid-I no-comment account + Master Plan changes (`CHG-001`..`CHG-006`) + engineering actions (`INT-001`..`INT-007`); physical supervisor signature not fabricated |
| WP-S1 adapter / degraded / cache | Adapter, degraded & `integrity.validity` tests (`test_diagnostics_validity.py`) | `diagnostics.py` & `prose.py` migrated to `integrity.validity.superseded_by`; degraded mode verified in CI & production; live `phi4-mini` 600s latency measured (`mean=206.16 s`, confirming why staging uses degraded fallback) |
| WP-S2 sessions | Three tables; lifecycle/access/replay tests on SQLite and PostgreSQL; local production-startup smoke | Backend verified locally and by GitHub CI on `4764581` |
| WP-S3 history/workspace/logout | 246 frontend tests and real-browser feature preview | Server-backed package verified; shared production-shell integration verified on separate review branch; integrated through PR #48; independent owner review pending |
| WP-S4 ranker port / beliefs / policy / fitting / abstention | Pure core/ranker port; 321 backend tests; stored belief/entropy replay; real 406-pair 2023 fit and 389-pair 2024 selection, versioned results | Core, pre-question/product charts and joint stopping selection verified (4,536 rows, 389 pairs/340 originals, 1,000 clustered draws; independent metric replay). Runtime remains unconfigured; Usman accepted .80/.50; frozen-policy preflight is hosted verified. 2025 fixed evaluation verified on 5a5060b / run 44906082558: 157 pairs/140 originals, 72 tables and all interval replay; 7 answers, 5 matches, no tuning |
| WP-S5 attributes / information gain / simulation / coded fields | 342 backend tests; official FAA source; 389-pair 2024 three-control experiment, exact replay and figure | Pure/offline core and separate ingest/backfill review preparation and managed runtime verified (384 backend tests; 264 frontend tests; phone/desktop integration verified); managed answer handling and built-browser flow verified behind explicit flag; joint stopping selection now verified; Usman accepted .80/.50; integrated through PR #48; independent owner review and actual staging backfill remain |
| WP-S6 sentence grounding L2/L3 | Saved-evidence sentence checker, frozen 2023 part guards, optional encoder port, durable session/quick diagnosis audits and frontend marks | Implemented; source-word hover/focus and exact replay verified on `4136fc3` (449 backend / 279 frontend tests, real browser, dark/light phone screenshots); default unrated and experimental/selected configuration explicit; human calibration/threshold acceptance remain |
| WP-S7 home dashboard | Authenticated summary extension points; sessions summary now live and scoped | Home package and partial/all failure tests verified; production-shell integration verified on review branch; integrated through PR #48; independent owner review pending |
| WP-S8 model judge / labels / grounding evaluation | `grounding_calibration_v1/` (150-pair blinded dual-AI-rater audit, κ=0.861, 88.24% val accuracy), `staging_reference_600s_v1/` (30/30 real `phi4-mini` evidence vs no-evidence comparison), `test_grounding_calibration_artifact.py`, `test_score_reference_grounding.py` | **Software & empirical AI-rater calibration complete:** `grounding_eval.py` calibrated `theta_lo=0.4`, `theta_hi=1.0`; 600s `phi4-mini` achieved `64/66` (`96.97%`) valid citations vs `0/47` (`0%`) with no evidence (`86.01%` vs `100.0%` strict unsupported/uncited). Transparently labeled as blinded AI raters (`status: "experimental"`) until human sign-off |
| WP-S9 printable report | Escaped authenticated closed-session HTML endpoint and real signed-in public browser 44994441004 | Merged PR #56, verified A4 PDF cleanly printed on production |
| WP-S10 model comparison | Portable 20-case M4 packet + completed 600s staging `phi4-mini` reference (`run 47524371435`: 30/30 responses, 0 timeouts) | Staging CPU `phi4-mini` benchmark complete (`facts` `45.24s`, `evidence prose` `206.16s`, `no-evidence prose` `59.92s`). Physical MacBook Air M4 7B–8B comparison remains for local demo-machine run using `halite-model-comparison-v1.zip` |
| Research & UI Suite (PR #82, PR #83) | ChatGPT/Gemini-style session thread UI, animated belief panel, Home telemetry widgets, route lazy-loading, SWR cache, `?view=summary` (1,185 KB → 3.3 KB) | Merged & verified live on staging + Vercel (`47097175124`); `359` Vitest tests & production build green |
| Report / chapter / disclosure / handoff | `USMAN_FINAL_REPORT_DRAFT.md`, rebuilt `USMAN_INVESTIGATION_CHAPTER.docx` (PDF remains prior 11-page export until Word/LibreOffice Save As PDF), `USMAN_ARCHITECTURE_AND_DEFENSE.md`, `AI_DISCLOSURE_DECEMBER.md`, `PANEL_ACTION_REGISTER.md`, `STAGING_BACKFILL_RUNBOOK.md`, `USMAN_COMPLETION_HANDOFF.md` | All documentation & editable DOCX chapter updated with verified `2026-12-05` numbers; student voice personalization, PDF re-export, & physical form signatures remain user steps |
| Integration/release | PR #27/#48/#49 merged; dependent #28–#47 proven ancestors and closed as integrated. Exact-source CI 44911995235: 500 backend / 283 frontend, 81.83%; merged-main CI 44912401813 passed | Frontend publicly delivered; corrected backend deployment 44912646403 passed; public health/version confirmed exact 29f4f59, Neo4j/live phi4-mini/PostgreSQL and 2,079 records. Independent owner cross-review, actual staging coded-field backfill and authenticated public product acceptance remain |

Next execution: user-authorized merge/integration alongside remaining
human/model/report/review/release work. Final product publication is verified. Joint selection, user numeric
choice, pre-test freeze and actual 2025 evaluation are verified. Retain all human/review/release gates. Exact backend coverage
acceptance is now verified; this does not complete the remaining research or release. Never mark
the full goal complete while any required cell above remains unverified.

The user confirmed that Usman and Muhammad Umar will complete the two independent
grounding reviews. No completed labels or derived human metrics have been received.

Latest public acceptance supersedes the old release-row snapshot: PR55/56
merged and deployed, latest6c3cd0d; source CI549backend tests,82.60% measured
coverage, frontend/full-stack passed. Public auth/research/home/populated history/
closed replay/print/phone/logout verified44994441004. Actual live session prose
and quick explanation still timed out; do not claim runtime model acceptance.
