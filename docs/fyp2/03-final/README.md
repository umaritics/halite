# Stage 3, job fair and FYP-II Final: validate, accept, hand over

| Version | Date | Author | Status |
| --- | --- | --- | --- |
| 1.0 | 14 Dec 2026 | Team Halite (drafted with agent assistance) | Proposed |

**Window:** Weeks 9 to 17. **Job fair:** Weeks 12 to 14. **Evaluation:** Week 15, supervisor only, 10 to 12 minutes
plus the final report, **50 marks** (42.5 demo and defense on Form 8, 7.5 report on Form 9). **Deliverables:** Week 17
(18 at the latest). **Timeline target:** 100%.

**No new scope.** The handbook allows no change request at the FYP-II Final, and the proposal promised no new modules
after the Mid. After the Mid we fix defects, close panel actions, run the studies, polish, and act on job-fair
feedback. Anything else is recorded as future work.

The Final is a closure conversation, not another gate. The supervisor asks whether each of us can give an honest,
substantiated account of what the system does and does not do, what we personally built and understood, and what we
would do differently, and whether the report says the same.

## 1. Calendar

| Week | Dates | Focus |
| --- | --- | --- |
| 9 | | Mid panel actions into Form 10 within 48 hours; re-evaluation preparation only if the Mid was not passed; RQ5 and UAT main sessions start |
| 10 | | Studies continue; panel actions closed; job-fair kit rehearsed |
| 11 | | Studies finish; final reproducibility run (`J15`); **final numbers frozen** |
| 12 to 14 | | Job fair; expert walkthroughs with visitors who agree; report v4.0 drafted |
| 14 | | Outsider install 2; handover package; punch list |
| 15 | | FYP-II Final |
| 16 to 17 | | Corrections from the Final; deliverables submitted |

## 2. Team tasks

| ID | Task | Owner | Satisfied when |
| --- | --- | --- | --- |
| `TM-F1` | Mid panel comments into Form 10 as `MID2-*` rows within 48 hours; each closed or justified before the Final | Usman | Every row has a status and an evidence link |
| `TM-F2` | Job fair, run from `JOB_FAIR_KIT.md` | All | Booth staffed every slot; feedback logged; follow-ups sent within a week |
| `TM-F3` | Final numbers: every research table regenerated from a clean checkout and frozen; RQ1 to RQ5 answered in plain words with limits | Each owner; Umar runs `J15` | Results files and receipts committed; the Lab and Research pages read them |
| `TM-F4` | Report v4.0 (section 5) | Shahmeer collates, each owner writes their chapters | Compiles on the FAST template; signed by the supervisor; matches the delivered system |
| `TM-F5` | Final demo and reflective accounts (sections 3 and 4) | All | Two timed rehearsals; each account written by its member |
| `TM-F6` | Gate 5: handover package and signed punch list (section 7) | Umar leads | Package committed; punch list signed by all three and the supervisor |
| `TM-F7` | Final deliverables (section 8) | Shahmeer submits, all check | Submitted by Week 17 with the supervisor's approval |

## 3. Final demo (10 to 12 minutes)

A tighter version of the Mid story on the final release, then the reflective accounts.

| # | Time | Who | What happens |
| ---: | --- | --- | --- |
| 1 | 1:00 | Shahmeer | What changed since the Mid: panel actions closed, UAT and RQ5 done, job-fair feedback acted on |
| 2 | 1:30 | Shahmeer | A new report rewrites history; reliability radar; operator switch |
| 3 | 1:30 | Umar | Time machine; Evaluation Lab with final RQ1 to RQ3; status page with load and isolation results |
| 4 | 1:30 | Usman | Investigation with a question and grounded sentences; the Academy duel; RQ4 and RQ5 results |
| 5 | 0:30 | All | Pull the cable on the sovereign laptop |
| 6 | 1:00 | Usman | UAT: participants by category, SUS, acceptance decisions in their words, what proxies cannot show |
| 7 | 3:00 | Each, one minute | Reflective account (section 4) |

## 4. The reflective account (each member, written by that member)

The Final asks each of us for an honest account across the whole two-semester lifecycle. Each member writes their own
in `docs/work/<name>/fyp2/REFLECTION.md`, from their decision diary. No agent writes it. Answer, in this order:

1. What I owned, from data to screen to result, with the commits and pull requests that show it.
2. Two decisions I made, the alternative I rejected each time, and whether I would decide the same now.
3. What the tools did (agents, models, libraries) and what I added, changed, rejected or verified beyond them.
4. What the evaluation revealed about my part's limits, with the number.
5. Something I did not fully understand or could not finish, and what I would need to.
6. What I would do differently if I started again.

