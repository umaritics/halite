# Halite Master Plan, FYP-II: from research prototype to airline-grade product

| Version | Date | Author | Status |
| --- | --- | --- | --- |
| 1.0 | 14 Dec 2026 | Team Halite: Muhammad Umar, Shahmeer Atif, Muhammad Usman Al Haq (drafted with agent assistance) | Proposed |

## 1. Read this first

This document decides what Halite becomes by the end of the 8th semester, who builds each part, how each part is
proven, and in which week. If a task is not in here or in a stage file, it is not planned. If this document and an
older plan disagree, this one wins for FYP-II. The FYP-I contracts (`docs/plan/CONTRACTS.md`) still hold.

Four rules carry over from FYP-I, because they worked:

1. **One owner per vertical.** The owner ships that feature's data, backend, screens, tests, numbers and report
   chapter. Nobody waits on a teammate to finish their own feature.
2. **Contracts before code.** Verticals meet only at written interfaces. Changing one needs all three owners.
3. **A claim needs a number.** Every result is measured on a fixed dataset or with named participants, with its
   interval or its sample size. A screenshot is not evidence.
4. **Every result gets a screen.** A finding that lives only in a JSON file earns nothing in a live evaluation.

Three rules are new, because FYP-II grades different things:

5. **Integrated beats isolated.** The Pre-Job Fair panel scores one connected system. A feature that does not
   flow into the others counts for little.
6. **Real people, real acceptance.** User acceptance testing is required, and its plan must exist by the Mid.
7. **Ready for strangers.** Someone outside the team must be able to install, run and use Halite from our documents.

## 2. Where Halite stands on 14 December 2026

The FYP-I Final is done. The product loop runs end to end on staging, and every vertical has a measured result on
held-out 2025 FAA data. What remains is the half of the proposal that FYP-I deliberately deferred, plus the
hardening an outside organisation would demand.

| Area | Works today | Open going into FYP-II |
| --- | --- | --- |
| Data and graph | 2,079 FAA reports on 118 aircraft in Neo4j Aura; Part, System and AircraftModel nodes (300, 159, 13); coded FAA fields backfilled (2,079 of 2,079, 8,316 fields). Offline corpus: 196,424 reports, 2023 to 2025 | No tenant field on graph data. Staging holds about 1% of the offline corpus. The 2,000-query Suite A benchmark has never run at full size (Form 10 `OPEN-001`) |
| Retrieval and ranking (V1) | `hybrid_v2` (B7) serves staging. On 2025 (n = 141), B7 reaches 33.3% top-1 [26.2, 41.8] and 51.8% top-5, against 20.6% and 40.4% for the FYP-I best (B5). Source: `backend/evaluation/artifacts/b7_test_2025.json` | Dense embeddings never built over the full corpus. Graph signal (B4) is weak (5.7% top-1). 56.7% of misses are a symptom-to-root-cause gap (`docs/work/umar/error_analysis_2025_b2_classified_draft.md`) |
| Record integrity (V2) | Citation rule R1 at 96.6% precision and 91.7% recall on masked 2025, against 62.9% and 80.9% for `phi4-mini`. Fitted confidence ECE 4.6% against 33.5% for the hand-weighted score. Staging dry-run cut the review queue from 446 to 84. Source: `docs/work/shahmeer/RECORD_INTEGRITY_EVIDENCE.md` | Calibrated policy is off on staging (`INTEGRITY_POLICY=handweighted`). Only the top candidate is classified. No human reviewer-agreement study. AI-rater audits not human spot-checked (`OPEN-003`) |
| Investigation sessions (V3) | Server-side sessions, answer/ask/abstain policy, information-gain questions, sentence grounding with source-word highlights, printable report. On 2025, 71.43% top-1 among answered cases against 19.75% with abstention off. Source: `docs/fyp1-final/DECISION_LAYER_DESIGN.md` | Live questions off on staging (`SESSION_QUESTIONS_ENABLED=false`) because beliefs were fitted for the older ranker. Grounding thresholds not human-signed. Technician Academy (M07) not started |
| Platform | Login, invite-only onboarding, three roles, PostgreSQL audit events, CI with Ruff, 80% coverage gate, E2E checks, CI-gated staging deploys. 1,043 backend tests at 81.72% coverage and 359 frontend tests at FYP-I Final | Graph tenancy (FR-04, NFR-05). PDF intake (FR-09). Analytics export (FR-32). No load test, no security test report, no rehearsed restore, no outsider install. No PostgreSQL migration tool |
| Interactive model | Gemini Flash answers chat on staging when `GEMINI_API_KEY` is set; `phi4-mini` on the VM classifies; `qwen2.5:7b` measured on the M4 (16.30 s mean prose) | An airline will not send private records to a public cloud model. There is no deployment profile that guarantees nothing leaves the premises |

Scorecard at FYP-I Final (`docs/fyp1-final/latex/chapters/chapter4_requirements.tex`): 27 of 35 functional
requirements met, 4 partial (FR-04, FR-09, FR-10, FR-32), 4 deferred (FR-28 to FR-31, the Academy). Non-functional:
8 of 10 met, NFR-05 partial, NFR-08 (usability testing) scheduled for FYP-II.

