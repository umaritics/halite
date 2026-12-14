# Halite FYP-II plan files

| Version | Date | Author | Status |
| --- | --- | --- | --- |
| 1.0 | 14 Dec 2026 | Team Halite (drafted with agent assistance) | Proposed. Adopted when all three owners sign off (see "Adopting the plan") |

This folder plans the 8th semester: **FYP-II Early, FYP-II Mid (Pre-Job Fair), and FYP-II Final**, the three stages on
`docs/halite_timeline.pdf`. It continues the FYP-I master plan (`docs/plan/`), which delivered the FYP-I Final. The
FYP-I contracts in `docs/plan/CONTRACTS.md` still hold. This folder adds to them and never silently replaces them.

## Files

| File | Who reads it | What it holds |
| --- | --- | --- |
| [`MASTER_PLAN.md`](MASTER_PLAN.md) | The three of us, and every agent once | State of the project, what FYP-II is graded on, the thesis and story, ownership, scope by stage, timeline, demo, risks |
| [`CONTRACTS_FYP2.md`](CONTRACTS_FYP2.md) | Every agent, every session | New ownership, interfaces (tenancy, academy, analytics, ops, deployment profiles), names, flags, dependency approvals |
| [`ENGINEERING_STANDARDS.md`](ENGINEERING_STANDARDS.md) | Every agent, every session | How code is written, tested, secured, reviewed and documented in this repository |
| [`FRONTEND_STANDARDS.md`](FRONTEND_STANDARDS.md) | Every agent that touches `frontend/` | Design direction, tokens, states, accessibility, charts, copy, responsive rules, UI definition of done |
| [`COMPUTE_RUNBOOK.md`](COMPUTE_RUNBOOK.md) | Umar, and anyone requesting a long job | How overnight jobs run on the VM, the job card, receipts and the FYP-II job list |
| [`HUMAN_STUDIES.md`](HUMAN_STUDIES.md) | Usman (lead), all | User acceptance testing, the RQ5 learner study, reviewer agreement, outreach to airlines, consent |
| [`PANEL_ACTION_REGISTER.md`](PANEL_ACTION_REGISTER.md) | All, before every evaluation | Form 10 for FYP-II: carried FYP-I rows, proposed changes, new panel comments |
| [`MILESTONES.md`](MILESTONES.md) | All, every Monday | The weekly milestone log the supervisor and the Final both rely on |
| [`01-early/`](01-early/README.md) | Per stage | FYP-II Early: winter break to Week 4. Complete the product (75%) |
| [`02-mid/`](02-mid/README.md) | Per stage | FYP-II Mid / Pre-Job Fair: Weeks 5 to 8. Integrate, test and harden (90 to 95%) |
| [`03-final/`](03-final/README.md) | Per stage | Job fair and FYP-II Final: Weeks 9 to 17. Validate, accept, document and hand over (100%) |

Each stage folder holds a `README.md` (stage goal, gate checklist, team tasks, calendar) and one file per owner:
`UMAR.md`, `SHAHMEER.md`, `USMAN.md`. Each owner file is a list of work packages. Every work package states its
specification, the tests it needs, its satisfaction criteria, the evidence it leaves behind, where it computes, and
the points where the agent must stop and ask its human.

## How to start an agent session

Say this, then name exactly one work package:

> Read `AGENTS.md`, `docs/fyp2/README.md`, `docs/plan/CONTRACTS.md`, `docs/fyp2/CONTRACTS_FYP2.md` and
> `docs/fyp2/ENGINEERING_STANDARDS.md`. If the work touches `frontend/`, also read `docs/fyp2/FRONTEND_STANDARDS.md`.
> Then read `docs/fyp2/<stage>/<NAME>.md`. Work only on work package `<ID>`. Stop and ask me at every point the
> package marks. Do not mark it done until every satisfaction criterion is met and evidenced.

Work package IDs read `<owner>-<stage><n>`: `UM` Umar, `SH` Shahmeer, `US` Usman, `TM` the whole team; stage
`E` Early, `M` Mid, `F` Final. Example: `SH-E2` is Shahmeer's second Early package.

## Adopting the plan

1. All three owners read `MASTER_PLAN.md` and their three owner files, and agree in writing (a PR approval each).
2. Show the supervisor sections 5, 7, 9 and 12 of `MASTER_PLAN.md` at the first meeting. Record the decision on the
   human-studies change (section 12) in Form 10 and, if the supervisor asks for it, as a Form 12 change.
3. Merge this folder with `knowledge/decisions/DEC-20261214-fyp2-master-plan.md` changed from `proposed` to `accepted`.
4. Tag that commit `fyp2-start`. FYP-II work is measured from it.

## Keeping the files true

- A plan file that disagrees with the code is a defect. Fix the file in the same pull request as the code.
- When a work package finishes, tick it in the owner file with the PR link and the evidence path.
- Numbers in these files were copied from committed artefacts on 14 December 2026. The artefact is named next to
  each number. If you change a number, change it at the source first.
