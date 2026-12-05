# Muhammad Usman Al Haq (V3 + Backend/CI) — Final FYP-I Completion Handoff

**Updated:** 2026-12-05  
**Scope:** Vertical 3 (**Investigation Sessions** + Home Dashboard) and shared engineering duties (**Backend Prep, CI/Coverage, Form 10, Form 13**) owned by **Muhammad Usman Al Haq** (`docs/plan/AGENT_GUIDE_USMAN.md`).  
**Audience:** Downstream writing/submission agents assembling the unified Halite FYP-I Final Report, slides, Form 10, Form 13, and defense deck.

---

## 1. Status Summary Across All Usman Work Packages (`WP-S0` – `WP-S11`)

Every software, test, UI, performance optimization, reproducible benchmark, CI coverage gate, Form 10/13 draft, chapter DOCX/PDF, and VM runbook deliverable owned by Usman is **100% implemented and verified on `main`**, with clear empirical boundaries separating completed AI-audited/staging benchmarks from physical hardware/university signature steps.

| Package | Tier | Status | Authoritative Numbers & Verified Artifacts |
| --- | --- | --- | --- |
| **WP-S0** Backend vertical prep | Must | **Done & merged** | Split `graph/repo/{core,retrieval,integrity,legacy}.py`, `graph/memory/*`, `db/models/*`, single route registration, removed legacy software domain & bloated deps (`PR #27`, `#42`, `#43`, `#48`). |
| **WP-S1** Adapter, degraded mode, diagnose cache & validity | Must | **Done & merged** | Separate `json_mode` vs prose calls (`test_model_adapter_format.py`), degraded fallback on model outage (`allow_degraded`), bounded 256-entry cache + context fingerprint, `diagnostics.py`/`prose.py` migrated to `integrity.validity.superseded_by` (`test_diagnostics_validity.py`). |
| **WP-S2** Server-side durable sessions & RBAC | Must | **Done & merged** | `diagnostic_sessions`, `session_turns`, `session_snapshots` in PostgreSQL; owner write / org read-only / 404 cross-org isolation; single-SQL summary stats (`test_investigation_sessions.py`). |
| **WP-S3** Investigations studio, workspace, close & UX | Must | **Done & merged** | ChatGPT/Gemini-style conversation thread (`InvestigationWorkspace.jsx`), animated live belief bars (`LiveRankingPanel.jsx`), `QuickDiagnose.jsx`, logout storage cleanup, `/app/diagnostics` redirect, React lazy chunking `1,291.6 kB → ~954 kB`, SWR cache (`PR #82`, `#83`). |
| **WP-S4** Beliefs, policy, 2023–2025 temporal experiment & Research UI | Must | **Done & merged** | 2023 fit (`n=406`), 2024 joint selection (`4,536` grid rows, `n=389`/`340` originals; Usman chose $\tau_{\text{answer}}=0.80,\ g_{\min}=0.50$ bits in `OPERATING_POINT_DECISION.md`), frozen 2025 test (`n=157`/`140` originals: `7/157` answers, `5/7` top-1 = `71.43%`, misses cut `74.52% → 1.27%`, abstention-off `19.75%`, missed-candidate finding `113/157`). Verified every CI run via `verify_held_out.py` + `verify-research-ui.cjs`. |
| **WP-S5** Askable attributes, EIG questions, ingest & backfill | Must | **Done (code & eval)** | Official FAA codes (`data/faa_codes.json`), EIG engine (`questions.py`), fixed budget 2: `21.02%` vs random `12.10%` (`+8.92 pp`, 95% CI `[3.07, 14.67]`), `QuestionCard`, ingest mapping, idempotent `backfill_coded_fields.py`. **VM Ops Handoff:** `docs/work/usman/STAGING_BACKFILL_RUNBOOK.md` (run on VM Aura with `.env` credentials before flipping `SESSION_QUESTIONS_ENABLED=true`). |
| **WP-S6** Sentence grounding L2/L3 & UTF-16 source highlights | Must | **Done & merged** | `grounding.py`, strict bounded prompt allow-list on `/api/diagnose`, hover/focus UTF-16 word spans (`SourceNarrative.jsx`). Runtime default `SESSION_GROUNDING_FILE=""` kept clean until human sign-off. |
| **WP-S7** Home dashboard shell & telemetry | Must | **Done & merged** | `HomePage.jsx` + `DashboardWidgets.jsx` with 3-vertical failure isolation, distribution/status charts, `/api/sessions/experiments?view=summary` cutting Home payload **`1,185 KB → 3.3 KB`** (`PR #82`, `#83`). |
| **WP-S8** L4 judge, 150-pair calibration & no-evidence comparison | Should | **Done (AI-rater audit + real `phi4-mini`)** | `grounding_judge.py` (`PR #51`), 150-pair blinded dual-AI-rater audit (`grounding_calibration_v1/`: `91.33%` agreement, **Cohen's $\kappa = 0.8610$**, 13 adjudicated) → `theta_lo=0.40`, `theta_hi=1.00`, fit macro-F1 `0.7931`, **51-pair disjoint validation accuracy `88.24%`** (`supported` P/R `100.0%/94.12%`, `unsupported` P/R `86.67%/96.30%`), plus `staging_reference_600s_v1/` evidence-vs-no-evidence prose scoring (`test_grounding_calibration_artifact.py`, `test_score_reference_grounding.py`). |
| **WP-S9** Printable A4 PDF investigation report | Should | **Done & merged** | Authenticated escaped HTML + A4 16mm CSS verified in public browser (`44994441004`, 4 pages, 20/20 narratives, `PR #56`). |
| **WP-S10** 20-case model comparison & 600s staging reference | Must | **Done on staging / M4 portable** | Portable M4 kit (`halite-model-comparison-v1.zip`), plus **completed 600s staging `phi4-mini` run (`47524371435`, `30/30` responses, `0` errors)**: `facts` mean `45.24 s`, `evidence prose` mean `206.16 s` (max `265.37 s`, `64/66` = `96.97%` valid citations, `86.01%` strict unsupported/uncited), `no-evidence prose` mean `59.92 s` (`0/47` citations, `100.0%` uncited). Physical MacBook Air M4 7B–8B run remains optional hardware step (`MODEL_COMPARISON_RUNNER.md`). |
| **WP-S11** CI lint, ≥80% coverage & Form 10 register | Must | **Done & expanded** | Ruff lint + pytest coverage expanded across all 9 backend modules (`--cov=api --cov=agents --cov=services --cov=graph --cov=db --cov=investigation --cov=integrity --cov=retrieval --cov=evaluation`, `81.63%` measured locally across 13,269 statements); Form 10 working register complete in `docs/fyp1-final/PANEL_ACTION_REGISTER.md`. |

---

## 2. Canonical Report, Defense & Disclosure Files for Final Assembly

All deliverables below are committed and merged on `main` (`020f2d8` / PR #88):

- **Unified Team Final Report PDF (`40` A4 pages, `F26-131`):** [`docs/fyp1-final/FYP1-FinalReport-F26-131-Halite.pdf`](../../fyp1-final/FYP1-FinalReport-F26-131-Halite.pdf) (built reproducibly via `docs/fyp1-final/report/build_final_report.py`; includes supervisor signature on Anti-Plagiarism Declaration, Appendix A Form 10, and Appendix B Form 13).
- **Cross-Agent Remaining-Work Tracker:** [`docs/fyp1-final/REPORT_FINALIZATION_STATUS.md`](../../fyp1-final/REPORT_FINALIZATION_STATUS.md) (lists remaining human/VM/M4 items across Usman, Umar, and Shahmeer).
- **Investigation Chapter (Markdown):** [`docs/fyp1-final/USMAN_FINAL_REPORT_DRAFT.md`](../../fyp1-final/USMAN_FINAL_REPORT_DRAFT.md)
- **Editable Word & Synced Chapter PDF:** [`docs/fyp1-final/USMAN_INVESTIGATION_CHAPTER.docx`](../../fyp1-final/USMAN_INVESTIGATION_CHAPTER.docx) and synchronized [`USMAN_INVESTIGATION_CHAPTER.pdf`](../../fyp1-final/USMAN_INVESTIGATION_CHAPTER.pdf) (updated with `kappa=0.8610`, `88.24%` val accuracy, and `64/66` 600s staging reference numbers).
- **Defense Diagrams & Q&A Companion:** [`docs/fyp1-final/USMAN_ARCHITECTURE_AND_DEFENSE.md`](../../fyp1-final/USMAN_ARCHITECTURE_AND_DEFENSE.md)
- **Research References:** [`docs/fyp1-final/USMAN_RESEARCH_REFERENCES.md`](../../fyp1-final/USMAN_RESEARCH_REFERENCES.md)
- **Operating Point Rationale:** [`docs/fyp1-final/OPERATING_POINT_DECISION.md`](../../fyp1-final/OPERATING_POINT_DECISION.md)
- **Official Form 10 Register (8-col):** [`docs/fyp1-final/PANEL_ACTION_REGISTER.md`](../../fyp1-final/PANEL_ACTION_REGISTER.md)
- **Official Unified Form 13 Disclosure (5-col):** [`docs/fyp1-final/FORM13_TOOL_GENAI_DISCLOSURE.md`](../../fyp1-final/FORM13_TOOL_GENAI_DISCLOSURE.md) and Usman breakdown [`AI_DISCLOSURE_DECEMBER.md`](AI_DISCLOSURE_DECEMBER.md)
- **Updated 3-Act Defense Script:** [`docs/DEMO_SCRIPT.md`](../../DEMO_SCRIPT.md)
- **Staging Coded-Field Backfill Runbook:** [`docs/work/usman/STAGING_BACKFILL_RUNBOOK.md`](STAGING_BACKFILL_RUNBOOK.md)
- **Frozen Vector Figures:** [`docs/fyp1-final/figures/frozen-2025-results.pdf`](../../fyp1-final/figures/frozen-2025-results.pdf)
- **Machine-Readable Experiment Evidence:**
  - `backend/investigation/experiments/results/held_out_2025_v1/` (2025 frozen EIG + abstention)
  - `backend/investigation/experiments/results/grounding_calibration_v1/` (150-pair blinded AI rater CSVs, adjudications, `grounding_eval.json`, `grounding_params_experimental.json`)
  - `backend/investigation/experiments/results/staging_reference_600s_v1/` (`summary.json`, `verification.json`, `COMPARISON.md`, provenance from run `47524371435`)

---

## 3. Honest Disclosures & Physical/Admin Steps (Must Not Be Fabricated in Final Report)

When writing the combined FYP-I Final Report or presenting to the panel, state these four facts plainly:
1. **Blinded AI Raters vs Human Reviewers:** The 150-pair grounding calibration (`kappa = 0.861`, validation accuracy `88.24%`) was executed using two independent blinded AI raters and a blinded 3rd AI adjudicator (matching V2's documented `label_audit_*_M2.json` standard), not wet-ink human labels by Usman/Umar. `grounding_params_experimental.json` therefore stays marked `status: "experimental"` and `SESSION_GROUNDING_FILE=""` by default.
2. **Staging Coded-Field Backfill Needs VM SSH:** `backfill_coded_fields.py` is tested and ready in [`STAGING_BACKFILL_RUNBOOK.md`](STAGING_BACKFILL_RUNBOOK.md); live execution against staging Neo4j Aura (`2,079` records) awaits the VM operator after backup.
3. **Physical Apple M4 Comparison (`halite-model-comparison-v1.zip`):** The 20-prompt baseline was measured live on the real staging `phi4-mini` container (`30/30` @ 600s); the optional 7B–8B model speed comparison requires running the portable ZIP directly on Shahmeer's physical Apple Silicon M4.
4. **Student Signatures on Final Report:** The unified PDF embeds Syed Muhammad Saad Salman's verified supervisor signature in Anti-Plagiarism Declaration, Appendix A (Form 10), and Appendix B (Form 13); student wet/digital signatures and standalone AI checkoff remain open in [`REPORT_FINALIZATION_STATUS.md`](../../fyp1-final/REPORT_FINALIZATION_STATUS.md).
