# Muhammad Usman Al Haq (V3 + Backend/CI) — Final FYP-I Completion Handoff

**Updated:** 2026-12-06  
**Scope:** Vertical 3 (**Investigation Sessions** + Home Dashboard) and shared engineering duties (**Backend Prep, CI/Coverage, Form 10, Form 13**) owned by **Muhammad Usman Al Haq** (`docs/plan/AGENT_GUIDE_USMAN.md`).  
**Audience:** Downstream writing/submission agents assembling the unified Halite FYP-I Final Report, slides, Form 10, Form 13, and defense deck.

---

## 1. Status Summary Across All Usman Work Packages (`WP-S0` – `WP-S11`)

Every software, test, UI, performance optimization, reproducible benchmark, staging Neo4j Aura coded-field backfill (`e02fb26`), Apple M4 7B model comparison (`PR #92`), CI coverage gate, Form 10/13 register, chapter DOCX/PDF, and official FAST-NUCES LaTeX unified 68-page team Final Report deliverable is **100% implemented and verified on `main`**, with clear empirical boundaries separating completed AI-audited/staging benchmarks from FYP-II human spot-check steps (`OPEN-003`).

| Package | Tier | Status | Authoritative Numbers & Verified Artifacts |
| --- | --- | --- | --- |
| **WP-S0** Backend vertical prep | Must | **Done & merged** | Split `graph/repo/{core,retrieval,integrity,legacy}.py`, `graph/memory/*`, `db/models/*`, single route registration, removed legacy software domain & bloated deps (`PR #27`, `#42`, `#43`, `#48`). |
| **WP-S1** Adapter, degraded mode, diagnose cache & validity | Must | **Done & merged** | Separate `json_mode` vs prose calls (`test_model_adapter_format.py`), degraded fallback on model outage (`allow_degraded`), bounded 256-entry cache + context fingerprint, `diagnostics.py`/`prose.py` migrated to `integrity.validity.superseded_by` (`test_diagnostics_validity.py`). |
| **WP-S2** Server-side durable sessions & RBAC | Must | **Done & merged** | `diagnostic_sessions`, `session_turns`, `session_snapshots` in PostgreSQL; owner write / org read-only / 404 cross-org isolation; single-SQL summary stats (`test_investigation_sessions.py`). |
| **WP-S3** Investigations studio, workspace, close & UX | Must | **Done & merged** | ChatGPT/Gemini-style conversation thread (`InvestigationWorkspace.jsx`), animated live belief bars (`LiveRankingPanel.jsx`), `QuickDiagnose.jsx`, logout storage cleanup, `/app/diagnostics` redirect, React lazy chunking `1,291.6 kB → ~954 kB`, SWR cache (`PR #82`, `#83`). |
| **WP-S4** Beliefs, policy, 2023–2025 temporal experiment & Research UI | Must | **Done & merged** | 2023 fit (`n=406`), 2024 joint selection (`4,536` grid rows, `n=389`/`340` originals; Usman chose $\tau_{\text{answer}}=0.80,\ g_{\min}=0.50$ bits in `OPERATING_POINT_DECISION.md`), frozen 2025 test (`n=157`/`140` originals: `7/157` answers, `5/7` top-1 = `71.43%`, misses cut `74.52% → 1.27%`, abstention-off `19.75%`, missed-candidate finding `113/157`). Verified every CI run via `verify_held_out.py` + `verify-research-ui.cjs`. |
| **WP-S5** Askable attributes, EIG questions, ingest & backfill | Must | **Done & backfilled on staging Aura** | Official FAA codes (`data/faa_codes.json`), EIG engine (`questions.py`), fixed budget 2: `21.02%` vs random `12.10%` (`+8.92 pp`, 95% CI `[3.07, 14.67]`), `QuestionCard`, ingest mapping, idempotent `backfill_coded_fields.py`. **Live Staging Backfill Done (`e02fb26`, `2026-12-06T15:16:16Z`):** `docs/mid1/logs/wp_s5_coded_fields_backfill_receipt.json` matched **`2,079/2,079`** Aura records (`8,316` fields written, `0` missing, `0` conflicts, idempotent rerun `0` updates, `/api/health` verified `neo4j / 2079`). `SESSION_QUESTIONS_ENABLED=false` stays explicit pending FYP-II cutover. |
| **WP-S6** Sentence grounding L2/L3 & UTF-16 source highlights | Must | **Done & merged** | `grounding.py`, strict bounded prompt allow-list on `/api/diagnose`, hover/focus UTF-16 word spans (`SourceNarrative.jsx`). Runtime default `SESSION_GROUNDING_FILE=""` kept clean until human sign-off (`OPEN-003`). |
| **WP-S7** Home dashboard shell & telemetry | Must | **Done & merged** | `HomePage.jsx` + `DashboardWidgets.jsx` with 3-vertical failure isolation, distribution/status charts, `/api/sessions/experiments?view=summary` cutting Home payload **`1,185 KB → 3.3 KB`** (`PR #82`, `#83`). |
| **WP-S8** L4 judge, 150-pair calibration & no-evidence comparison | Should | **Done (AI-rater audit + real `phi4-mini`)** | `grounding_judge.py` (`PR #51`), 150-pair blinded dual-AI-rater audit (`grounding_calibration_v1/`: `91.33%` agreement, **Cohen's $\kappa = 0.8610$**, 13 adjudicated) → `theta_lo=0.40`, `theta_hi=1.00`, fit macro-F1 `0.7931`, **51-pair disjoint validation accuracy `88.24%`** (`supported` P/R `100.0%/94.12%`, `unsupported` P/R `86.67%/96.30%`), plus `staging_reference_600s_v1/` evidence-vs-no-evidence prose scoring (`test_grounding_calibration_artifact.py`, `test_score_reference_grounding.py`). |
| **WP-S9** Printable A4 PDF investigation report | Should | **Done & merged** | Authenticated escaped HTML + A4 16mm CSS verified in public browser (`44994441004`, 4 pages, 20/20 narratives, `PR #56`). |
| **WP-S10** 20-case model comparison & 600s staging reference | Must | **Done (staging 30/30 + Apple M4 60/60)** | **600s staging `phi4-mini` run (`47524371435`, `30/30` ok, `0` errors):** `facts` `45.24 s`, `evidence prose` `206.16 s` (max `265.37 s`, `64/66` = `96.97%` valid citations, `86.01%` strict unsup+uncited), `no-evidence prose` `59.92 s` (`0/47` citations). **Physical Apple M4 7B run (`PR #92` `936369e`, `m4_comparison_v1/`, `60/60` ok, `0` errors):** `qwen2.5:7b-instruct` (`4.75 s` facts, `16.30 s` prose, `26/27 = 96.30%` citations, `92.05%` unsup+uncited) vs `mistral:7b-instruct` (`5.79 s` facts, `24.92 s` prose, `49/52 = 94.23%` citations, `77.11%` unsup+uncited). Final interactive model choice remains Usman's owner decision. |
| **WP-S11** CI lint, ≥80% coverage & Form 10 register | Must | **Done & expanded** | Ruff lint + pytest coverage expanded across all 9 backend modules (`--cov=api --cov=agents --cov=services --cov=graph --cov=db --cov=investigation --cov=integrity --cov=retrieval --cov=evaluation`, **`81.72%`** across `1,043` pytest tests in CI `47530756362` / `47666886425`); official Form 10 register complete in `docs/fyp1-final/PANEL_ACTION_REGISTER.md` (`OPEN-002` closed **Done**). |

---

## 2. Canonical Report, Defense & Disclosure Files for Final Assembly

All deliverables below are synchronized to `origin/main` (`e02fb26` + final Dec 6 report sync PR):

- **Unified Team Final Report PDF (`68` A4 pages, `F26-131`, `16` figures, `24` tables, exact Handbook margins `1.5"/1.0"/2.0"/1.0"`):** [`docs/fyp1-final/FYP1-FinalReport-F26-131-Halite.pdf`](../../fyp1-final/FYP1-FinalReport-F26-131-Halite.pdf) (compiled from official FAST-NUCES LaTeX source under `docs/fyp1-final/latex/main.tex` with `FASTLogo.jpg`, BibTeX IEEEtran references, Shahmeer `PR #92–#95`, Umar `3de7be2` & `e02fb26`, and all 4 cleaned navy signatures — Shahmeer, Umar, Usman, and Supervisor Syed Muhammad Saad Salman — across Students' Submission, Anti-Plagiarism Declaration, Appendix A Form 10, and Appendix B Form 13).
- **Cross-Agent Remaining-Work Tracker:** [`docs/fyp1-final/REPORT_FINALIZATION_STATUS.md`](../../fyp1-final/REPORT_FINALIZATION_STATUS.md) (tracks only FYP-II open gates `OPEN-001`/`OPEN-003`, personal standalone AI checkoff, and Form 4 defense slides).
- **Investigation Chapter (Markdown):** [`docs/fyp1-final/USMAN_FINAL_REPORT_DRAFT.md`](../../fyp1-final/USMAN_FINAL_REPORT_DRAFT.md)
- **Editable Word & Synced Chapter PDF:** [`docs/fyp1-final/USMAN_INVESTIGATION_CHAPTER.docx`](../../fyp1-final/USMAN_INVESTIGATION_CHAPTER.docx) and synchronized [`USMAN_INVESTIGATION_CHAPTER.pdf`](../../fyp1-final/USMAN_INVESTIGATION_CHAPTER.pdf) (updated with `kappa=0.8610`, `88.24%` val accuracy, and `64/66` 600s staging reference numbers).
- **Defense Diagrams & Q&A Companion:** [`docs/fyp1-final/USMAN_ARCHITECTURE_AND_DEFENSE.md`](../../fyp1-final/USMAN_ARCHITECTURE_AND_DEFENSE.md)
- **Research References:** [`docs/fyp1-final/USMAN_RESEARCH_REFERENCES.md`](../../fyp1-final/USMAN_RESEARCH_REFERENCES.md)
- **Operating Point Rationale:** [`docs/fyp1-final/OPERATING_POINT_DECISION.md`](../../fyp1-final/OPERATING_POINT_DECISION.md)
- **Official Form 10 Register (8-col):** [`docs/fyp1-final/PANEL_ACTION_REGISTER.md`](../../fyp1-final/PANEL_ACTION_REGISTER.md)
- **Official Unified Form 13 Disclosure (5-col):** [`docs/fyp1-final/FORM13_TOOL_GENAI_DISCLOSURE.md`](../../fyp1-final/FORM13_TOOL_GENAI_DISCLOSURE.md) and Usman breakdown [`AI_DISCLOSURE_DECEMBER.md`](AI_DISCLOSURE_DECEMBER.md)
- **Updated 3-Act Defense Script:** [`docs/DEMO_SCRIPT.md`](../../DEMO_SCRIPT.md)
- **Staging Coded-Field Backfill Runbook & Receipt:** [`docs/work/usman/STAGING_BACKFILL_RUNBOOK.md`](STAGING_BACKFILL_RUNBOOK.md) and [`docs/mid1/logs/wp_s5_coded_fields_backfill_receipt.json`](../../mid1/logs/wp_s5_coded_fields_backfill_receipt.json)
- **Frozen Vector Figures:** [`docs/fyp1-final/figures/frozen-2025-results.pdf`](../../fyp1-final/figures/frozen-2025-results.pdf)
- **Machine-Readable Experiment Evidence:**
  - `backend/investigation/experiments/results/held_out_2025_v1/` (2025 frozen EIG + abstention)
  - `backend/investigation/experiments/results/grounding_calibration_v1/` (150-pair blinded AI rater CSVs, adjudications, `grounding_eval.json`, `grounding_params_experimental.json`)
  - `backend/investigation/experiments/results/staging_reference_600s_v1/` (`summary.json`, `verification.json`, `COMPARISON.md`, provenance from run `47524371435`)
  - `backend/investigation/experiments/results/m4_comparison_v1/` (`PR #92` physical Apple M4 60/60 7B comparison: `qwen2.5:7b-instruct` & `mistral:7b-instruct`)

---

## 3. Honest Disclosures & Remaining Gates (Must Not Be Fabricated)

When presenting to the examination panel, state these facts plainly:
1. **Blinded AI Raters vs Human Reviewers (`OPEN-003`):** Both V2's secondary label audits (`Claude Opus`/`Sonnet`, $\kappa=0.87$/$1.00$) and V3's 150-pair grounding calibration (`kappa = 0.8610`, validation accuracy `88.24%`) were executed by independent blinded AI raters, not wet-ink human reviewers. Raw numbers remain primary, `grounding_params_experimental.json` stays `status: "experimental"`, and `SESSION_QUESTIONS_ENABLED=false` / `SESSION_GROUNDING_FILE=""` remain off by default until controlled FYP-II cutover and human spot-checks (`OPEN-003`).
2. **Completed Dec 6 Milestones (Previously Open):** Both `WP-S5` staging Neo4j Aura coded-field backfill (`2,079/2,079`, `8,316` fields, `0` conflicts — `e02fb26`), live V2 calibrated re-triage dry-run (`446 → 84`, `0 → 139` Rule R1 — `3de7be2`), physical Apple M4 7B comparison (`60/60` ok — `PR #92`), and all 4 cleaned team + supervisor signatures are **done and embedded** in the final 46-page report PDF.
3. **Remaining Open Items:** Tracked transparently in [`REPORT_FINALIZATION_STATUS.md`](../../fyp1-final/REPORT_FINALIZATION_STATUS.md) — `OPEN-001` (FYP-II VM Suite A 2,000-query run), `OPEN-003` (FYP-II Weeks 1–3 human spot-checks), personal human proofreading / standalone AI-tool checkoff, and Form 4 presentation slides & live rehearsal.
