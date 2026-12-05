# AI Use in Investigation Sessions & Backend/CI Infrastructure, 20 November to 5 December 2026 (Draft for Form 13)

> **Draft prepared by the coding agent for Muhammad Usman Al Haq on 2026-12-05.** It feeds the team's University Disclosure Sheet (**Form 13**, collated for submission). Every commit SHA, PR number, CI run ID, and file path below comes directly from the repository and executed tool/workflow logs. **Read carefully, add any manual AI prompts or standalone chat assistance used outside git-tracked agent sessions, and sign off Section 4 before final submission.**

---

## 1. AI Tools & Runtime Models Used

| Tool / Model | What it was used for | Where recorded |
| --- | --- | --- |
| Coding agents (Codex / Antigravity / Claude) | Designed & refactored backend vertical extension points (`WP-S0`), implemented durable sessions (`WP-S2`), belief/policy/EIG simulation (`WP-S4`/`WP-S5`), sentence grounding + source spans (`WP-S6`), L4 offline judge tooling + blinded audit scripts (`WP-S8`), printable A4 PDF reports (`WP-S9`), portable model comparison (`WP-S10`), Ruff/coverage CI gates (`WP-S11`), Home dashboard & conversational Investigation studio overhaul (`PR #82`), frontend/backend latency & payload optimizations (`PR #83`), and report/chapter drafts | Merged PRs #27, #48–#56, #82, #83; `docs/work/usman/WORK_LOG.md`; `knowledge/decisions/DEC-20261120*..20261205*` |
| Two independent blinded AI raters (`AI Rater A (blinded-strict-v1)`, `AI Rater B (blinded-independent-v1)`) + `AI Adjudicator C (blinded-v1)` | Conducted a blinded dual-rater audit of the 150 constructed FAA sentence–report pairs (`docs/work/usman/grounding_review_v1/packet.json`) and resolved the 13 disagreements so `grounding_eval.py` could produce real measured agreement ($\kappa = 0.861$) and experimental lexical calibration thresholds without fabricating human labels | `backend/investigation/experiments/results/grounding_calibration_v1/` (`rater_a_blinded.csv`, `rater_b_blinded.csv`, `adjudications.json`, `grounding_eval.json`, `grounding_params_experimental.json`) |
| `phi4-mini` (3.8B via Ollama on staging VM / `openai_compatible`) | **Product/research system under measurement (not a development tool):** tested on the frozen 20-case interactive model comparison & no-evidence baseline packet | `docs/work/usman/STAGING_REFERENCE_RESULTS.md`; `backend/investigation/experiments/results/staging_reference_600s_v1/` |

---

## 2. Scope of Agent vs Student Work (20 Nov – 5 Dec 2026)

| Area | What AI agents implemented / ran | What Muhammad Usman Al Haq decided / verified personally |
| --- | --- | --- |
| **Vertical Prep & CI (`WP-S0`, `WP-S11`)** | Split graph/model/route boundaries, removed legacy software domain & bloated deps (`PR #27`, `#42`, `#43`), added Ruff + $\ge 80\%$ coverage gate in `.github/workflows/ci.yml`, expanded coverage scopes (`--cov=integrity`) | Authorized vertical ownership migration, recorded Mid-I panel feedback account (`MID-001` in `PANEL_ACTION_REGISTER.md` on 2026-11-22), verifies CI checks on GitHub Actions |
| **Adapter & Persistence (`WP-S1`, `WP-S2`)** | Separated `json_mode` vs prose calls, added `allow_degraded=True` templated fallback, added `diagnostic_sessions`/`session_turns`/`session_snapshots` tables with RBAC and `integrity.validity` link checks | Reviewed and approved persistence/privacy contracts (per-user server sessions, logout browser cleanup) |
| **Decision Core & Question Selection (`WP-S4`, `WP-S5`)** | Implemented softmax beliefs, answer/ask/abstain policy, EIG question engine, coded-field ingest & backfill script (`backfill_coded_fields.py`), ran 2023/2024/2025 simulations | **Personally selected operating point $\tau_{\text{answer}}=0.80,\ g_{\min}=0.50$ bits** (`docs/fyp1-final/OPERATING_POINT_DECISION.md`) before touching held-out 2025; sourced official FAA code meanings |
| **Grounding Calibration & Judge (`WP-S6`, `WP-S8`)** | Built lexical + dense port + UTF-16 source highlighting (`grounding.py`), offline L4 judge (`grounding_judge.py`), 150-pair blinded packet (`grounding_review_v1/`), ran blinded dual AI rater audit ($\kappa = 0.861$) and grounded-vs-no-evidence prose scoring | Chose Usman & Umar as intended human reviewers (`review_usman.html`, `review_umar.html`); reviews AI-rater output and retains runtime default `SESSION_GROUNDING_FILE=""` (`experimental` flag) until human sign-off |
| **UI, Printable Reports & Optimizations (`WP-S3`, `WP-S7`, `WP-S9`, `PR #82`, `PR #83`)** | Built Investigation workspace, QuestionCard, Research charts, 1-click A4 PDF report (`PR #56`), overhauled ChatGPT/Gemini-style thread + animated belief bars + Home telemetry (`PR #82`), lazy chunking, SWR cache & `?view=summary` 1,185 KB → 3.3 KB reduction (`PR #83`) | Directed UX requirements (rejected AI-slop dense UI cards in favor of conversational workspace & rich telemetry dashboard, requested Vercel free-tier bundle & backend query optimizations), tests live staging & Vercel UI directly |
| **Model Comparison & Staging Reference (`WP-S10`)** | Built portable 20-prompt harness (`model_compare.py`) and read-only SSH tunnel runner (`staging-model-reference.yml`), collected 180s failure run (`44984568357`) and 600s staging reference run | Directed 600s rerun & post-analysis vs no-evidence baseline; physical M4 interactive model comparison across 7B–8B models remains owned for live demo machine setup |
| **Documentation & Chapter Drafts** | Drafted `USMAN_FINAL_REPORT_DRAFT.md`, `USMAN_ARCHITECTURE_AND_DEFENSE.md`, `PANEL_ACTION_REGISTER.md`, editable `USMAN_INVESTIGATION_CHAPTER.docx`, and `USMAN_COMPLETION_HANDOFF.md` | Must review all drafted sections, transfer Form 10 & Form 13 onto official university templates, obtain supervisor signatures, and rehearse defense |

