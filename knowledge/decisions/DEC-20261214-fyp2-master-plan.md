---
id: DEC-20261214-fyp2-master-plan
title: FYP-II master plan in three stage folders, VM compute steward, declared participants for human studies, recorded extensions
status: proposed
owners: [Umar, Usman, Shahmeer]
updated: 2026-12-14
---

# DEC-20261214 — FYP-II master plan

## Context

The FYP-I Final is complete. The FYP-I plan (`docs/plan/`) ended at that evaluation. FYP-II has three stages on
`docs/halite_timeline.pdf` (Early 75%, Mid 90 to 95%, Final 100%) and is graded on Forms 7, 8 and 9 of the FAST BS FYP
Handbook 2026, with user acceptance testing required at the Final and planned by the Mid. Four facts shape the plan:

1. Four FRs (the Academy) are deferred and four are partial; NFR-05 is partial and NFR-08 is unmet.
2. Some long jobs in FYP-I ran on the M4 and the Asus although they were meant for the VM.
3. The proposal's training evaluation and UAT assumed access to airline technicians, which is unlikely within one semester.
4. The team now targets airline maintenance organisations, which adds requirements beyond the proposal (data
   sovereignty, operator isolation, reliability-programme vocabulary).

## Decision

1. **Plan files.** FYP-II is planned in `docs/fyp2/`: `MASTER_PLAN.md`, `CONTRACTS_FYP2.md` (additive to
   `docs/plan/CONTRACTS.md`), `ENGINEERING_STANDARDS.md`, `FRONTEND_STANDARDS.md`, `COMPUTE_RUNBOOK.md`,
   `HUMAN_STUDIES.md`, and one folder per stage (`01-early/`, `02-mid/`, `03-final/`) with a README and one
   work-package file per owner.
2. **Ownership continues by vertical** (DEC-20261120). New modules go to the owner whose vertical they grow from:
   Umar takes the graph explorer, system status, load and reliability testing, deployment profiles; Shahmeer takes
   tenancy (identity passes to him on 1 January 2027 as planned), reliability analytics, intake, governance pages,
   design system v2; Usman takes the Academy, security testing in CI, the system test report and the human studies.
3. **Compute steward.** Any job longer than about 45 minutes or overnight runs on Umar's VM through a job card and a
   receipt (`docs/fyp2/COMPUTE_RUNBOOK.md`). Requesters own their code and results.
4. **Human studies (proposed, needs the supervisor).** M07 and RQ5 stay in scope. UAT and the RQ5 learner study use
   declared domain experts and proxies, declared at the Mid. A real outreach campaign to airlines and maintenance
   organisations runs from Week 1 and is logged truthfully. On-site training of airline staff is not planned. RQ5's
   claim is narrowed to novice learners on held-out FAA cases.
5. **Recorded extensions** beyond the proposal: operator workspaces seeded from FAA operator codes (displayed
   anonymised); repeat-defect monitor and ATA alert lines; the time machine; deployment profiles (production,
   sovereign, guest); hangar (tablet) layout; supervisor-learning loop for integrity calibration.
6. **New method versions** this semester (B7 with full-corpus dense signal, integrity top-3 with the location guard,
   beliefs re-fitted for `hybrid_v2-v1`) are each pre-registered on 2024 before a single 2025 run, with FYP-I numbers
   kept beside them.

## Consequences

- `AGENTS.md` points agents at `docs/fyp2/` during FYP-II.
- `knowledge/context/01_domain_scope_deferred.md` records on-site airline staff training as not planned.
- Form 10 for FYP-II (`docs/fyp2/PANEL_ACTION_REGISTER.md`) carries `OPEN-001`, `OPEN-003`, `INT-004` and the two
  proposed changes `CHG-007` and `CHG-008`.
- Adopted when all three owners approve the pull request and the supervisor agrees to item 4; then this file becomes
  `accepted` and the commit is tagged `fyp2-start`.
