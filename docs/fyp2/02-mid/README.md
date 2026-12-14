# Stage 2, FYP-II Mid / Pre-Job Fair: integrate, test, harden

| Version | Date | Author | Status |
| --- | --- | --- | --- |
| 1.0 | 14 Dec 2026 | Team Halite (drafted with agent assistance) | Proposed |

**Window:** Weeks 5 to 8. **Evaluation:** Week 8, panel and supervisor, 12 to 15 minutes, **50 marks**, Form 7, and
the decision on job-fair eligibility. **Timeline target:** 90 to 95%, a job-fair-ready product.

The handbook calls this "the most consequential evaluation in the entire FYP process". The panel asks two separate
questions: is this an integrated system that shows real engineering ownership, and is it stable, presentable and
honest enough to show to industry. Everything in this stage answers one of the two.

## 1. Calendar

| Week | Dates | Focus |
| --- | --- | --- |
| 5 | | Remaining features land; load and security test harnesses ready; UAT recruitment |
| 6 | | **Integration week:** the five cross-vertical journeys pass on staging; report v3.0 drafting; poster v2 draft |
| 7 | | Hardening: system test report, defect triage, restore and rollback rehearsals, outsider install 1, UAT and RQ5 pilots. **Feature freeze at the end of Week 7**; tag `fyp2-mid` |
| 8 | | Two timed rehearsals and one role-swapped rehearsal, backup recording, freeze on staging, the evaluation |

## 2. Team tasks

| ID | Task | Owner | Satisfied when |
| --- | --- | --- | --- |
| `TM-M1` | Integration week: run the five journeys (`US-M4`) on staging daily; fix what breaks at the seams first | All, Usman tracks | All five pass on staging two days in a row |
| `TM-M2` | Feature freeze and release: tag `fyp2-mid` with a changelog; deploy that tag; after the tag, only defect fixes reviewed by another owner | Umar | Tag pushed, staging and status page show it |
| `TM-M3` | Gate 4 release readiness: system test report with defects by severity, no open Critical, every open High with a written disposition | Usman compiles, each owner supplies | Report committed under `docs/fyp2/02-mid/` |
| `TM-M4` | Report v3.0 on the FAST LaTeX template (section 6 below) | Shahmeer collates, each owner writes their chapters | PDF compiles with no placeholder text; matches the demonstrated system |
| `TM-M5` | Poster v2: 22.5 x 34.5 inch portrait, source file and JPEG, supervisor-approved, updated with FYP-II results and the QR code to the guest workspace | Shahmeer | Supervisor approval recorded; files committed |
| `TM-M6` | Presentation deck (at most eight slides; the product carries the rest), demo script (section 3), two timed rehearsals, one with roles swapped, a recorded backup run | All | Rehearsal timings logged; recording stored |
| `TM-M7` | Form 10 (FYP-I Final rows closed or justified) and Form 13 (refreshed) | Usman, Shahmeer | Both committed the week before the evaluation |
| `TM-M8` | Job-fair pack started: CVs, project description and photos for the graduate directory, one-page handout draft | All | Drafts in `docs/fyp2/03-final/` |

## 3. Demo script (target 10 minutes of demo inside 12 to 15)

Run on the M4 against the tagged release, with staging open in a second tab as deployment evidence. A reset script
restores the demo workspaces before each run. Every step has a fallback.

| # | Time | Who | What happens on screen | Say | If it fails |
| ---: | --- | --- | --- | --- | --- |
| 0 | 0:30 | Shahmeer | Sign in as an Operator A supervisor. Home: fleet, queue, investigations, reliability alerts | The problem in one sentence; the safety boundary | Use the pre-signed-in second browser |
| 1 | 1:00 | Shahmeer | Paste a supplemental report; it links by rule; the older report turns superseded on the timeline and the graph | "History just changed, without a model" | Pre-staged report in the clipboard history |
| 2 | 0:45 | Shahmeer | Open a routed proposal in the workbench; accept with a note; the link appears; the queue counter drops | The calibrated policy and the 446-to-live-queue number | Show the dashboard numbers |
| 3 | 0:45 | Shahmeer | Reliability radar: an ATA chapter above its alert line; a chronic repeat on one tail; export the table | "Descriptive, not a forecast" | Show the exported file prepared earlier |
| 4 | 0:30 | Shahmeer | Switch to Operator B: every page changes; the status page shows the isolation suite's result | Zero cross-tenant reads, routes covered | Status page only |
| 5 | 1:00 | Umar | Evidence search on the repeat defect's symptom; open "Why this part?" path | Hybrid retrieval, the path is stored edges only | Use the saved search |
| 6 | 1:00 | Umar | The time machine on a real FAA case: the slider crosses the correction, the top answer changes | RQ3 on one case, then the aggregate rate | Pre-selected pair, fixed positions |
| 7 | 0:30 | Umar | Evaluation Lab: RQ1 and RQ2 with intervals; status page p95 under load | Numbers on the product, n and year visible | Screenshot slide |
| 8 | 1:15 | Usman | Start an investigation with thin evidence: Halite asks the best question, beliefs move, sentences are marked, hover highlights source words | Answer, ask or abstain; the RQ4 number | The saved two-turn session |
| 9 | 1:00 | Usman | Close it; open the same kind of case in the Academy as a learner; submit; the duel view | Training from the fleet's own history; RQ5 protocol | The rehearsed completed attempt |
| 10 | 1:00 | All | Break it on purpose: pull the network on the sovereign laptop and ask again; a technician tries to accept a review (refused); a cross-tenant URL returns not found; a report containing an injection line is treated as data | Robustness shown, not claimed | Each has a recorded clip |
| 11 | 0:30 | Usman | CI badge, release tag, test counts, one slide of numbers | Close | Slide |