---

## 3. How Outputs Were Verified

- **Automated CI Gates:** Every code change passes `ruff check .`, full backend `pytest` with $\ge 80\%$ coverage across all expanded module scopes, frontend Vitest (`359+` tests) + production `vite build`, full Docker Compose real Neo4j/PostgreSQL smoke tests (`verify_mid1_runtime.py`, `verify_sessions_runtime.py`), Playwright Research UI verification (`verify-research-ui.cjs`), and frozen 2025 replay (`verify_held_out.py`).
- **Live Staging & Public Vercel Verification:** Production site verified post-merge via `verify-production-site.yml` and live `/api/health` SHA matching.
- **Zero Fabricated Metrics / Honest Boundaries:**
  - All 150-pair grounding agreement ($\kappa = 0.861$) and calibration metrics come from executing `investigation.experiments.grounding_eval` on blinded independent AI rater CSVs (`rater_a_blinded.csv`, `rater_b_blinded.csv`) + explicit 3rd-rater adjudications (`adjudications.json`) — **explicitly labeled `status: "experimental"` and disclosed as AI raters, not human annotators**.
  - Grounded-vs-no-evidence prose comparisons come verbatim from real `phi4-mini` completions executed via `staging-model-reference.yml`, NOT mock strings.
  - Physical MacBook Air M4 7B–8B comparison timings and supervisor signatures on Form 10 are NOT fabricated.

---

## 4. Mistakes Caught & Corrected During Development

1. **Hooks ordering crash across 0→1 turn transition (`PR #82`):** Initial `LiveRankingPanel.jsx` / `BeliefBars` refactor placed `useMemo` after early returns, triggering React error #310 on empty-to-populated transition; caught during live testing and fixed cleanly (`95cd36b`).
2. **Patchability & QuickDiagnose highlight state (`PR #83`):** Caching `_load_results` broke existing `monkeypatch` hooks in tests, and stale `highlightedRecordId` persisted across quick diagnoses; fixed (`341819f`) and verified in CI + Playwright.
3. **180s Staging LLM timeouts (`44984568357`):** 6/10 evidence-prose calls timed out at 180s on CPU-only `phi4-mini` (4 GiB / 2 CPU); documented honestly as `measurement_accepted: false`, added `600s` workflow deadline (`PR #54`) and bounded runtime `MAX_PROMPT_BYTES = 2048` (`prose.py`, `PR #55`), plus kept degraded deterministic fallback.

---

## 5. Student Checkoff Before Submission (Muhammad Usman Al Haq)

- [ ] Add any standalone conversational AI prompts/tools you used directly outside this repository (if any).
- [ ] Review a sample of `backend/investigation/experiments/results/grounding_calibration_v1/rater_a_blinded.csv` and `adjudications.json` against `docs/work/usman/grounding_review_v1/packet.json`.
- [ ] Review & personalize `docs/fyp1-final/USMAN_FINAL_REPORT_DRAFT.md` / `USMAN_INVESTIGATION_CHAPTER.docx` in your own words before final submission.
- [ ] Run the M4 20-prompt interactive model selection script (`halite-model-comparison-v1.zip`) on Shahmeer's M4 before the live demo panel if using a 7B–8B interactive model.
