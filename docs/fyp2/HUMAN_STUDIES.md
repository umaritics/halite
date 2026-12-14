# Human studies: acceptance testing, the learner study, agreement studies and outreach

| Version | Date | Author | Status |
| --- | --- | --- | --- |
| 1.0 | 14 Dec 2026 | Team Halite (drafted with agent assistance) | Proposed. Usman leads; protocols are frozen in decision files before each study starts |

This file covers every piece of FYP-II work that involves people other than us: user acceptance testing (NFR-08,
required by the handbook), the RQ5 learner study, the two agreement studies that close Form 10 `OPEN-003` and the
reviewer-kappa commitment, and the outreach campaign to airlines and maintenance organisations.

**Agents draft instruments and analysis code. Humans recruit, consent, run sessions, label and log.** No agent ever
writes a participant response, a label, a consent record or an outreach entry.

## 1. Why the plan changed, in one paragraph

The proposal planned UAT with technicians and a two-group training study, and the timeline implied training airline
staff on the Academy. Airlines rarely release licensed staff to a student project within a semester, and access
needs management approval we may not get. The handbook's answer (C.13.1) is to keep the requirement and change the
participants: domain experts, operators or declared proxies, declared at the Mid, with claims narrowed to what such
participants can show. We do exactly that, and we run a genuine outreach campaign so that any airline or expert who
does agree can take part. The decision is proposed in `DEC-20261214-fyp2-master-plan.md` and needs the supervisor's
agreement recorded in Form 10.

## 2. Ethics, consent and data handling

- **Voluntary and informed.** Every participant reads a one-page information sheet and signs consent (template in
  section 7) before anything is recorded. They may stop at any time without giving a reason.
- **No effect on grades or jobs.** Student participants are told in writing that taking part, or not, affects no
  grade. Professionals are told that we evaluate the software, not them.
- **Ask the supervisor in Week 1** whether departmental ethics approval is needed for the learner study and UAT, and
  record the answer in Form 10.
- **Pseudonymous IDs** (`P01`, `L07`). The key linking IDs to names lives only in a private team drive, never in git.
- **Raw data stays out of git:** consent forms, recordings, contact details, free-text notes with names. Git holds
  only anonymised, aggregated tables under `docs/fyp2/studies/`.
- **Recordings** need separate, explicit consent. Use them only as evidence that the session happened as described.
- **Public data only.** Every study uses public FAA data in demo workspaces. No participant is asked for their
  organisation's records.

## 3. User acceptance testing (NFR-08)

**Question:** can the people Halite is for complete realistic tasks with it, and would they accept it for its
intended use as decision support?

| Item | Plan |
| --- | --- |
| Method | Moderated, task-based sessions with think-aloud, in person or by screen share, 45 to 60 minutes. One moderator, one note-taker |
| Participants | Target 6 to 8, at least 5. Recruit in this order: licensed engineers or airline technical staff (if outreach succeeds); aerospace or aircraft-maintenance faculty and training instructors; final-year aerospace or avionics students. Each participant's category is recorded and reported. One session uses the supervisor role |
| Build under test | The tagged release (`fyp2-mid` for the pilot, a later tag for the main sessions) on staging, in a dedicated UAT workspace |
| Pilot | Two sessions in Week 7 or 8 to fix the script, the timing and the tasks; pilot data is not pooled |
| Main sessions | Weeks 9 to 12; job-fair visitors who agree can do the short expert walkthrough version (section 3.3) |

### 3.1 Tasks

| ID | Task | Success means | Module |
| --- | --- | --- | --- |
| T1 | Find aircraft 813SK and say which of its reports were later corrected | Names at least one superseded report and its correcting report | M02, M05 |
| T2 | Investigate a given symptom and choose the hypothesis the evidence supports best | Picks the top-supported hypothesis and opens one cited record | M04 |
| T3 | In the explanation, find a sentence the evidence does not support | Identifies the marked unsupported sentence (trust calibration) | M04 |
| T4 | Answer Halite's question and say why it asked | Answers, and states the reason shown | M04 |
| T5 | As a supervisor, decide a review-queue item | Accepts or rejects with a note; the link appears or disappears | M05 |
| T6 | Find which ATA chapter had repeat defects this quarter and export the table | Correct chapter, exported file opens | M08 |
| T7 | Complete one Academy case in guided mode | Submits an answer and reads the feedback | M07 |
| T8 | Switch workspace and confirm the previous operator's aircraft are gone | States that the other operator's data is not visible | M01 |

### 3.2 Measures and targets

| Measure | How | Target |
| --- | --- | --- |
| Task completion | Unassisted, assisted or failed, per task | At least 80% unassisted on T1 to T5 |
| Time on task | From first click to stated answer | Reported, no target; compared between first and later tasks |
| Errors and assists | Counted by the note-taker | Reported with the issue they revealed |
| Ease per task | Single Ease Question, 1 to 7, after each task | Reported per task |
| System Usability Scale | 10 items after the session | **Mean SUS at least 75** (the target set in the FYP-I report) |
| Trust calibration | T3 and T1 outcomes | Reported as the share who found the unsupported sentence and the superseded report |
| Acceptance decision | The participant's own words: accept for intended use, accept with conditions, or not accept | Recorded verbatim with conditions |