Open panel actions carried into FYP-II (`docs/fyp2/PANEL_ACTION_REGISTER.md`): `OPEN-001` Suite A at full size
(Umar, due FYP-II Mid), `OPEN-003` human spot-checks of AI-rater audits (Shahmeer and Usman, due Week 3),
`INT-004` partly done. Verbal comments at the FYP-I Final are already recorded as `FIN-001` (graph vs other NoSQL,
Umar, `UM-E9`), `FIN-002` (RBAC vs ABAC, Shahmeer, `SH-E7`) and `FIN-003` (temporal vs merged split, Umar lead,
`UM-E10`). Any further comments in the result email become `FIN-004` onwards when it arrives (`TM-E0`).

## 3. What the university grades in FYP-II

Source: FAST BS FYP Handbook 2026, 3rd edition (`docs/BS-FYP-Handbook-2026_DRAFT.pdf`), Appendix A stages 3 and 4,
Appendix B Forms 7 to 13, Appendix C sections C.5 and C.13. No FYP-II handbook has been issued yet. The patterns below
held across the proposal, the FYP-I Mid rubric guide and the FYP-I Final, so we plan to them and adjust when the
coordinator publishes the FYP-II guide.

| Stage | Week | Evaluator | Weight | Our internal name |
| --- | --- | --- | --- | --- |
| FYP-II Early | Week 4 (internal) | Supervisor, weekly meeting | Not graded; the timeline's 75% milestone | Complete the product |
| FYP-II Mid / Pre-Job Fair | Week 8, 12 to 15 min | Panel and supervisor | **50 marks**, and the job-fair gate | Integrate, test, harden |
| Re-evaluation | Week 9 | Full panel | Only if the Mid fails | Avoid it |
| Job fair | Weeks 12 to 14 | Industry visitors | Missing it costs up to 30% of FYP-II marks | Pitch to airlines |
| FYP-II Final | Week 15, 10 to 12 min plus report | Supervisor only | **50 marks**: 42.5 demo and defense, 7.5 report | Validate, accept, hand over |
| Final deliverables | Week 17 (18 at the latest) | Committee | Grades withheld without them | Hand over |

### 3.1 Form 7, FYP-II Mid (100 points, scaled to 50)

| Criterion | Points | What the panel must see | Lead |
| --- | ---: | --- | --- |
| FYP-I Final actions addressed | 10 | Form 10 with every carried row closed or justified, each with an evidence link | Usman |
| Integrated live system | 25 | All nine modules live and connected. "No demo video only" | All |
| Product workflow quality and robustness | 15 | Realistic scenarios, not hidden demo data. Fails gracefully when pushed | Each owner on their pages |
| Integration quality across modules | 15 | Coherent data and control flow across verticals; managed interfaces | All, with the cross-vertical journey tests (`US-M4`) |
| Code quality, maintainability, deployment evidence | 15 | Modular, readable, reproducible, deployable with documented setup | Usman CI, Umar deploy, Shahmeer frontend |
| Testing and evaluation evidence, risk handling | 10 | Integration tests, validation results, known bugs with mitigation, comparison against FYP-I baselines | Each owner; system test report by Usman |
| Individual ownership and responsible tool use | 10 | Each member explains owned modules; tools and models disclosed and defended | Each member |

The panel also decides **job-fair eligibility** on two separate questions: is it academically sound, and is it
stable, presentable and honest enough to represent the university to industry. We plan for both.

### 3.2 Forms 8 and 9, FYP-II Final

Form 8 (demo and defense, 100 points scaled to 42.5): Mid actions addressed 5, final functionality and completeness
25, integration, reliability and deployment 15, technical contribution and complex problem solved 15, testing,
validation and evaluation results 20, code quality, security, maintainability and reproducibility 10, individual
defense and tool accountability 10. A "best FYP" nomination box sits on this form.

Form 9 (report, 100 points scaled to 7.5): report matches final system 5, problem, research context and contribution
10, requirements to design to code to test traceability 15, implementation architecture and reproducibility 20,
testing and validation results 20, evaluation against baseline 20, tool use, ethics, limitations and future work 10.

The Final is a supervisor-only closure conversation. The supervisor looks for an honest account: what the system
does, what it does not do, what each person built and understood, what the evaluation revealed and what we would
do differently. A student who states clearly what they did not fully understand scores better than one who claims
complete mastery.

### 3.3 Rules that shape this plan

- **Caps.** No live system at a demo stage caps demo marks at 40%. A core feature that is mainly a ready-made API caps
  contribution at 50%. Undisclosed core GenAI use zeroes the tool-use item. A member who cannot explain claimed work
  takes a personal multiplier of 0.85, 0.70, 0.50 or 0.00 (Form 11). Polished diagrams without reasoning cap design
  marks at 50%.
- **Gate 4, release readiness (Mid):** committed scope integrated; system testing complete; non-functional criteria
  measured against targets; evaluation running against the baseline; failure and edge cases exercised deliberately;
  a system test report with a defect list by severity, no open Critical defect, every open High defect with an
  approved disposition; deployment and rollback plans rehearsed, not described.
- **Gate 5, final acceptance:** a deployable, documented system installed and operated by someone outside the team;
  acceptance testing completed; evaluation with limitations and failure analysis; a handover package (source, build
  and run instructions, dependencies, licences, credentials handling, known limitations, future work); a signed
  punch list for anything left.
- **User acceptance testing** is required for every project, evidenced at the Final, planned by the Mid. When real
  users cannot be reached, domain experts or declared proxies are allowed, with what that can and cannot show.
- **Change control.** One bounded change request may be issued at FYP-II Mid. No new scope at FYP-II Final. Removing
  a committed requirement silently is not acceptable; deferring it with a record is.
