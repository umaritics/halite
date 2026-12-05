# Official Form 10 — Panel Action Register (Halite F26-131)

**Project ID:** F26-131  
**Project Title:** Halite: AI-Powered Maintenance Diagnostics and Asset Intelligence Platform  
**Team Members:** Shahmeer Atif (`23I-0711`), Muhammad Umar (`23I-0782`), Muhammad Usman Al Haq (`23I-0585`)  
**Faculty Supervisor:** Syed Muhammad Saad Salman  
**Updated:** 2026-12-05 (aligned to official FAST-NUCES BS FYP Handbook, 3rd Edition, p. 45)  

> **Note:** Official supervisor sign-off is embedded in Appendix A of `docs/fyp1-final/FYP1-FinalReport-F26-131-Halite.pdf` using the supervisor signature provided on 2026-12-05. The official Form 10 column schema below matches Handbook p. 45 verbatim.

---

## Panel Action Register (Exact Handbook Form 10 Format)

| Action ID | Raised at | Required action / criticism | Owner(s) | Due by | Status | Evidence link / note | Panel status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **MID-001** | Mid-I Defense (2026-10) | Panel issued no formal change requests or negative comments; proposal and vertical-slice direction accepted (confirmed verbatim 2026-11-22; Proposal defense also approved cleanly) | All (logged by Usman) | Mid-I / FYP-1 Final | **Done** | Verbatim account recorded in `docs/work/usman/WORK_LOG.md`; Proposal record in `docs/mid1/report/chapters/chapter3_iteration_plan.tex` | Carry forward *(log accepted at FYP-1 Final)* |
| **CHG-001** | Proposal §14 / Post-Mid Plan | Reorganize from horizontal layers into three vertical sub-problems (`V1` Retrieval, `V2` Record Integrity, `V3` Investigation Sessions) so every student owns schema, backend, frontend, testing, and empirical study | All | FYP-1 Final | **Done** | `knowledge/decisions/DEC-20261120-vertical-ownership.md`; `docs/plan/CONTRACTS.md`; 310 non-merge commits across all 3 authors on `main` | Carry forward *(panel confirmation)* |
| **CHG-002** | Proposal §9.2 | Expand offline evaluation beyond 2,079 single-year records / 141 pairs to a 3-year FAA SDR temporal split (`2023` fit, `2024` tune, `2025` held-out test; ~196k records / ~981 pairs) | Umar | FYP-1 Final | **Done** | `docs/plan/BENCHMARK_PROTOCOL.md`; `backend/evaluation/protocol.py`; committed `docs/mid1/logs/suite_b_*.json` | Carry forward *(panel confirmation)* |
| **CHG-003** | Proposal §11.9 & Mid Report §§6.6.4, 7.5.2 | Retire circular `F1 0.762` baseline (citation string exposed inside 800-char prompt, D1–D10 flaws) and replace with citation-masked `M1`/`M2` benchmark, fitted calibration (`ECE 4.6%`), and risk-bounded policy | Shahmeer | FYP-1 Final | **Done** | `docs/work/shahmeer/RECORD_INTEGRITY_EVIDENCE.md`; `DEC-20261124-integrity-masked-benchmark.md`; PR #81, #84, #85 | Carry forward *(panel confirmation)* |
| **CHG-004** | Proposal §§10.8–10.9 | Fix formal probabilistic & interactive methods: temperature-scaled softmax beliefs with an `other` bucket, answer/ask/abstain stopping rule, and EIG question selection over coded FAA fields | Usman | FYP-1 Final | **Done** | `docs/fyp1-final/DECISION_LAYER_DESIGN.md`; `OPERATING_POINT_DECISION.md` (`tau=0.80, g_min=0.50`); PR #48, #56 | Carry forward *(panel confirmation)* |
| **CHG-005** | Mid-I Report | Report named-to-named vs unknown-to-named part shifts separately (`65.2%` mixed both) and clarify that FAA corrections share occurrence dates with originals and separate strictly by `SubmissionDate` | Umar / Shahmeer | FYP-1 Final | **Done** | Verified across all 981 correction pairs; `backend/tests/test_temporal_isolation.py` | Carry forward *(panel confirmation)* |
| **CHG-006** | Timeline PDF & Scope | Prioritize calibrated confidence, EIG question selection, and sentence grounding (`Must`); scope free-text intake (`WP-A6`) and fleet insights (`WP-A5`) as FYP-1 Final / FYP-2 Foundation | All | FYP-1 Final | **Done** | Implemented thin slices in PR #85 (insights/intake) and full `Must` pipeline on `main` at `94c204e` | Carry forward *(panel confirmation)* |
| **INT-001** | Internal Architecture Audit (`WP-S0`) | Separate backend vertical extension points (`graph/repo/`, `db/models/`, `domains/maintenance`) and retire legacy software-domain fixtures | Usman | FYP-1 Final | **Done** | PRs #27, #42, #43, #48; `docs/work/usman/evidence/refactor-equivalence.json` | Carry forward *(internal QA)* |
| **INT-002** | Internal Runtime Audit (`WP-S1`) | Separate prose vs JSON model adapter modes, add explicit `allow_degraded=True` templated fallback, and bound prompt payload (`MAX_PROMPT_BYTES = 2048`) | Usman | FYP-1 Final | **Done** | `backend/investigation/prose.py`; `test_model_adapter_format.py`; `test_investigation_degraded.py` | Carry forward *(internal QA)* |
| **INT-003** | Internal Persistence & UX Audit (`WP-S2`, `#82`, `#83`) | Persist PostgreSQL investigation snapshots with RBAC (`403`/`404`), A4 printable PDF (`WP-S9`), conversational workspace + telemetry Home (`PR #82`), and bundle/query optimization (`?view=summary`: 1,185 KB → 3.3 KB, `PR #83`) | Usman | FYP-1 Final | **Done** | `test_investigation_sessions.py`; PRs #48, #56, #82, #83; live `verify-production-site.yml` run `47531335111` | Carry forward *(internal QA)* |
| **INT-004** | Internal Grounding & Model Audit (`WP-S6`, `WP-S8`, `WP-S10`) | Implement sentence grounding spans (`source_matches`), execute blinded 150-pair audit (`κ=0.861`, `88.24%` val accuracy), and run 600s staging `phi4-mini` evidence vs no-evidence comparison (`64/66` vs `0/47` valid citations) | Usman | FYP-1 Final | **Done** | PR #87 (`94c204e`); `grounding_calibration_v1/` (`experimental`, AI raters disclosed); `staging_reference_600s_v1/` | Carry forward *(human spot-check pending)* |
| **INT-005** | Internal Retrieval Audit (`D1–D4`) | Fix UUID-vs-tail own-aircraft exclusion (`D1`), symptom-weighted history (`D2`), `SUPERSEDES` validity checks (`D3` / `diagnostics.py`), and bounded scans (`D4`) | Umar / Usman | FYP-1 Final | **Done** | `backend/evaluation/rank_b1` & `retrieval/service.py` (8b962f6); `test_diagnostics_validity.py` (94c204e) | Carry forward *(internal QA)* |
| **INT-006** | Internal Integrity Audit (`D1–D10`) | Wire Rule R1 deterministic citation links (`D1`), atomic review accept/reject graph mutations (`D5–D7`), and put calibrated policy behind `INTEGRITY_POLICY` | Shahmeer | FYP-1 Final | **Done** | PR #81, #84 (`4f162be`), #85 (`7674cce`); `test_integrity_*.py` | Carry forward *(internal QA)* |
| **INT-007** | Internal CI/CD Gate (`WP-S11`) | Enforce Ruff static lint + `--cov-fail-under=80` across all 9 backend modules (`api`, `agents`, `services`, `graph`, `db`, `investigation`, `integrity`, `retrieval`, `evaluation`) + 359 Vitest tests + Docker/Playwright E2E | Usman | FYP-1 Final | **Done** | `.github/workflows/ci.yml`; `main` CI run `47530756362` passed at `81.72%` backend coverage | Carry forward *(internal QA)* |

---

## Supervisor Review & Verification

- **Faculty Supervisor:** Syed Muhammad Saad Salman  
- **Status:** Signature embedded in Appendix A of `docs/fyp1-final/FYP1-FinalReport-F26-131-Halite.pdf` (`2026-12-05`).
