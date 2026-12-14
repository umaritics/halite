# FYP-II Mid: Muhammad Usman Al Haq (Academy complete, studies piloted, integration and security evidence)

| Version | Date | Author | Status |
| --- | --- | --- | --- |
| 1.0 | 14 Dec 2026 | Team Halite (drafted with agent assistance) | Proposed |

Read `docs/fyp2/README.md`'s file list and `01-early/USMAN.md` first. This stage completes M07, pilots both human
studies so the main runs in Weeks 9 to 11 are clean, and produces the integration, test and security evidence that
Form 7 scores. Usman compiles the system test report (Gate 4) from every owner's input.

| ID | Package | Tier | When |
| --- | --- | --- | --- |
| `US-M1` | Academy assessment and case-review modes, hints, instructor view | Must | Weeks 5 to 6 |
| `US-M2` | RQ5 pilot and protocol freeze | Must | Weeks 7 to 8 |
| `US-M3` | UAT plan approval and pilot | Must | Weeks 5 to 8 |
| `US-M4` | Cross-vertical journey tests, defect process, system test report | Must | Weeks 5 to 7 |
| `US-M5` | Security testing and the security test report | Must | Weeks 6 to 7 |
| `US-M6` | Investigation polish: free-text answers, hangar mode, report v2 | Should | Week 7, only if the Must tier is merged |

---

## US-M1 Academy assessment and case-review modes, hints, instructor view

**Spec.** Finish the proposal's three training modes (5.8.2) and its feature list (5.8.3).
- **Guided mode** gains hint progression: first which attribute would cut uncertainty most, then which records to
  open, then the system code. Each hint used is a recorded step and is shown in feedback.
- **Assessment mode:** no hints, no belief bars until submission; scored with the `US-E5` metrics.
- **Case-review mode:** a learner studies a case where the first report named the wrong part and the correction found
  the right one, using the time-machine view (`UM-E6`) to see how the evidence changed.
- **Instructor view:** cohort aggregates per dimension and per case (which cases are hardest, which dimensions lag),
  never a ranked list of people.

**Tests.** Mode rules (no hints in assessment, belief bars hidden until submission); hint steps recorded; instructor
aggregates on a fixture; privacy and tenancy; frontend states and hangar mode.

**Satisfied when.**
- [ ] FR-28 to FR-31 Met with evidence; the three modes live on staging.
- [ ] The instructor view shows only aggregates; a test proves no per-person ranking is exposed.
- [ ] Frontend definition of done met.

**Evidence.** Tests, screenshots, scorecard update. **Compute.** Laptop.
**Stop and ask.** Hint wording; what instructors may see.

## US-M2 RQ5 pilot and protocol freeze

**Spec.** Run the RQ5 pilot with 4 to 6 participants (`HUMAN_STUDIES.md` section 4): check timing, case difficulty,
instructions and the tooling end to end, with consent. Then freeze the protocol in a decision file: participants and
recruitment, allocation, case sets A and B with checksums, the training content for both arms, outcomes, the analysis
code at a commit, exclusions, and the claim boundary. Pilot data is not pooled with the main study.

**Tests.** The analysis code runs on the pilot data end to end (results not reported as findings).

**Satisfied when.**
- [ ] Pilot done with consent; issues found and fixed are listed.
- [ ] Protocol frozen and committed before the first main-study session; supervisor informed.

**Evidence.** Decision file, anonymised pilot notes. **Compute.** Laptop.
**Stop and ask.** Every protocol choice; any change after freezing.

## US-M3 UAT plan approval and pilot

**Spec.** The handbook requires the UAT plan by the Mid. Finalise the plan from `HUMAN_STUDIES.md` section 3 (method,
participants by category, tasks T1 to T8 with success criteria, measures, SUS, recording, the acceptance decision),
get the supervisor's written approval, recruit for Weeks 9 to 12, and run two pilot sessions on the `fyp2-mid` build.
Summarise the outreach log for the Mid presentation: contacts by type and outcome.

**Tests.** The SUS scoring and task-summary scripts on fixtures.