- **Every document carries a document control block** (version, date, author, status) and evolves by version.
- **Steady commits.** Sudden code volume before an evaluation is a named red flag. One demonstrable milestone a week.

## 4. The thesis, and what FYP-II must prove

The approved problem statement stays exactly as defended:

> How can a diagnostic system identify, rank and explain plausible fault hypotheses from heterogeneous, temporally
> evolving and possibly contradictory maintenance records, while preserving evidence provenance and avoiding
> unsupported high-confidence conclusions?

FYP-I answered it in three sub-problems, one per owner. FYP-II adds the fourth clause the proposal always promised:
**the same evidence must teach**. A closed investigation becomes a training case, and the question-selection
mathematics that guides a technician also scores a learner.

| Sub-problem | Owner | FYP-I result | What FYP-II must add |
| --- | --- | --- | --- |
| Find and rank (RQ1 to RQ3) | Umar | B7 beats every FYP-I baseline on 2025 | RQ1 on Suite A at full size; dense signal over the full corpus; the as-of "time machine" that shows RQ3 on one real case; latency under load |
| Keep the record true | Shahmeer | A rule beats the model on announced corrections; fitted confidence is honest | Calibrated policy live; top-3 candidates; human reviewer agreement; the system learning from supervisors; tenancy so each operator's records stay its own |
| Decide and explain (RQ4) | Usman | Abstention removes most unsupported answers | Beliefs re-fitted for B7 and live questions on; human-signed grounding; model profiles |
| Teach (RQ5) | Usman | Not started | The Technician Academy, and a measured learner study |

### 4.1 The four characteristics we claim

The handbook advises four well-supported characteristics over nine asserted ones. Each now has FYP-II evidence.

| Characteristic | Why it holds for Halite | FYP-II evidence that shows it |
| --- | --- | --- |
| Conflicting requirements | Find more corrections against wrongly hiding a valid report; answer more often against answering without support; model quality against a CPU-only, data-sovereign budget | The risk-coverage curve with the live operating point; the accuracy-coverage curve after re-fit; the sovereign profile's latency against the cloud profile's |
| No obvious solution | No standard method ranks faults while accounting for corrected evidence, so we built baselines and compared | Seven retrieval methods on two suites; rule against model on integrity; information gain against random and model questions |
| Interdependence | A wrong correction link misleads the ranker; an uncalibrated ranker makes abstention meaningless; closed cases feed the Academy | Cross-vertical journey tests; the belief re-fit forced by the ranker change (a real interdependence we hit and handled) |
| Ill-defined cause | FAA data does not confirm root causes; ground truth is partial and constructed | Human agreement studies (reviewer kappa, grounding spot-checks); the Academy uses only cases with a stated finding |

### 4.2 Research questions at the end of FYP-II

| RQ | Question (proposal 4.3) | Evidence by Mid | Final evidence |
| --- | --- | --- | --- |
| RQ1 | Does graph-constrained retrieval find relevant cases better than keyword retrieval? | Suite A, 2,000 queries, B2 against B4 and the hybrids, 2025 with intervals (`UM-E2`) | Same, plus error analysis on Suite A misses |
| RQ2 | Does hybrid graph and semantic retrieval rank fault evidence better than semantic retrieval alone? | B3 against B5 and B7, and B7 with the full-corpus dense signal, pre-registered on 2024 (`UM-E3`) | Final ablation table (`UM-M4`) |
| RQ3 | Does correction-aware retrieval reduce misleading historical recommendations? | FYP-I result, plus the time machine on every 2025 pair (`UM-E6`) | Misleading-top-answer rate with demotion on and off, with intervals |
| RQ4 | Can uncertainty-aware abstention reduce unsupported suggestions? | Re-fitted for B7, tested once on 2025 (`US-E3`) | Same, plus the human-signed grounding rate |
| RQ5 | Can case-based interactive training improve learner performance on held-out scenarios? | Protocol pre-registered, pilot run (`US-M2`) | Main study with declared participants, effect size with interval (`US-F2`) |

A negative result is a result. If a method does not beat its baseline, we report it with the error analysis.

## 5. Who we build for now: airline maintenance

FYP-I proved the method on public FAA data. FYP-II shapes the product so an airline's engineering department would
take a pilot seriously. That means designing around their work, not around our research.

### 5.1 The people and their day

| Person in an airline | What they do | What Halite gives them | Module |
| --- | --- | --- | --- |
| Line maintenance technician | Clears a defect before the next departure, often at night, often on a tablet | Past cases for this symptom on this tail and type, which of them were later corrected, and one question that narrows it fastest | M04, M02 |
| Maintenance control / technical services engineer | Supports troubleshooting across the fleet, watches repeat defects | Fleet-wide evidence search, open cases waiting for a follow-up report, the investigation report to attach to the defect | M04, M05, M08 |
| Reliability engineer | Runs the monthly reliability review by ATA chapter, chases repeat and chronic defects | Repeat-defect monitor, ATA chapter trends with alert lines, exportable tables for the reliability meeting | M08 |
| Technical records / quality | Keeps the record correct and auditable | Correction links with provenance, review queue, audit trail, data export | M05, M09 |
| Training instructor | Brings new technicians up to speed on the fleet's real faults | Academy cases built from the fleet's own corrected history, scored on reasoning, not only on the answer | M07 |
| IT and security | Approves where data lives and who sees it | Operator workspaces, role-based access, a sovereign deployment profile with no external calls, health and audit pages | M01, M09 |