## 5. Report v4.0

Continue from report v3.0 (`docs/fyp2/02-mid/report/`), copied to `docs/fyp2/03-final/report/`. The handbook's FYP-II
Final report adds package and deployment diagrams, the repository, and the configuration, setup and tool manual to the
FYP-I contents, plus a user manual.

| Form 9 criterion | Points | What the report shows | Chapter |
| --- | ---: | --- | --- |
| Report matches final system | 5 | Every feature described runs in the tagged release; pending items marked | All; checked by the person who did not write it |
| Problem, research context, contribution | 10 | The thesis, the four characteristics with evidence, the contribution, honest limits | 1, 2 |
| Traceability | 15 | Every FR and NFR to design, code module and test, with final status; recorded extensions and changes | 4 |
| Implementation architecture and reproducibility | 20 | Architecture, package and deployment diagrams; setup, configuration, data and model pipeline; deployment profiles; one command per results table | 5, 6, appendices |
| Testing and validation results | 20 | Unit, contract, journey, load, security, accessibility and usability results with numbers; defects and fixes | 7 |
| Evaluation against baseline | 20 | RQ1 to RQ5 with baselines, intervals, ablations and failure analysis; UAT acceptance | 7, new chapter "Evaluation" |
| Tool use, ethics, limitations, future work | 10 | Form 13; ethics and consent; a substantive limitations section; future work that follows from the limits | 8, 10 |

Rules: compile with `tectonic`, never hand-edit the PDF, no placeholder text, every number copied from a committed
file, the user manual written for an airline engineer, not for us.

## 6. Form 8 evidence map

| Form 8 criterion | Points | What we show |
| --- | ---: | --- |
| FYP-II Mid actions addressed | 5 | Form 10 `MID2-*` rows closed with evidence |
| Final functionality and completeness | 25 | All nine modules; 35 of 35 FRs; the demo |
| Integration, reliability, deployment | 15 | Journeys green; degradation table; restore and rollback runbooks; outsider install 2 |
| Technical contribution and complex problem solved | 15 | The four characteristics with evidence; RQ answers; what is ours versus what tools supply |
| Testing, validation, evaluation results | 20 | System test, load, security and UAT reports; RQ1 to RQ5 |
| Code quality, security, maintainability, reproducibility | 10 | CI, coverage, security report, one-command results, the handover package |
| Individual defense and tool accountability | 10 | Reflective accounts; each member walks through their own code on request |

## 7. Gate 5: handover package and punch list

The package lives in `docs/fyp2/03-final/HANDOVER.md` with links:

- Source at the `fyp2-final` tag; build and run instructions for each deployment profile.
- Dependencies with versions and licences (backend, frontend, models, fonts, datasets, with the FAA data licence note).
- Credentials handling: which secrets exist, where they live, how to rotate them (no secret values).
- Operations: backup, restore, rollback and degradation runbooks; the compute runbook.
- Results: how to reproduce every table, with commands and receipts.
- Known limitations and future work, matching the report.
- **Outsider install 2:** someone outside the team installs and operates Halite in a target-like environment (the VM
  or a clean machine) using only the package, and completes the UAT tasks T1 and T2. Record the time and every issue.
- **Punch list:** anything unfinished, with owner and reason, signed by the three of us and the supervisor.

## 8. Final deliverables (Week 17)

| Deliverable | Contents | Owner |
| --- | --- | --- |
| Report | Final report PDF (signed, plagiarism-checked) and the final presentation deck | Shahmeer |
| References | Articles, tool and dataset information cited in the report | Each owner for their chapters |
| Code | The complete repository at the `fyp2-final` tag | Umar |
| Demonstration | The running system and a README with software and hardware requirements and run steps; the user manual | Umar, Usman |
| Poster | Final poster source file and JPEG | Shahmeer |
| Other | Forms 10 and 13, UAT report, RQ5 report, system and security test reports, the outreach summary | Usman |

## 9. Owner files

- [`UMAR.md`](UMAR.md): `UM-F1` to `UM-F4`
- [`SHAHMEER.md`](SHAHMEER.md): `SH-F1` to `SH-F4`
- [`USMAN.md`](USMAN.md): `US-F1` to `US-F4`
- [`JOB_FAIR_KIT.md`](JOB_FAIR_KIT.md): the booth, the pitch at four lengths, the question banks