**Satisfied when.**
- [ ] UAT plan approved by the supervisor and recorded in Form 10.
- [ ] Two pilot sessions run; script and tasks revised.
- [ ] At least five main-session participants scheduled, each with their category recorded.
- [ ] Outreach summary ready (real entries only).

**Evidence.** Approved plan, anonymised pilot notes, outreach summary. **Compute.** Laptop.
**Stop and ask.** Participant categories and how they are described in the report.

## US-M4 Cross-vertical journey tests, defect process, system test report

**Spec.** Prove integration, the second-largest Form 7 row. Five journeys, each one test in `frontend/e2e/` against a
real backend in CI, and runnable against staging:

1. **Ingest to history:** a supplemental report is ingested, rule R1 links it, the asset history shows the older
   report superseded.
2. **Integrity to retrieval:** after a link is accepted, the superseded report is demoted in evidence search and in the
   time machine.
3. **Retrieval to investigation:** an investigation's ranked parts come from the production ranker; "Why this part?"
   opens the path.
4. **Investigation to Academy:** a closed session with an outcome becomes an eligible case; a learner completes it.
5. **Tenancy across all:** a user of Operator B cannot reach any artefact from journeys 1 to 4 created in Operator A.

Set up the defect process: GitHub labels for severity (master plan section 14), an owner on every defect, and a
script that summarises open and closed defects by severity for the system test report. Compile the system test report
for Gate 4: scope, environments, test levels with counts and results, journeys, load and security summaries (from
`UM-M1`, `US-M5`), defects by severity with dispositions, known limitations.

**Tests.** The five journeys themselves; the defect summary script on a fixture.

**Satisfied when.**
- [ ] Five journeys green in CI and on staging two days running.
- [ ] System test report committed: no open Critical; every open High with a written disposition approved by its owner.
- [ ] The report's numbers come from CI runs and committed files, cited.

**Evidence.** CI runs, `docs/fyp2/02-mid/SYSTEM_TEST_REPORT.md`. **Compute.** CI.
**Stop and ask.** Any defect whose severity the owners disagree on.

## US-M5 Security testing and the security test report

**Spec.** Evidence for NFR-05 and for an airline's IT review.
- **Tenant isolation:** the suite from `SH-E2` runs over every route in CI.
- **Web baseline:** an OWASP ZAP baseline scan against staging (from CI, outside freeze windows), findings triaged.
- **Dependencies and secrets:** `pip-audit`, `npm audit`, the secrets scan, all in `security.yml`.
- **Authentication:** lockout after failed logins, session expiry, logout revocation, role checks on every write route.
- **Model abuse,** mapped to the OWASP Top 10 for LLM applications: injection lines inside reports and uploads,
  attempts to make the model cite records outside the evidence, attempts to extract another tenant's text through a
  prompt, and output handling (no HTML or script rendered from model text).
- **Report:** each test mapped to OWASP ASVS level 1 or the LLM Top 10, with result and disposition.

**Tests.** All of the above as automated tests where possible; ZAP results attached.

**Satisfied when.**
- [ ] Security test report committed with no open High finding at the Mid.
- [ ] NFR-05 Met: zero cross-tenant reads across all routes, with the route count.
- [ ] The "break it on purpose" demo steps (injection, cross-tenant URL, refused role) are backed by these tests.

**Evidence.** `docs/fyp2/02-mid/SECURITY_TEST_REPORT.md`, CI runs. **Compute.** CI.
**Stop and ask.** Before scanning anything other than our own staging; any finding proposed as accepted risk.

## US-M6 Investigation polish (Should)

**Spec.** Three improvements promised for FYP-II: free-text answers to Halite's questions (mapped to the attribute's
values with a confirmation, never silently); hangar mode for the investigation page on a tablet; the printable
investigation report v2 with the organisation's name, the safety notice and the evidence appendix.

**Tests.** Free-text mapping on real-shaped answers including ambiguous ones (Halite asks to confirm); print layout;
hangar-mode tests.

**Satisfied when.**
- [ ] Each improvement live on staging and tested; frontend definition of done met.

**Evidence.** Screenshots, tests. **Compute.** Laptop. **Stop and ask.** The free-text mapping rules.