### 5.2 What an airline will ask before a pilot, and our answer

| Their question | Our answer, and the work package that makes it true |
| --- | --- |
| "Where does our data go?" | Nowhere, in the sovereign profile: local model, local database, no outbound calls, shown on the status page (`UM-M3`, `US-E2`) |
| "Can another operator see our records?" | No. Every record carries its operator's workspace, every query is scoped, and a security suite proves zero cross-tenant reads (`SH-E2`, `US-M5`) |
| "Does it speak our language?" | ATA chapters and JASC codes throughout, tail numbers, MEL-style wording in reports, our fleet types (`SH-E5`, `FRONTEND_STANDARDS.md`) |
| "Will it tell my technician to replace the wrong part?" | It shows evidence, not orders. It asks or abstains when evidence is thin, marks every unsupported sentence, and never approves a repair (`US-E3`) |
| "Can it get our existing data in?" | CSV import today; typed and PDF reports with per-field checks (`SH-M3`) |
| "How do we know it works?" | Held-out evaluation on 196,424 real FAA reports, human agreement studies, and a usability study with SUS scores (`HUMAN_STUDIES.md`) |
| "What does it cost to run?" | A 4-vCPU, 8 GB server runs the sovereign profile; measured in the install trial (`UM-M3`) |

### 5.3 Industry framing we can defend

- **The thesis is an airline problem.** In 314 of the 981 FAA correction pairs (32%), the part named in the first
  report was not the part finally found, and in 375 more the first report named no part at all
  (`docs/plan/CONTRACTS.md` section 4.4). A system that serves the first report as an answer sends a technician to
  the wrong part. Airlines know this cost as unjustified removals and repeat defects.
- **We do not replace their maintenance information system.** Systems such as AMOS or TRAX keep records and plan
  work. Halite reads those records and adds diagnostic memory: which history still stands, and what it suggests.
  Any claim about a named product must come from its public documentation, cited.
- **Industry cost figures need a source.** If a slide quotes the cost of removals or delays, cite a published source
  (for example an IATA or manufacturer figure) or leave it out. Never estimate one ourselves.
- **FAA operator codes.** Report numbers begin with the operator's code (staging: `AALA` 1,695 reports on 115
  aircraft; `SWIA`, `VNAA`, `DALA` about 115 to 153 each). We use them to build realistic operator workspaces, shown
  as "Operator A, B, C" with a note that the data is public FAA data and implies no affiliation.

## 6. The story we tell

Every presentation, poster, report chapter and booth conversation tells the same story, at the length the listener
has time for. The job-fair kit (`03-final/JOB_FAIR_KIT.md`) holds the 10-second, 30-second, 2-minute and 5-minute
versions and the question bank.

**The one sentence.** Halite is a maintenance memory that knows which past repairs were later proven wrong, so a
technician sees what history really supports, and is told plainly when it supports nothing.

**The pitch.** Every maintenance archive contains repairs that were later proven wrong. Search engines and chatbots
serve those old answers with full confidence. Halite remembers what history corrected. It links each correction to
the report it replaces, ranks causes using only evidence that still stands, backs every sentence with a record you
can open, asks a question or says "not enough evidence" when the history is thin, and turns every solved case into
training for the next technician. It runs inside the airline, on its own server, with no data leaving the building.

**Each owner explains their part in the same five steps:**

1. The problem in the airline's words.
2. Why it is hard (one of the four characteristics, with the example from our data).
3. What we built, and the alternative we rejected.
4. The number that shows it works, with its interval or sample size.
5. The limit we admit.

| Owner | The problem in their words | The hard part | The number | The limit we admit |
| --- | --- | --- | --- | --- |
| Umar | "Show me past cases like this one, but not the ones that turned out wrong" | The answer is often absent from the first report; a correction repeats its original, so naive search leaks the answer | B7 33.3% top-1 against 20.6% for the FYP-I best, 2025 held-out, n = 141 | Top-1 is still one in three; most misses are symptom-to-root-cause gaps the text cannot close |
| Shahmeer | "Which of these reports can I still trust?" | A false link silently hides a valid report; a missed link only leaves things as they were | Review queue 446 to 84 in the staging dry-run at a stated false-link bound | Unannounced corrections remain hard for a 3.8B model; humans stay in the loop |
| Usman | "Tell me what you know, ask me what you need, and say so when you do not know" | Scores are not probabilities; fluent text is not supported text | 71.43% top-1 when Halite answers, against 19.75% when it must always answer | It answers less often; that is the price of being right when it does |

**What Halite is not.** It does not approve repairs, certify airworthiness, authorise release to service or replace
a licensed engineer. Approved maintenance documentation and qualified personnel remain authoritative. This sentence
appears in the product, the report, the poster and the pitch.

## 7. Ownership in FYP-II

The three verticals stay. Each owner keeps their FYP-I vertical and takes the deferred modules that grow from it, so
nobody inherits code they have never read.

