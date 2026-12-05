# Halite Panel Action Register (Working Draft for Official Form 10)

**Steward:** Muhammad Usman Al Haq  
**Updated:** 2026-12-05  
> This is the team's working evidence register for university **Form 10**. Transfer verified entries onto the official university Form 10 template and obtain supervisor sign-off prior to submission. **No supervisor signature is fabricated or claimed here.**

---

## 1. Mid-I Panel Feedback Provenance

The Mid-I report source (`docs/mid1/report/chapters/chapter3_iteration_plan.tex`) states that the **proposal defense** was approved with no comments or recommended modifications. Separately, on **2026-11-22**, Usman confirmed that no panel comments or change requests were issued at the **Mid-I defense**:

> *"no feedback was given like no comments we explained our idea and they were on board no feedback was given to change or modify something"*

This statement is retained faithfully as a student record pending formal supervisor confirmation/signature on the paper Form 10.

| ID | Source | Exact Feedback / Action | Owner | Evidence of Response | Status | Supervisor Sign-off |
| --- | --- | --- | --- | --- | --- | --- |
| **MID-001** | Usman's direct account (2026-11-22) | No comments or requests to change/modify the idea; panel was on board | Usman | Recorded verbatim above and in `docs/work/usman/WORK_LOG.md` | Logged; no panel-requested rework | Pending physical/official Form 10 signature |

---

## 2. Master Plan Changes to Past Documents (Form 10 Log Candidates)

From `Halite_Master_Plan.docx` ("Changes to past documents"): the nine modules, thirteen objectives, and five research questions stay intact; only ownership structure, evaluation methodology, and disproven statements are updated for transparency. Log supervisor concurrence on these methodological clarifications in Form 10:

| Change ID | Past Document & Section | Documented Change | Reason & Evidence in Repo | Vertical Owner |
| --- | --- | --- | --- | --- |
| **CHG-001** | Proposal §14 (Team Roles) | Replace horizontal role split with three end-to-end vertical sub-problems (`V1` Retrieval, `V2` Record Integrity, `V3` Investigation Sessions) | Satisfies Handbook p.56 requirement that every member owns design, implementation, and validation (`DEC-20261120-vertical-ownership.md`) | All |
| **CHG-002** | Proposal §9.2 (Evaluation Corpus) | Expand offline evaluation from 2,079 single-year records / 141 pairs to 3-year FAA SDR split (2023 fit, 2024 select, 2025 held-out test; ~196k records / ~981 correction pairs) | Enables leakage-free held-out testing by occurrence/submission time (`BENCHMARK_PROTOCOL.md`, `contracts.md`) | Umar |
| **CHG-003** | Proposal §11.9 & Mid Report §§6.6.4, 7.5.2 (Integrity Evaluation) | Replace circular F1 `0.762` claim (where prompt exposed the citation string and 3 broken hand-weighted signals fired wrongly) with citation-masked `M1`/`M2` benchmark, fitted calibration (`ECE 4.6%`), and risk-bounded policy | Verified audit D1–D10 (`RECORD_INTEGRITY_EVIDENCE.md`, `DEC-20261124-integrity-masked-benchmark.md`) | Shahmeer |
| **CHG-004** | Proposal §§10.8–10.9 (Diagnostics & Clarification) | Fix concrete methods: temperature-scaled softmax beliefs with an `other` bucket, answer/ask/abstain stopping rule, and EIG question selection over coded FAA fields | Previously left optional; now implemented, simulated, and frozen on 2025 (`DECISION_LAYER_DESIGN.md`) | Usman |
| **CHG-005** | Mid Report (Correction & Time Wording) | Report named-to-named vs unknown-to-named part shifts separately (`65.2%` mixed both); clarify that FAA corrections share occurrence date with originals and differ by submission time | Verified across all 981 correction pairs and reflected in temporal isolation tests | Umar / Shahmeer |
| **CHG-006** | Timeline PDF & Final Scope | Explicitly add calibrated confidence, EIG question selection, and sentence grounding (`Must`); keep thin slices of free-text intake (`WP-A6`) and fleet insights (`WP-A5`) as `Should` for FYP-II Week 1–7 completion | Aligns delivery schedule with December freeze and hardware constraints | All |

---

## 3. Internally Identified Engineering & Quality Actions

| ID | Action | Owner | Authoritative Evidence | Current Status (2026-12-05) |
| --- | --- | --- | --- | --- |
| **INT-001** | Separate backend vertical extension points (`WP-S0`) | Usman | `docs/work/usman/evidence/refactor-equivalence.json`, PRs #27, #42, #43, #48 | **Done & merged** |
| **INT-002** | Repair local model prose/JSON boundary & degraded fallback (`WP-S1`) | Usman | `backend/tests/test_model_adapter_format.py`, `test_investigation_degraded.py`, PR #55 (`prose.py` 2,048-byte bound) | **Done & merged** *(CPU staging timeouts handled via 600s reference + M4 demo path)* |
| **INT-003** | Persist investigations with RBAC, EIG questions & A4 printable PDF (`WP-S2`, `WP-S3`, `WP-S5`, `WP-S9`) | Usman | `backend/tests/test_investigation_sessions.py`, `test_live_questions.py`, PRs #48, #56, public verify runs | **Done & merged** |
| **INT-004** | Overhaul Home dashboard & conversational Investigation UI + bundle/query optimizations (`WP-S7`, `PR #82`, `PR #83`) | Usman | `DashboardWidgets.jsx`, `InvestigationWorkspace.jsx`, `LiveRankingPanel.jsx`, `/api/sessions/experiments?view=summary` (1,185 KB → 3.3 KB), `index-*.js` 1,291.6 kB → 954 kB | **Done, merged & verified on Vercel/staging** |
| **INT-005** | Sentence grounding check, source spans & blinded 150-pair calibration + no-evidence comparison (`WP-S6`, `WP-S8`) | Usman | `grounding.py`, `test_grounding_calibration_artifact.py`, `grounding_calibration_v1/` (κ=0.861, 88.24% val accuracy), `staging_reference_600s_v1/` | **Done (AI dual-rater audit + real `phi4-mini` comparison committed; human sign-off flagged)** |
| **INT-006** | Migrate Usman diagnostics/prose `status == "superseded"` checks to `integrity.validity.superseded_by` | Usman | `backend/api/routes/diagnostics.py`, `backend/investigation/prose.py`, `backend/tests/test_diagnostics_validity.py` | **Done in current PR** |
| **INT-007** | Add Ruff lint and expand CI backend coverage gate (`≥ 80%`) across shared + vertical modules (`WP-S11`) | Usman | `.github/workflows/ci.yml`, `backend/ruff.toml` | **Done & expanded (`--cov=integrity`, etc.) in current PR** |

---

## 4. Official Submission Checkoff

- [ ] Transfer `MID-001` and `CHG-001`–`CHG-006` onto the university's official Form 10 sheet.
- [ ] Review with FYP supervisor and obtain signature/date prior to final FYP-I defense submission.
