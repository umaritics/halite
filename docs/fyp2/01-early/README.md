# Stage 1, FYP-II Early: complete the product

| Version | Date | Author | Status |
| --- | --- | --- | --- |
| 1.0 | 14 Dec 2026 | Team Halite (drafted with agent assistance) | Proposed |

**Window:** the winter break (from 15 December 2026 to the day before Week 1) and Weeks 1 to 4 of Spring 2027.
**Gate:** a supervisor demo in the Week 4 meeting against the checklist in section 6.
**Timeline target:** 75% ("Advanced Intelligence and Training", `docs/halite_timeline.pdf`).

## 1. What "75%" means for us

By the end of Week 4 every one of the nine modules has a working slice on staging, connected to the rest; the three
production flags that FYP-I left off are on; operator workspaces are enforced; the Academy is playable end to end;
the two open panel actions are closed. Concretely: at least 31 of 35 functional requirements met and all 35 at least
partial (master plan section 8).

## 2. Calendar

Fill in the dates on day one from the coordinator's Spring 2027 calendar.

| Period | Dates | Capacity | Focus |
| --- | --- | --- | --- |
| Break, part 1 | 15 Dec to about 31 Dec | Low (other exams, holidays) | `TM-E0`, design notes, preparation pull requests, VM calibration night |
| Break, part 2 | about 1 Jan to the day before Week 1 | About half | Tenancy, design system v2, long VM jobs, Academy foundation |
| Week 1 | | Full | Flags and migrations; outreach starts |
| Week 2 | | Full | Feature slices land |
| Week 3 | | Full | `OPEN-003` closed; integration on staging |
| Week 4 | | Full | Buffer, polish, the Early gate demo |

## 3. Team tasks

| ID | Task | Owner | When | Satisfied when |
| --- | --- | --- | --- | --- |
| `TM-E0` | Confirm Form 10 (`docs/fyp2/PANEL_ACTION_REGISTER.md`): `FIN-001` to `FIN-003` already record the FYP-I Final verbal panel comments (graph vs NoSQL, RBAC vs ABAC, temporal vs merged split); add any further comments from the result email as `FIN-004` onwards when it arrives. Meet the supervisor: show this plan, ask about ethics approval for human studies, agree the human-studies change (master plan section 12). Get the Spring 2027 calendar. Accept the plan's decision file and tag `fyp2-start` | Usman leads, all attend | First supervisor meeting; result email when it arrives | Form 10 current; decision file accepted; tag pushed; dates filled in section 2 |
| `TM-E1` | One-page design note per Must work package, written by the owner by hand: problem, method, metric, risks, the alternative rejected. The other two read it | Each owner | Before that package's first code | Notes committed under `docs/work/<name>/fyp2/` |
| `TM-E2` | Weekly cadence: Monday 20-minute milestone demo with one number; supervisor meeting with Form 10; Friday defense drill; decision diary | All | From Week 1 | Milestone log in `docs/fyp2/MILESTONES.md` updated weekly |
| `TM-E3` | Outreach: each member sends at least two new contacts a week; Usman keeps the log | All | From Week 1 | Log exists with real entries; at least 15 contacts by Week 4 |
| `TM-E4` | Early gate demo: a 15-minute walk through every module on staging, checklist in hand | All | Week 4 | Supervisor feedback recorded in Form 10 |

## 4. Order of work

The critical path runs through shared plumbing, so it goes first.

```mermaid
flowchart LR
  P1["US-E1 backend prep II<br/>Alembic, routes, CI"] --> T1
  P2["SH-E1 design system v2"] --> UI["Every new page"]
  T1["SH-E2 tenancy plumbing<br/>(flag off)"] --> T2["Each vertical scopes<br/>its own queries"]
  T2 --> T3["UM runs migration<br/>after backup"]
  T3 --> T4["TENANCY_ENFORCED=true"]
  V1["UM-E1 compute queue"] --> J["Long VM jobs<br/>J02 to J06"]
  J --> R1["UM-E2/E3 RQ1, RQ2"]
  J --> R2["US-E3 belief re-fit<br/>then live questions"]
  J --> R3["SH-E4 top-3 integrity"]
  C["US-E4 case bank"] --> A["Academy slice"]
```

## 5. Week-by-week