SUS scoring: for odd items subtract 1 from the response; for even items subtract the response from 5; sum the ten
values and multiply by 2.5, giving 0 to 100. Report the mean, the median and each participant's score. A mean of 68
is the usual average; 75 is our target, not a guarantee.

### 3.3 The short expert walkthrough

For a professional who can give only 20 to 30 minutes (including job-fair visitors): a guided walkthrough of T1, T2,
T3 and T6, then the SUS and three open questions (what would stop you using this, what would make you use it, what
is missing). It counts as expert review, reported separately from full UAT sessions.

### 3.4 Issues and the acceptance report

Every issue gets a severity (section 14 of the master plan), an owner and a disposition: fixed before the Final,
deferred with a reason, or rejected with a reason. Fixed issues are evidence of a working process, not of failure.
The UAT report (`US-F1`) states method, participants by category, tasks and results, SUS, issues and dispositions,
acceptance decisions in the participants' words, and what proxy participants can and cannot tell us.

## 4. The RQ5 learner study

**RQ5:** can case-based interactive training improve learner performance on held-out diagnostic scenarios?

| Item | Plan |
| --- | --- |
| Design | Two-group randomised comparison with a pre-test and a post-test |
| Participants | Primary group: aerospace, avionics or aircraft-maintenance engineering students. Target 12 per arm, minimum 8. Computing students may form a secondary group, analysed and reported separately, never pooled into the main claim |
| Allocation | Random, stratified by pre-test score (pairs of similar scores split across arms) |
| Pre-test | 4 held-out Academy cases, no hints, 20 minutes |
| Training, 30 minutes | **Halite arm:** Academy guided mode on 4 practice cases. **Reference arm:** the same 4 practice cases presented as the original reports and the evidence search page, without hints, questions or feedback (the proposal's "ordinary reference materials") |
| Post-test | 4 different held-out cases, no hints, 20 minutes. Case sets A and B are counterbalanced between pre-test and post-test |
| Scoring | Automatic, against the answer key in each case (section 4 of `CONTRACTS_FYP2.md`), so scorers cannot be biased |
| Pilot | 4 to 6 participants in Weeks 7 to 8 to check timing, difficulty and the tooling; excluded from the main analysis |
| Main study | Weeks 9 to 11 |

### 4.1 Outcomes and analysis

- **Primary outcome:** gain in post-test minus pre-test accuracy, where a case is correct when the learner's final
  part matches the answer key's canonical part in their top three.
- **Secondary outcomes:** evidence-selection precision, number of questions asked before answering, question
  efficiency (defined in `US-E5`, `01-early/USMAN.md`), time per case, recognition of superseded records, and confidence
  calibration (each answer carries a 0 to 100 confidence; Brier score).
- **Analysis:** difference in mean gain between arms with a permutation test (10,000 permutations, two-sided) and
  Hedges' g with a 95% bootstrap interval. Every randomised participant who finished is analysed; the only
  pre-registered exclusion is not finishing the post-test.
- **Power, stated honestly:** with 12 per arm, a two-sided test at the 5% level has 80% power only for large effects
  (about g = 1.2). A null result at this size means "no large effect detected", not "no effect".
- **Claim boundary:** a positive result shows that the Academy improved novice reasoning on held-out FAA cases in a
  30-minute session. It does not show improved airline technician performance or long-term retention.

The protocol, case sets, outcomes and analysis code are frozen in a decision file (`US-M2`) before the first main
session. Changing any of them after seeing data invalidates the study.

## 5. Agreement studies

### 5.1 Reviewer agreement on integrity decisions (Shahmeer, `SH-M1`)

- 60 review-queue items, stratified across model labels and confidence bands, drawn by a script with a fixed seed.
- Two raters decide each item blind to each other and to the model: Shahmeer and Umar, using
  `docs/work/shahmeer/LABEL_RUBRIC.md`. Disagreements are adjudicated afterwards, and the adjudicated labels become
  human ground truth for unannounced corrections.
- Report Cohen's kappa, \(\kappa = (p_o - p_e)/(1 - p_e)\), with a 95% bootstrap interval, the confusion table, and a
  reading of every disagreement. The FYP-I report set a target of \(\kappa \ge 0.80\); report the value whatever it is.

### 5.2 Human spot-checks of AI-rater audits (Form 10 `OPEN-003`, due Week 3)

FYP-I used AI raters for two audits and said so. A human now checks them.

- **V3 grounding (Usman, `US-E2`):** Usman and Umar label a stratified sample of 60 of the 150 sentence-record pairs
  blind (supported, weak, unsupported). Report human-human kappa and human-AI agreement. If human-AI agreement is
  substantial (kappa at least 0.7), the AI calibration stands with the human check reported; otherwise the grounding
  thresholds are re-set from the human labels before `SESSION_GROUNDING_FILE` is activated.
- **V2 label audit (Shahmeer, `SH-E3`):** Shahmeer checks 50 AI-audited pairs from `label_audit_2025_M2.json`,
  stratified by verdict, and reports the agreement and any label changes.

## 6. Outreach to airlines and maintenance organisations

### 6.1 Who to contact

| Group | Candidates | What we ask |
| --- | --- | --- |
| Airlines' engineering and maintenance departments | Pakistani carriers such as PIA, Airblue, SereneAir, AirSial and Fly Jinnah | Expert walkthrough, UAT session, or an Academy pilot with a few trainees |
| Maintenance, repair and overhaul organisations | Approved maintenance organisations in Pakistan and the region | Expert walkthrough or UAT session |
| Approved maintenance training organisations | Schools training licensed aircraft maintenance engineers | Academy pilot; instructors as UAT participants |
| University aerospace departments | Aerospace and avionics departments in Islamabad and Rawalpindi | Faculty as expert reviewers; students for the learner study |
| Individuals | Licensed engineers reached through faculty, alumni and professional networks | A 30-minute expert walkthrough |
| Job-fair visitors | Industry visitors in Weeks 12 to 14 | The short expert walkthrough, with consent |

These are candidates to contact, not organisations that have agreed to anything. Nothing in any document may imply
otherwise until they agree in writing.

### 6.2 The ask, smallest first

1. **A 30-minute expert walkthrough** online, with a SUS questionnaire. Easiest to say yes to.
2. **A 60-minute moderated UAT session** with one or two engineers.
3. **An Academy pilot** with four to six trainees for one session, if an organisation is enthusiastic.

What we offer: we use only public FAA data and need none of theirs; no NDA is required; they receive a short
summary of findings; acknowledgement in the report if they wish, anonymity if they prefer.

### 6.3 Message template

> Subject: 30-minute expert review of a maintenance-diagnostics research system (FAST-NUCES final-year project)
>
> Dear <title and name, or "Engineering Manager">,
>
> We are final-year computing students at FAST-NUCES Islamabad, supervised by <supervisor>. Our project, Halite,
> helps maintenance engineers search historical defect reports while showing which past findings were later
> corrected, and it says plainly when the evidence is not enough. It is evaluated on public FAA Service Difficulty
> Reports; we do not need any of your data.
>
> Could one of your engineers give us 30 minutes, online or in person, to try three short tasks and tell us what
> would or would not work in your environment? We will share a summary of the findings, and acknowledge your
> organisation only if you wish.
>
> A two-minute video and a one-page summary are attached. Thank you for considering it.
>
> <name>, on behalf of the Halite team: Muhammad Umar, Shahmeer Atif, Muhammad Usman Al Haq

Follow up once after 7 days and once after 14 days, then close the entry. Each of the three of us sends at least two
new contacts a week from Week 1 to Week 6, aiming for 30 or more logged contacts by the Mid.

### 6.4 The outreach log

The log lives in `docs/fyp2/studies/outreach_log.md`, created by Usman in Week 1. Each row records a contact that
actually happened:

| # | Date | Organisation | Type | Channel | Contact role | What we asked | Response date | Outcome | Their words (short, with permission) | Next step | Logged by |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |

- **Outcome** is one of: no reply, declined, referred elsewhere, accepted, completed.
- **Contact role**, not personal name (for example "Training manager"). Names and addresses stay in the private sheet.
- An entry is added when the contact happens, not reconstructed later. A false or embellished entry is academic
  misconduct and is never acceptable, whatever the pressure before an evaluation.
- The report and the Final presentation summarise the log as it stands: how many contacted, by type, and outcomes.

## 7. Consent template (one page, adapt per study)

> **Halite study: information and consent**
>
> **What this is.** A study of a maintenance-diagnostics research system built by FAST-NUCES students. We are
> evaluating the software, not you.
>
> **What you will do.** <tasks and duration>. You may skip any task or stop at any time without giving a reason.
>
> **What we record.** Task results, timings, questionnaire answers and notes<, and a screen and audio recording if
> you agree below>. Results are stored under a code (for example P04), not your name. Raw records are kept in a
> private team drive and deleted after the project is graded.
>
> **Your grades and job are not affected** by taking part or not.
>
> **Contact.** <team email>, supervisor <name and email>.
>
> I agree to take part. ☐   I agree to a screen and audio recording. ☐   I agree to be quoted anonymously. ☐
>
> Name __________  Signature __________  Date __________

## 8. Schedule

| Week | Study work |
| --- | --- |
| 1 | Supervisor asked about ethics approval; outreach log created; first contacts sent; protocols drafted |
| 2 to 3 | `OPEN-003` spot-checks complete; learner recruitment starts; Academy held-out case sets frozen |
| 4 | UAT plan and RQ5 protocol drafted for the Early gate |
| 5 to 6 | Reviewer-agreement study (60 items); recruitment continues |
| 7 to 8 | UAT pilot (2 sessions) and RQ5 pilot (4 to 6); RQ5 protocol frozen; **UAT plan approved by the supervisor before the Mid** |
| 9 to 11 | RQ5 main study; UAT main sessions |
| 12 to 14 | Job-fair expert walkthroughs; final UAT sessions |
| 15 | UAT report, RQ5 results, outreach summary in the Final report |