| Owner | Vertical | FYP-II headline | New modules and duties | Main machine |
| --- | --- | --- | --- | --- |
| **Muhammad Umar** | V1 Retrieval and Ranking | RQ1 to RQ3 closed at full size; the time machine; the graph explorer; Halite proven under load and installable by a stranger | M03 graph explorer and evidence paths; M09 system status, dataset and model versions; performance and load testing; backup, restore and rollback rehearsal; deployment profiles (production-style, sovereign, guest); **compute steward: every overnight job runs on his VM** | HP laptop, plus the VM |
| **Shahmeer Atif** | V2 Record Integrity | Calibrated integrity live; the system learns from supervisors; every operator's data isolated; a reliability view an airline would use | M01 tenancy (FR-02, FR-04, NFR-05); M08 reliability analytics and export; M06 PDF and typed-report intake; M09 audit log and data export; design system v2 and the UI quality bar; poster; report collation | MacBook Air M4 |
| **Muhammad Usman Al Haq** | V3 Investigation Sessions | Live questions on a re-fitted ranker; human-signed grounding; the Technician Academy and RQ5 | M07 Academy (FR-28 to FR-31); model profiles and adapter; user acceptance testing and the learner study (lead); CI, security testing in CI, system test report; Form 10 | Asus Vivobook |

### 7.1 Shared duties

| Duty | Owner |
| --- | --- |
| Staging VM, deploys, graph backups and migrations, corpus builder, **overnight compute queue** | Umar |
| Backend preparation, CI quality and security jobs, `requirements.txt`, Form 10, system test report, UAT coordination | Usman |
| Frontend preparation, design system, application shell, report collation (LaTeX), Form 13 collation, poster | Shahmeer |
| Outreach to airlines and maintenance organisations | All three, logged by Usman (`HUMAN_STUDIES.md` section 6) |

### 7.2 Compute: why every long job goes to Umar's VM

The VM (4 vCPU, about 8 GB RAM, about 76 GB disk, no GPU) runs unattended all night. The M4 is fast but is a laptop
that should not run on battery overnight and is the live demo machine; the Asus is too slow for model work. In FYP-I
some long jobs sat on Shahmeer's and Usman's machines although they were meant for the VM. In FYP-II the rule is:

- **Any job expected to run longer than about 45 minutes, or overnight, runs on the VM through Umar's queue.**
- The requesting owner writes the job card and the script and owns the result. Umar schedules, runs and returns a
  receipt. He does not edit their code. The protocol is in `COMPUTE_RUNBOOK.md`.
- Attended interactive model work (model comparisons, demo rehearsals) stays on the M4. Development and unit tests
  stay on each owner's laptop.
- The VM also serves staging. Batch jobs get about 2.5 GB RAM and 1.5 CPUs while staging runs, because the API,
  PostgreSQL and Ollama containers reserve the rest (`docker-compose.vm.yml`: 512 MB, 256 MB and 4 GB).

### 7.3 Balance check

Across FYP-II each owner has research, backend, frontend, tests and human-judgement work (labels, error analysis,
thresholds, study decisions), as the handbook's test for substantial responsibility requires. Shahmeer's load is the largest (tenancy, analytics, design system), so two
items moved to others: CI security testing went to Usman and the system status page went to Umar. If any owner's
Must tier is more than a week late at the Week 4 gate, the team rebalances that day and records it in a decision file.

## 8. Scope scorecard by stage

We count the proposal's 35 functional requirements, 10 non-functional requirements and 13 objectives. Airline-grade
additions that go beyond the proposal are recorded as **extensions**, never absorbed silently (handbook C.5.3).

| Requirement | FYP-I Final | Closed by | Early (Week 4) | Mid (Week 8) | Final |
| --- | --- | --- | --- | --- | --- |
| FR-04 cross-tenant access | Partial | `SH-E2`, `US-M5` | Met | Met, security suite | Met |
| FR-09 report formats | Partial | `SH-M3` | Partial | Met (CSV, form, text, PDF, DOCX) | Met; OCR stated as not supported or measured |
| FR-10 extraction | Partial | `SH-M3` | Partial | Met, with field-level precision and recall | Met |
| FR-32 fault trends (with export) | Partial | `SH-E5` | Met | Met | Met |
| FR-28 start a training case | Deferred | `US-E4` | Met | Met | Met |
| FR-29 record learner steps | Deferred | `US-E4` | Met | Met | Met |
| FR-30 evidence-linked feedback | Deferred | `US-E5` | Partial | Met | Met |
| FR-31 completion history | Deferred | `US-E5` | Partial | Met | Met |
| NFR-02 p95 at most 500 ms under agreed load | Met offline | `UM-M1` | Met offline | Met under load | Met |
| NFR-05 zero cross-tenant reads | Partial | `SH-E2`, `US-M5` | Met | Met | Met |
| NFR-08 SUS measured in UAT | Planned | `US-F1` | Plan drafted | Plan approved, pilot | Met (target SUS of at least 75) |
| NFR-09 independent setup | Met in CI | `UM-M3`, `UM-F2` | Met | Outsider install 1 | Outsider install 2 |
| **Count of 35 FRs met** | **27** | | **at least 31, all 35 at least partial** | **35** | **35** |

Recorded extensions (each gets a line in `DEC-20261214-fyp2-master-plan.md`): operator workspaces seeded from FAA
operator codes; repeat-defect monitor and ATA alert lines; time machine; deployment profiles (sovereign, guest);
hangar (tablet) layout; supervisor-learning loop for integrity calibration.

## 9. The three stages at a glance

Week 1 is the first week of Spring 2027 classes. Get the calendar from the coordinator on day one and fill in the
dates in each stage README. If the semester is shorter, the Should tier goes first; the gates do not move.

