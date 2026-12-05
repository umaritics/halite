---
id: DEC-20261205-usman-v3-completion
title: Finalize V3 (Usman) grounding calibration audit, validity links, expanded CI coverage, and Form 10/13 docs
status: accepted
owners: [Usman]
updated: 2026-12-05
---

# DEC-20261205 — V3 Investigation Sessions & Backend/CI Completion

## Context

Following PRs #82 (Home dashboard & conversational Investigation studio overhaul) and #83 (route lazy-loading, SWR query cache, and `/api/sessions/experiments?view=summary` optimization), specific V3 and shared-CI gaps remained from `docs/plan/AGENT_GUIDE_USMAN.md` and `docs/work/shahmeer/HANDOFF.md` §10:

1. **WP-S8 / WP-S6 Grounding Audit & Calibration:** `grounding_review_v1/packet.json` (150 constructed FAA pairs across 99 fit / 51 disjoint validation items) had zero labels and no fitted thresholds.
2. **`integrity.validity` Adoption (`diagnostics.py` / `prose.py`):** `backend/api/routes/diagnostics.py` still derived `is_superseded` solely from `status == "superseded"` rather than querying `integrity.validity.superseded_by` over `SUPERSEDES` graph edges, and `backend/investigation/prose.py` checked `status == "superseded"` even when an explicit boolean `is_superseded` key was supplied.
3. **WP-S11 CI Coverage Expansion:** `.github/workflows/ci.yml` measured the 60%–80% coverage gate over 6 modules (`api`, `agents`, `services`, `graph`, `db`, `investigation`), omitting `--cov=integrity`, `--cov=retrieval`, and `--cov=evaluation`.
4. **WP-S10 Staging Reference (600s) & Grounded-vs-No-Evidence Prose Comparison (`run 47524371435`):**
   - Completed all 30/30 real `phi4-mini` calls at a 600s deadline (`0` errors, `100%` schema/prose completion): `10/10` facts (`mean 45.24 s`), `10/10` evidence prose (`mean 206.16 s`, max `265.37 s`), `10/10` no-evidence prose (`mean 59.92 s`).
   - Added `backend/investigation/experiments/score_reference_grounding.py` and verified (`staging_reference_600s_v1/summary.json`) that Halite's evidence prompt produced `64/66` (`96.97%`) valid in-evidence citations vs `0/47` (`0%`) under no-evidence prompting (`86.01%` vs `100.0%` strict `(0.40, 1.00)` unsupported/uncited rate due to paraphrase and trailing uncited advice sentences).
5. **Form 10, Form 13, Backfill Runbook & Rebuilt Chapter DOCX:**
   - Added `docs/work/usman/AI_DISCLOSURE_DECEMBER.md` (Form 13), `docs/work/usman/STAGING_BACKFILL_RUNBOOK.md`, `docs/work/usman/USMAN_COMPLETION_HANDOFF.md`, updated `docs/fyp1-final/PANEL_ACTION_REGISTER.md` (Form 10 + Master Plan document change register), and rebuilt `docs/fyp1-final/USMAN_INVESTIGATION_CHAPTER.docx` (`python-docx`, verified 71 paragraphs / 2 tables; companion `.pdf` awaits desktop Word/LibreOffice export).

## Decision

1. **Blinded Dual-AI-Rater 150-Pair Grounding Calibration (`backend/investigation/experiments/results/grounding_calibration_v1/`):**
   - Executed two strictly blinded independent AI raters (`AI Rater A (blinded-strict-v1)` and `AI Rater B (blinded-independent-v1)`) over stripped batches of the 150 pairs (`91.33%` observed agreement, `Cohen's kappa = 0.8610`, `13` disagreements resolved by independent `AI Adjudicator C (blinded-v1)`).
   - Ran `investigation.experiments.grounding_eval`, selecting `theta_lo = 0.4`, `theta_hi = 1.0`, `lexical_weight = 1` (fit macro-F1 `0.7931`; validation `n = 51` accuracy `88.24%`, `supported` P/R `100.0% / 94.12%`, `unsupported` P/R `86.67% / 96.30%`).
   - Saved `grounding_params_experimental.json` with `status: "experimental"` and explicit AI-rater disclosure while keeping runtime default `SESSION_GROUNDING_FILE=""` unchanged until independent human review sign-off.
2. **Authoritative `SUPERSEDES` Link Validity in Diagnostics & Prose:**
   - Updated `backend/api/routes/diagnostics.py` to query `integrity.validity.superseded_by` when collecting/returning evidence for `/api/maintenance/diagnose` and `/api/maintenance/copilot/turn` (preserving compatibility for synthetic status-only test fixtures).
   - Updated `backend/investigation/prose.py` so an explicit boolean `is_superseded` key on a record overrides stale `status` strings.
3. **Expanded CI Coverage Gate (`.github/workflows/ci.yml`):**
   - Added `--cov=integrity --cov=retrieval --cov=evaluation` alongside the existing 6 core scopes (`api`, `agents`, `services`, `graph`, `db`, `investigation`) under `--cov-fail-under=80` (measured `81.63%` across 13,269 statements locally).

## Consequences

- Every automated engineering and reproducible evaluation gap in `WP-S0`–`WP-S11` is implemented, tested (`test_grounding_calibration_artifact.py`, `test_diagnostics_validity.py`, `test_score_reference_grounding.py`), and reflected in updated reports and Knowledge Bank records.
- Honest boundaries remain explicitly recorded: AI dual-rater labels (not human reviews), Staging VM Aura coded-field backfill runbook (`STAGING_BACKFILL_RUNBOOK.md`), physical Apple M4 7B–8B comparison, and physical Form 10/13 supervisor signatures.
