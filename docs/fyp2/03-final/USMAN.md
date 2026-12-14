# FYP-II Final: Muhammad Usman Al Haq (UAT, RQ5, final release, forms, user manual)

| Version | Date | Author | Status |
| --- | --- | --- | --- |
| 1.0 | 14 Dec 2026 | Team Halite (drafted with agent assistance) | Proposed |

Read `docs/fyp2/README.md`'s file list, `docs/fyp2/HUMAN_STUDIES.md` and the Mid file first. No new scope in this
stage. Agents draft analysis code and documents; humans run sessions, consent participants and record results.

| ID | Package | Tier | When |
| --- | --- | --- | --- |
| `US-F1` | UAT main sessions and the UAT report | Must | Weeks 9 to 15 |
| `US-F2` | RQ5 main study and analysis | Must | Weeks 9 to 13 |
| `US-F3` | Final release, forms, test reports, user manual | Must | Weeks 13 to 17 |
| `US-F4` | V3 and Academy chapters, reflective account | Must | Weeks 12 to 15 |

---

## US-F1 UAT main sessions and the UAT report

**Spec.** Run the approved UAT plan (`HUMAN_STUDIES.md` section 3) with at least five participants, each with consent
and their category recorded, plus any expert walkthroughs from the job fair (reported separately). Log every issue with
severity, owner and disposition; route fixes to their owners before the Final. Write the UAT report: method,
participants by category, tasks and completion, time, errors, ease, SUS per participant with mean and median, trust
calibration results, issues and dispositions, acceptance decisions in the participants' words, and what proxy
participants can and cannot tell us. Keep a short consented recording of one representative session as evidence.

**Satisfied when.**
- [ ] At least five full sessions done with consent; recording kept outside git with its consent.
- [ ] UAT report committed (anonymised); NFR-08 status updated with the real SUS result, whether or not it reaches 75.
- [ ] Every Critical or High usability issue fixed or carried in the punch list.

**Evidence.** `docs/fyp2/studies/UAT_REPORT.md`. **Compute.** Laptop.
**Stop and ask.** How each participant is described; any quote used in the report.

## US-F2 RQ5 main study and analysis

**Spec.** Run the frozen protocol (`US-M2`) without changes: recruitment, consent, stratified allocation, pre-test,
30-minute training in each arm, post-test. Run the frozen analysis code at its committed version: difference in gain,
permutation test, Hedges' g with a bootstrap interval, secondary outcomes, and the power statement. Write the RQ5
section: what the result shows, what it cannot show, and which case types helped or did not.

**Satisfied when.**
- [ ] Main study complete; any deviation from protocol recorded with its reason.
- [ ] Results committed (anonymised, aggregated) with the analysis commit; the Research page shows them.
- [ ] RQ5 answered in plain words within the claim boundary, including a null result if that is what happened.

**Evidence.** `docs/fyp2/studies/RQ5_RESULTS.md`, results files. **Compute.** Laptop.
**Stop and ask.** Any deviation from the protocol before it happens.

## US-F3 Final release, forms, test reports, user manual

**Spec.** Tag `fyp2-final` with a changelog after CI and the journeys pass; update the system and security test reports
to the final release; close Form 10 (every row with a final status and evidence) and finalise Form 13 with Shahmeer;
write the user manual for an airline engineer: signing in, workspaces, investigating, reviewing, reliability, Academy,
exports, what Halite will not do, and troubleshooting, with screenshots from the final release.

**Satisfied when.**
- [ ] Release tagged and deployed; status page shows it.
- [ ] Final test reports committed; no open Critical; every open High in the punch list.
- [ ] Form 10 closed; Form 13 signed; user manual in the report and the handover package.

**Evidence.** Tag, reports, forms, manual. **Compute.** CI.

## US-F4 V3 and Academy chapters, reflective account

**Spec.** Write the V3 and M07 chapters of report v4.0 from frozen files: the decision layer with rationale, the
belief re-fit as a new method version beside the FYP-I version, RQ4 results, grounding with its human sign-off, model
profiles and their measurements, the Academy design and scoring definitions, RQ5, and UAT. Write the reflective account
by hand.

**Satisfied when.**
- [ ] Chapters merged into report v4.0; numbers match the Research page.
- [ ] Reflective account written by Usman.

**Evidence.** Chapters. **Compute.** Laptop.