```mermaid
flowchart LR
  B["Winter break<br/>preparation PRs,<br/>long VM jobs"] --> E["Weeks 1-4<br/>EARLY<br/>complete the product"]
  E --> G1{{"Week 4<br/>Early gate"}}
  G1 --> M["Weeks 5-7<br/>MID<br/>integrate, test, harden"]
  M --> FZ{{"End of Week 7<br/>feature freeze"}}
  FZ --> G2{{"Week 8<br/>Pre-Job Fair<br/>50 marks"}}
  G2 --> F1["Weeks 9-11<br/>UAT, RQ5 study,<br/>panel actions"]
  F1 --> JF{{"Weeks 12-14<br/>Job fair"}}
  JF --> G3{{"Week 15<br/>FYP-II Final<br/>50 marks"}}
  G3 --> D["Week 17<br/>deliverables"]
```

| Stage | Goal | Team gate | Folder |
| --- | --- | --- | --- |
| **Early** (break window, Weeks 1 to 4) | Complete the product: every module has a working slice on staging, production flags on, tenancy enforced, Academy playable, open panel actions closed | Week 4 supervisor demo against the checklist in `01-early/README.md` | `01-early/` |
| **Mid** (Weeks 5 to 8) | Integrate, test, harden: 35 of 35 FRs, system test report, load and security tests, rehearsed restore and rollback, UAT plan approved, poster and report updated | Form 7 at Week 8: "Recommended for job fair" | `02-mid/` |
| **Final** (Weeks 9 to 17) | Validate, accept, hand over: UAT and RQ5 completed, job fair, outsider install, final report and handover package | Forms 8 and 9 at Week 15; deliverables by Week 17 | `03-final/` |

The winter break (from now to Week 1, about five weeks, other exams permitting) is our largest block of free time.
We plan it at about half capacity and spend it on the work that unblocks everything else: the preparation pull
requests, tenancy, the design system, and the long VM jobs, which run while we sleep.

## 10. Signature moments: features that carry the pitch

Each is a moment a visitor remembers and an evaluator can probe. Each lands on a product page.

| Moment | What the audience sees | Why it lands | Owner | Tier |
| --- | --- | --- | --- | --- |
| **The time machine** | Drag a date slider across one real FAA case: before the correction, Halite's top answer is the original part; on the day the correction arrives, the corrected part takes the top | The whole thesis in fifteen seconds | Umar | Must |
| **A new report rewrites history** | Paste a supplemental report; it links at once, the old report is marked superseded on the timeline and the graph | Live, real data, no model needed | Shahmeer | Must (exists; polish) |
| **The system learns from supervisors** | Accept and reject reviews; the calibration curve and queue forecast update from those decisions | Human-in-the-loop made visible | Shahmeer | Should |
| **Reliability radar** | ATA chapter trends with alert lines, repeat and chronic defects per tail, exported to a reliability-meeting table | Speaks a reliability engineer's language | Shahmeer | Must |
| **Belief bars and "why this question"** | Answer one question; the hypotheses re-weigh; the explanation marks each sentence supported or not | Visibly not a chatbot | Usman | Must (exists; live on B7) |
| **The Academy duel** | A learner works a real case with the finding hidden; at the end Halite shows the learner's questions against the most informative path | Training an airline would pay for | Usman | Must |
| **Operator switch** | Switch from Operator A to Operator B; every page changes; the isolation suite's pass count sits on the status page | Security shown, not claimed | Shahmeer | Must |
| **Pull the cable** | Disconnect the network on the sovereign profile; Halite keeps answering with the local model; the status page shows "no external calls" | Data sovereignty, demonstrated | Umar, Usman | Must |
| **Hangar mode** | The same investigation on a tablet, large touch targets, one-handed flow | The technician's real context | Shahmeer (kit), Usman (pages) | Should |
| **Evaluation Lab, all five questions** | RQ1 to RQ5 on one screen, each with method, sample, year and interval | The research, on the product | Umar (Lab), each owner (results) | Must |
| **Try it yourself** | A QR code on the poster opens a read-only guest workspace on a visitor's phone | Visitors leave having used it | Umar | Should |

### 10.1 Every result gets a screen

| Owner | Result | Where the audience sees it |
| --- | --- | --- |
| Umar | RQ1 and RQ2 on Suite A and Suite B | Evaluation Lab: grouped bars with interval whiskers, n, year and commit |
| Umar | RQ3 on every 2025 pair | Time machine plus the aggregate misleading-top-answer rate with demotion on and off |
| Umar | Latency under load | Status page: p50 and p95 per endpoint from the last committed load test |
| Shahmeer | Calibrated policy live | Integrity dashboard: live queue size against the 446 baseline, with the operating point on the risk-coverage curve |
| Shahmeer | Reviewer agreement | Integrity dashboard: kappa with interval and the 60-item confusion table |
| Shahmeer | Tenancy | Status page: isolation suite result, routes covered and date of last run |
| Usman | RQ4 after re-fit | Research page: accuracy against coverage with the operating point |
| Usman | RQ5 | Academy instructor view (aggregate only) and Research page: learning gain by group with interval |
| Usman | UAT | Research page: SUS distribution and task completion table (no names) |

## 11. Demo plans

### 11.1 Pre-Job Fair, Week 8 (12 to 15 minutes)

The demo tells one story in four acts, about ten minutes in total. Each owner drives their own act. The remaining
time is questions. The full script, timings and fallbacks are in `02-mid/README.md`.

1. **Open (30 s, Shahmeer).** Sign in as a supervisor of Operator A. Home shows the fleet, the review queue and open
   investigations. One line on the safety boundary.
2. **Act 1, Trust the record (2.5 min, Shahmeer).** A new supplemental report rewrites history. A routed proposal is
   accepted. The reliability radar flags a repeat defect on the same tail. Switch to Operator B: nothing of A remains.