| When | Umar | Shahmeer | Usman |
| --- | --- | --- | --- |
| Break, part 1 | `UM-E1` compute queue, VM baseline, calibration night `J01`; `UM-E5` Aura capacity check and backup automation | `SH-E1` design system v2 starts; `SH-E2` tenancy design note | `US-E1` backend preparation II; `US-E2` model-profile decision note |
| Break, part 2 | `J02` Suite A, `J03` dense cache, `J05` ranking dumps for Usman; `UM-E6` time machine starts | `SH-E1` merged; `SH-E2` plumbing merged (flag off); `SH-E5` reliability analytics starts | `US-E4` Academy foundation; `US-E3` re-fit once `J05` lands |
| Week 1 | `UM-E2` Suite A results; `UM-E3` pre-registration; scope own queries for tenancy | Tenancy migration dry run with Umar; `SH-E3` calibrated-policy cutover | `US-E3` questions live on staging; `US-E6` outreach log and protocols |
| Week 2 | `UM-E3` 2025 run; `UM-E6` time machine on the Lab; `UM-E7` graph explorer | `TENANCY_ENFORCED=true`; `SH-E4` top-3 runs (`J06`); `SH-E5` slice live | `US-E4` Academy playable; `US-E5` scoring and feedback |
| Week 3 | `UM-E7` evidence paths; `UM-E8` status page | `SH-E3` label spot-check (`OPEN-003`); `SH-E5` export | `US-E2` grounding spot-check (`OPEN-003`); `US-E5` history |
| Week 4 | `UM-E9`, `UM-E10` closed; buffer; gate rehearsal | `SH-E7` closed with `SH-E2`; buffer; gate rehearsal | Paragraph for `FIN-003`; buffer; gate rehearsal |

## 6. Early gate checklist (Week 4)

- [ ] Every module M01 to M09 has a working slice on staging, reachable from the sidebar for the right role.
- [ ] At least 31 of 35 FRs met, all 35 at least partial; the scorecard in the master plan updated with evidence.
- [ ] `INTEGRITY_POLICY=calibrated`, `SESSION_QUESTIONS_ENABLED=true` and `TENANCY_ENFORCED=true` on staging, each
      visible in `/api/health` or `/api/ops/status`, each with a decision file and a rehearsed rollback.
- [ ] The tenant-isolation suite runs in CI over every route and reports zero cross-tenant reads.
- [ ] Form 10 `OPEN-001`, `OPEN-003`, `FIN-001`, `FIN-002` and `FIN-003` closed with evidence links (or any later
      `FIN-*` from the result email tracked with owners and due dates).
- [ ] Suite A at full size and B7 with the dense signal reported on 2025 once, with intervals and receipts.
- [ ] The Academy: a learner can start a case, ask questions, submit an answer and see evidence-linked feedback.
- [ ] Reliability analytics: repeat defects and ATA trends with export.
- [ ] Design system v2 merged; at least half of the existing pages migrated; the kit gallery has screenshots in both
      themes at four widths.
- [ ] CI: security jobs running; coverage at least 80% on the gated scope including the new packages.
- [ ] UAT plan and RQ5 protocol drafted; outreach log with at least 15 real contacts.
- [ ] Milestone log, decision diaries and Form 13 up to date.

If two or more boxes are unticked at the gate, the Should tier of the Mid stage shrinks by the same amount of work,
and the team records the rebalance in a decision file the same day.

## 7. Who waits on whom, and what they do meanwhile

| Waiting | On | Fallback while waiting |
| --- | --- | --- |
| Usman's belief re-fit (`US-E3`) | Umar's ranking dumps (`J05`) | Build the fitting pipeline on a 200-pair dump Umar produces on his laptop |
| Shahmeer's top-3 results (`SH-E4`) | VM nights (`J06`) | Implement and test the location guard on 2023 fixtures |
| Every vertical's tenancy scoping | Shahmeer's plumbing (`SH-E2`) | Write the scoped query tests first against the `for_org()` interface in the contract |
| New pages | Design system v2 (`SH-E1`) | Build logic, hooks and tests; use existing kit components; restyle after merge |
| Academy case bank (`US-E4`) | Corpus files from Umar (exist) and fault cases from Shahmeer (exist) | None needed |

## 8. Owner files

- [`UMAR.md`](UMAR.md): `UM-E1` to `UM-E10`
- [`SHAHMEER.md`](SHAHMEER.md): `SH-E1` to `SH-E7`
- [`USMAN.md`](USMAN.md): `US-E1` to `US-E6`
