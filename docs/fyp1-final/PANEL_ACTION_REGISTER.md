# Official Form 10 — Panel Action Register (Halite F26-131)

**Project ID:** F26-131  
**Project Title:** Halite: AI-Powered Maintenance Diagnostics and Asset Intelligence Platform  
**Team Members:** Shahmeer Atif (`23I-0711`), Muhammad Umar (`23I-0782`), Muhammad Usman Al Haq (`23I-0585`)  
**Faculty Supervisor:** Syed Muhammad Saad Salman  
**Updated:** 2026-12-06 (aligned verbatim to FAST-NUCES BS FYP Handbook, 3rd Edition, Form 10 p. 45, and Appendix A Table 25 of `docs/fyp1-final/FYP1-FinalReport-F26-131-Halite.pdf`)  

> **Note:** Official supervisor sign-off is embedded in Appendix A of `docs/fyp1-final/FYP1-FinalReport-F26-131-Halite.pdf`. The *Panel status* column is reserved for faculty panel sign-off at defense.

---

## Panel Action Register (Exact Handbook Form 10 Format)

| Action ID | Raised at | Required action / criticism | Owner(s) | Due by | Status | Evidence link / note | Panel status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **MID-001** | Proposal / Mid-I | Proposal approved (Sep 14, 2026; 24.83/30, 0 panel changes); Mid-I clarification confirmed 0 written panel feedback issued | All (logged Usman) | Mid-I | **Done** | `docs/work/usman/WORK_LOG.md` (L1140); Mid report ch. 3 | Carry fwd (panel confirm) |
| **CHG-001** | Proposal §14 | Reorganize horizontal split into 3 end-to-end vertical sub-problems (`V1`/`V2`/`V3`) with isolated code & tests | All | FYP-1 Final | **Done** | `DEC-20261120`; `323` non-merge commits (`e02fb26`)* | Pending panel review |
| **CHG-002** | Proposal §9.2 | Expand evaluation from 2,079 records to 3-year FAA temporal split (`2023` fit / `2024` tune / `2025` test) | Umar | FYP-1 Final | **Done** | `docs/plan/BENCHMARK_PROTOCOL.md`; `docs/mid1/logs/suite_b_*.json` | Pending panel review |
| **CHG-003** | Proposal §11.9 / Mid | Retire circular `F1 0.762`; adopt citation-masked `M2` benchmark + L2 `ECE 4.6%` | Shahmeer | FYP-1 Final | **Done** | `docs/work/shahmeer/RECORD_INTEGRITY_EVIDENCE.md`; PR #81/#84/#85 | Pending panel review |
| **CHG-004** | Proposal §10.8 | Fix softmax+`Other` beliefs, Answer/Ask/Abstain gate (`0.80`/`0.50`), EIG questions | Usman | FYP-1 Final | **Done** | `docs/fyp1-final/DECISION_LAYER_DESIGN.md`; PR #48/#56 | Pending panel review |
| **CHG-005** | Mid-I Report | Separate named-to-named part shifts & enforce `SubmissionDate` temporal split | Umar / Shahmeer | FYP-1 Final | **Done** | `test_held_out.py`, `test_investigation_temporal_evaluation.py`; 981 pairs | Pending panel review |
| **CHG-006** | Timeline PDF | Prioritize calibrated policy, EIG, grounding (`Must`); slice intake & insights | All | FYP-1 Final | **Done** | Frozen staging `94c204e` & `main` `e02fb26` live | Pending panel review |
| **INT-001** | WP-S0 Audit | Split vertical extension ports (`graph/repo`, `db/models`) & retire software fixtures | Usman | FYP-1 Final | **Done** | PRs #27, #42, #43, #48; `refactor-equivalence.json` | Pending panel review |
| **INT-002** | WP-S1 Audit | Separate JSON vs prose model modes; add `allow_degraded` & `2,048`-B prompt cap | Usman | FYP-1 Final | **Done** | `backend/investigation/prose.py`; `test_investigation_degraded.py` | Pending panel review |
| **INT-003** | WP-S2/#82/#83 | PostgreSQL session snapshots, RBAC, ChatGPT/Gemini UX, `3.3 KB` summary payload | Usman | FYP-1 Final | **Done** | PRs #48, #56, #82, #83; site verify `47531335111` | Pending panel review |
| **INT-004** | WP-S6/#S8/#S10 | Source-word spans, 150-pair blinded audit ($\kappa=0.861$), 600s staging ref & M4 7B runs | Usman / Shahmeer | FYP-1 Final | **Partly** | PR #87, #92; human spot-check open (`OPEN-003`) | Carry fwd |
| **INT-005** | V1 D1–D4 Audit | Fix UUID tail exclusion, symptom weights, `SUPERSEDES` validity & scan cap | Umar / Usman | FYP-1 Final | **Done** | `d7982ba` & `8b962f6`; `test_diagnostic_retrieval.py`, `test_diagnostics_validity.py` | Pending panel review |
| **INT-006** | V2 D1–D10 Audit | Wire Rule R1 links, atomic review graph updates & `INTEGRITY_POLICY` toggle | Shahmeer | FYP-1 Final | **Done** | PRs #58, #84, #85; `test_integrity_*.py` | Pending panel review |
| **INT-007** | WP-S11 CI Gate | Enforce Ruff + `>=80%` pytest cov across all 9 modules (`1,043` pass, `81.72%`) + E2E | Usman | FYP-1 Final | **Done** | CI `47530756362` / `47666886425`; 359 Vitest + E2E | Pending panel review |
| **OPEN-001** | FYP-1 Audit | Execute full 2,000-query multi-year Suite A/A-masked benchmark on staging VM corpus | Umar | FYP-2 Mid | **Open** | `suite_a.py` implemented; awaiting VM corpus run | Carry fwd |
| **OPEN-002** | FYP-1 Audit | Execute staging Aura coded-field backfill (`WP-S5`) & V2 calibrated re-triage dry-run | Umar / Shahmeer | FYP-1 Final | **Done** | `docs/mid1/logs/wp_s5_coded_fields_backfill_receipt.json` (`2,079/8,316`, `0` conflicts); `docs/work/umar/retriage_staging_20261206.txt` (`446 -> 84` review, `0 -> 139` Rule R1) | Pending panel review |
| **OPEN-003** | FYP-1 Audit | Complete human spot-checks on V2 AI-audited pairs & V3 150-pair grounding packet | Shahmeer / Usman | FYP-2 Wk 3 | **Open** | `label_audit_2025_M2.json`; `rater_a_blinded.csv` | Carry fwd |

*\*Commit attribution note: 69 of Muhammad Usman Al Haq's 155 non-merge commits appear under local git identity `Your Name <i230585@isb.nu.edu.pk>` (matching student roll `23I-0585`).*

---

## Supervisor Review & Verification

- **Faculty Supervisor:** Syed Muhammad Saad Salman  
- **Status:** Verified signature embedded in Appendix A of `docs/fyp1-final/FYP1-FinalReport-F26-131-Halite.pdf` (`2026-12-06`).