3. **Act 2, Find (2.5 min, Umar).** Search the repeat defect's symptom. Open the time machine on a real FAA case.
   Open the graph path that explains a ranked part. The Evaluation Lab shows RQ1 to RQ3.
4. **Act 3, Decide and teach (2.5 min, Usman).** Start an investigation with thin evidence: Halite asks the most
   informative question, beliefs move, sentences are marked. Close it, then open the same case in the Academy as a
   learner and show the scoring.
5. **Break it on purpose (1 min, all).** Pull the cable on the sovereign laptop. A technician tries to accept a
   review and is refused. A cross-tenant URL returns not found. A prompt-injection line inside a report is ignored.
6. **Close (30 s).** CI badge, release tag, staging URL, one slide of numbers.

### 11.2 FYP-II Final, Week 15 (10 to 12 minutes, supervisor)

A shorter run of the same story on the final release, followed by each member's reflective account (what I owned,
what the tools did and what I added, what the evaluation showed, what I would do differently). Script in
`03-final/README.md`.

## 12. Human studies, and the airline training question

The proposal planned two kinds of human work: user acceptance testing with technicians (NFR-08) and a learner study
for RQ5 in which "two comparable learner groups" train with and without Halite (proposal 11.11 and 11.12). The
timeline implied training airline staff on the Academy. Running training sessions inside an airline in one semester
is unlikely: airlines rarely release licensed staff for a student project, and access needs management approval.