Questions: each owner answers questions about their own act first; the role-swapped rehearsal prepares anyone to
answer about anything. Keep the handbook question bank and the airline question bank
(`03-final/JOB_FAIR_KIT.md`) open in the Friday drills.

## 4. Form 7 evidence map

| Form 7 row | Points | What we show | Where it lives |
| --- | ---: | --- | --- |
| FYP-I Final actions addressed | 10 | Form 10: every `FIN-*` row closed or justified; `OPEN-001`, `OPEN-003` closed | `docs/fyp2/PANEL_ACTION_REGISTER.md` |
| Integrated live system | 25 | All nine modules live on staging and on the M4, one story across them | Demo steps 0 to 9; status page |
| Workflow quality and robustness | 15 | Realistic operator workspaces from real FAA data; step 10; degradation table | `UM-M2` results; demo step 10 |
| Integration quality | 15 | Five cross-vertical journey tests green in CI and on staging; contracts documented | `US-M4`; both contract files |
| Code quality and deployment | 15 | Lint, coverage, modular packages, release tag, rollback rehearsed, outsider install 1 | CI; `UM-M2`, `UM-M3` |
| Testing, evaluation, risk | 10 | System test report with defects by severity; RQ1 to RQ4 against FYP-I baselines; risk register | `TM-M3`; Evaluation Lab; master plan section 15 |
| Ownership and responsible tool use | 10 | Each owner drives their act and answers on their code; Form 13; decision diaries | Form 13; `docs/work/<name>/fyp2/` |

## 5. Gate checklist: Gate 4 and job-fair readiness

**Academic readiness**
- [ ] 35 of 35 FRs met; NFR-02, NFR-05 and NFR-09 met with evidence; NFR-08 plan approved by the supervisor.
- [ ] Five cross-vertical journeys pass in CI and on staging.
- [ ] RQ1 to RQ4 results on 2025 with intervals and receipts, each beside its FYP-I baseline; RQ5 protocol frozen
      and piloted.
- [ ] System test report: no open Critical, every open High with a disposition.
- [ ] Load test: p95 at most 500 ms on non-generation endpoints under the agreed load, error rate under 1%.
- [ ] Security test report: isolation suite, dependency and secret scans, ZAP baseline, LLM abuse tests; no open
      High finding.
- [ ] Restore and rollback rehearsed with measured times.
- [ ] Report v3.0 compiled and matching the demonstrated system; Forms 10 and 13 current.

**Public readiness**
- [ ] The demo runs twice in a row without intervention on the M4, and once on staging.
- [ ] Every page passes the frontend definition of done in both themes at 1280 x 720.
- [ ] Every member can give the 30-second and 2-minute explanation of their part to a non-specialist.
- [ ] Poster v2 approved; guest workspace and QR code working (or the QR removed from the poster).
- [ ] Nothing on screen overstates: scores called scores, descriptive statistics labelled, proxies declared.

## 6. Report v3.0 (the updated report for the Pre-Job Fair)

Build on the FYP-I Final LaTeX project (`docs/fyp1-final/latex/`), copied to `docs/fyp2/02-mid/report/`, compiled
with `tectonic`, never hand-edited as PDF, never containing placeholder text. Changes from the FYP-I Final report:

| Chapter | Change |
| --- | --- |
| Front matter | Version 3.0 document control; updated abstract and executive summary |
| 3 Iteration plan | FYP-I Final feedback and actions; Iteration 3 (Early) and Iteration 4 (Mid) plans and progress against plan |
| 4 Requirements | Traceability matrix updated: every FR and NFR to design, code and test, with status; recorded extensions |
| 5 Design | Updated architecture with tenancy, Academy, analytics and deployment profiles; design evolution with reasons |
| 6 Iterations | Iterations 3 and 4: what was built, algorithms (time machine, reliability alerts, Academy scoring), user manual updates |
| 7 Testing | System test report summary, load and security results, journey tests, defects and fixes, RQ results with intervals |
| 8 Management | Commit and milestone evidence for FYP-II, risks, outreach summary, tool disclosure |
| 9 Remaining plan | UAT and RQ5 main study, job fair, final handover |
| Appendices | Form 10, Form 13, receipts index |

## 7. Week-by-week

| Week | Umar | Shahmeer | Usman |
| --- | --- | --- | --- |
| 5 | `UM-M1` load scripts and first run; `UM-M3` sovereign bundle | `SH-M3` PDF and DOCX intake; `SH-M1` agreement sample drawn | `US-M1` assessment and case-review modes; `US-M4` journeys written |
| 6 | `UM-M1` fixes and rerun; `UM-M4` error analysis | `SH-M1` agreement study; `SH-M2` governance pages | `US-M4` journeys green; `US-M5` security tests |
| 7 | `UM-M2` restore and rollback rehearsals; `UM-M3` outsider install 1; tag | `SH-M4` UI quality sweep; poster v2; report collation | `US-M2` RQ5 pilot; `US-M3` UAT pilot; system test report |
| 8 | Rehearsals; staging freeze | Rehearsals | Rehearsals; Forms 10 and 13 |

## 8. Owner files

- [`UMAR.md`](UMAR.md): `UM-M1` to `UM-M5`
- [`SHAHMEER.md`](SHAHMEER.md): `SH-M1` to `SH-M5`
- [`USMAN.md`](USMAN.md): `US-M1` to `US-M6`