**Decision (proposed; needs the supervisor's agreement in Form 10):**

1. **Keep M07 and RQ5.** They are four committed requirements and one research question. Dropping them would be a
   silent scope removal, and the Academy is one of the strongest airline features.
2. **Change who participates, and declare it at the Mid, not at the Final.** The handbook allows domain experts or
   declared proxies when real users cannot be reached. RQ5 runs with proxy learners (aerospace and aircraft
   maintenance engineering students first, computing students only as a clearly labelled secondary group). UAT runs
   with the closest participants we can recruit: licensed engineers if any agree, otherwise aerospace faculty,
   maintenance-training instructors and senior aerospace students.
3. **Run a real outreach campaign from Week 1 and log every attempt truthfully**: airlines, maintenance
   organisations and approved training schools. If any accepts, we offer a short expert walkthrough and a SUS
   questionnaire, which asks far less of them than a training programme. If none accepts, the log is the evidence
   of a genuine attempt, and the report says exactly that.
4. **Narrow the claims to match the participants.** A proxy learner study can show that the Academy improves
   reasoning on held-out FAA cases for novices. It cannot show improved airline technician performance, and the
   report will say so.

The log records only contacts that actually happened, with dates and outcomes in the organisation's own words. An
invented or embellished entry would be academic misconduct and would end the project's credibility at the job fair.
Templates, consent forms, protocols and the log are in `HUMAN_STUDIES.md`.

## 13. Hardware and deployment

| Machine | Use it for | Not for |
| --- | --- | --- |
| Staging VM, 4 vCPU, about 8 GB, about 76 GB disk, no GPU (Umar) | Staging API, PostgreSQL, Ollama `phi4-mini`, **every overnight job**, the sovereign-profile install trial | Live chat in front of a panel; jobs that need more than about 2.5 GB beside staging |
| MacBook Air M4, 16 GB (Shahmeer) | Live demos; attended model comparisons; the sovereign laptop for "pull the cable" with `qwen2.5:7b` | Unattended overnight batches |
| Asus Vivobook, 20 GB, MX330 (Usman) | Development, Academy and study tooling, CI work, light experiments | Model inference beyond 3 to 4B parameters |
| HP, 16 GB (Umar) | Development, load-test client (never load-test from the VM it is testing) | Long jobs (the VM does them) |
| Neo4j Aura (staging graph) | Staging graph | Holding the full offline corpus. **Check the instance's node and relationship limits on day one** (`UM-E5`) before planning any expansion |

Deployment profiles (contract in `CONTRACTS_FYP2.md` section 6):

| Profile | Who uses it | Model | Data |
| --- | --- | --- | --- |
| `staging` | The team, the panel's second tab | Gemini Flash for chat if configured, `phi4-mini` for classification | Public FAA data in operator workspaces |
| `production` | Release tags shown at Mid and Final | Same as staging, pinned versions | Same, with nightly backups |
| `sovereign` | The airline pitch, the "pull the cable" moment, the outsider install | Local Ollama only; external providers disabled at startup | Local Neo4j or the bundled demo graph |
| `guest` | Job fair visitors through the QR code | Templated or quota-guarded model | A read-only demo workspace, reset nightly |

## 14. The quality bar

| Level | What it proves | Target | Owner |
| --- | --- | --- | --- |
| Unit | Logic is right in isolation, including edge cases | Every new module; coverage stays at least 80% on the gated scope, which grows to include new packages | Each owner |
| Contract | Routes keep their shapes; Cypher and memory-store branches agree | Every new route and graph query | Each owner |
| Integration and cross-vertical journeys | Data and control flow across verticals | Five journeys in CI by Mid (`US-M4`) | Usman leads, each owner writes theirs |
| Evaluation | The method is any good, against a baseline | Every research claim, 2025 touched once per method version, intervals | Each owner |
| Performance and load | NFR-02 and NFR-03 hold under the agreed load | p95 at most 500 ms for non-generation endpoints, error rate under 1% | Umar |
| Security | No cross-tenant read, no secret leak, model input treated as untrusted | Isolation suite, dependency and secret scans, ZAP baseline, LLM abuse tests, no open High finding at Mid | Usman, Shahmeer |
| Reliability | Graceful degradation, backup and restore, rollback | Degradation table passes; restore and rollback rehearsed with measured times | Umar |
| Accessibility and visual | Pages are usable and consistent | Zero serious or critical axe violations; screenshots at 390, 768, 1280 and 1440 px in both themes | Shahmeer for the kit, each owner for pages |
| Usability and acceptance | People can do the tasks and would adopt it | UAT with recorded acceptance; SUS target at least 75 | Usman |

Defect severity, used in the system test report: **Critical** (data loss, cross-tenant read, security breach, the
demo cannot proceed), **High** (a core workflow fails with no workaround), **Medium** (a workflow fails with a
workaround, or a wrong number on screen), **Low** (cosmetic). Gate 4 allows no open Critical and requires a written
disposition for every open High.

## 15. Risks and responses

| Risk | Response |
| --- | --- |
| The semester calendar is shorter or the Mid is earlier than assumed | Drop the Should tier, keep the gates, keep five days between feature freeze and the Mid |
| Aura limits block tenancy migration or corpus growth | Decide in Week 1 (`UM-E5`): stay at the current corpus with operator workspaces, or move staging to self-hosted Neo4j with a memory budget; never both in one week |
| Batch jobs starve staging on the VM | Memory and CPU caps on every job, night window only, freeze windows around evaluations (`COMPUTE_RUNBOOK.md`) |
| The tenancy migration breaks a vertical's queries | `TENANCY_ENFORCED` flag, dry-run counts, each vertical's contract tests before the flag flips, backup first |
| Design system v2 causes regressions | Token migration in place, page by page, with screenshots before and after; the old tokens stay until the last page moves |
| No airline or licensed engineer agrees | Expected. Proxies declared at the Mid, the outreach log as evidence, claims narrowed |
| RQ5 shows no learning gain | Report it with effect size, interval and power; analyse which case types helped |
| Gemini quota, outage or a privacy objection at the job fair | Sovereign laptop as the primary demo; templated explanation as the floor |
| Re-fitting beliefs for B7 changes the RQ4 numbers | It is a new method version: pre-register on 2024, test 2025 once, report both versions |
| Agent-written code nobody can explain | Design note before code, cross-review from another vertical, weekly defense drill, decision diary |
| Scope creep after the Mid | Feature freeze at the end of Week 7; after the Mid only defects, polish and job-fair feedback |
| An exam week or a member's illness | Each stage README names a buffer week; Should items move first |

## 16. Changes to past documents

| Document | Change | Reason |
| --- | --- | --- |
| Proposal 11.11, 11.12 (UAT, training evaluation) | Participants become declared experts or proxies; RQ5 claim narrowed to novice learners on held-out FAA cases | Airline staff unavailable; handbook C.13.1 |
| Proposal 5.2.3 (roles) | Add the `instructor` role for the Academy and a read-only `viewer` role for the guest workspace | M07 and the job-fair demo need them |
| FYP-I report chapter 9 (FYP-II plan) | "Moderated technician UAT" becomes "moderated UAT with declared participants"; "RQ5 pre/post learner trials using consented closed sessions" keeps its design with proxy learners | Same reason; the report is the contract for FYP-II, so the change is recorded, not hidden |
| Timeline PDF | Add owners and the extensions in section 8 | It lists features without owners |
| `AGENTS.md` | Point agents at `docs/fyp2/` during FYP-II | Agents read it first |
| `knowledge/context/01_domain_scope_deferred.md` | Record on-site airline staff training as not planned, with the replacement | The bank must match the plan |

## 17. Working rules and weekly cadence

- **Design note before code** for every Must work package: one page by the owner, by hand, read by the other two.
- **Small pull requests, daily commits, CI green, one reviewer from another vertical.** Each of us must be able to
  explain the others' code when the panel asks.
- **Monday, 20 minutes:** each of us shows last week's milestone running and states one number.
- **Weekly supervisor meeting:** bring the milestone and the updated Form 10, not a task list. The supervisor
  tracks weekly tasks on the handbook's form, so our milestone log must match.
- **Friday defense drill:** ten questions each from the handbook question bank and the airline question bank
  (`03-final/JOB_FAIR_KIT.md`). Explain it, justify it against an alternative, predict what breaks, change it live.
- **Decision diary, weekly, five lines each:** what I decided, why, what the tool did, what I checked, what I would
  change. It feeds Form 13 and the Final's reflective account.
- **Knowledge bank in the same change**, as `AGENTS.md` requires.
- **Release tags at every gate:** `fyp2-start`, `fyp2-early`, `fyp2-mid`, `fyp2-final`, each with a changelog.

## 18. What an agent must never do

Everything in `docs/plan/CONTRACTS.md` section 10 still applies. In FYP-II, also:

- Run a job longer than about 45 minutes on a laptop instead of submitting a job card to Umar's queue.
- Read or write graph data without the operator scope once tenancy is enforced.
- Write an outreach log entry, a participant result, a consent record, a label or a reviewer decision. Those are
  human records. Draft the tooling; the humans fill them in.
- Add any dependency, frontend or backend, without the owner's written approval (`CONTRACTS_FYP2.md` section 8).
- Put a hand-typed number, a mock record or placeholder text on a production page.
- Claim a test, a measurement or a deployment that it did not run and observe.
