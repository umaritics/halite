# FYP-II Early: Muhammad Usman Al Haq (V3 Investigation Sessions, Academy, CI, human studies)

| Version | Date | Author | Status |
| --- | --- | --- | --- |
| 1.0 | 14 Dec 2026 | Team Halite (drafted with agent assistance) | Proposed |

You are the coding agent for Muhammad Usman Al Haq. Usman owns V3 Investigation Sessions (`backend/investigation/`,
diagnose and Copilot routes, the model adapter, `features/investigation/`, `features/home/`), CI and
`requirements.txt`, Form 10, and in FYP-II the Technician Academy (M07), security testing in CI, the system test
report, and the human studies (`docs/fyp2/HUMAN_STUDIES.md`). Read the files listed in `docs/fyp2/README.md` first.
FYP-I background: `docs/plan/AGENT_GUIDE_USMAN.md`, `docs/fyp1-final/DECISION_LAYER_DESIGN.md`,
`docs/work/usman/USMAN_COMPLETION_HANDOFF.md`.

Starting facts (verify): on 2025, 71.43% top-1 among answered cases against 19.75% with abstention off; information
gain adds 8.92 points at a budget of two questions; `SESSION_QUESTIONS_ENABLED=false` on staging because
`investigation/beliefs.py` checks `ranker_version` and the parameters were fitted before `hybrid_v2`;
`SESSION_GROUNDING_FILE` is empty until humans check the AI-rater calibration (`OPEN-003`); interactive chat on
staging uses Gemini Flash when `GEMINI_API_KEY` is set; `qwen2.5:7b` measured on the M4 at 16.30 s mean prose.

**Long jobs go to Umar's VM queue** through a job card (`docs/fyp2/COMPUTE_RUNBOOK.md`). Your laptop is for
development and tests.

| ID | Package | Tier | When |
| --- | --- | --- | --- |
| `US-E1` | Backend preparation II and CI security jobs | Must, first | Break, part 1 |
| `US-E2` | Model profiles, grounding sign-off, Form 13 refresh | Must | Break to Week 3 |
| `US-E3` | Beliefs re-fitted for `hybrid_v2`, live questions on | Must | Break to Week 1 |
| `US-E4` | Academy foundation: case bank, cases, steps (FR-28, FR-29) | Must | Break to Week 2 |
| `US-E5` | Academy scoring, feedback and history (FR-30, FR-31) | Must | Weeks 2 to 3 |
| `US-E6` | Human-studies setup: outreach log, protocols, recruitment | Must | Week 1 onwards |

---

## US-E1 Backend preparation II and CI security jobs

**Spec.** The only backend pull request that touches shared files in the break (`CONTRACTS_FYP2.md` section 2).
1. Adopt Alembic (after approving the dependency): a baseline revision that matches the current schema exactly.
2. Create and register `api/routes/academy.py`, `analytics.py` and `admin.py`, each with `GET /<prefix>/summary`
   returning the summary shape with an empty `stats` list.
3. Add the config blocks `ACADEMY_`, `ANALYTICS_`, `TENANCY_` and `DEPLOY_` to `config.py` and `.env.example`.
4. Add `.github/workflows/security.yml`: `pip-audit`, `npm audit --omit=dev`, a secrets scan, and a job that will run
   the tenant-isolation suite once it exists. Add a pull request template matching `ENGINEERING_STANDARDS.md` section 9.
5. Extend the coverage gate to include new packages as they are created.

**Tests.** `alembic upgrade head` on an empty PostgreSQL creates exactly today's tables (compare metadata);
`alembic downgrade base` works; summary routes return the shape; every existing test passes.

**Satisfied when.**
- [ ] CI green with the security workflow running; any existing High finding is fixed or has a written disposition.
- [ ] Alembic baseline verified on a copy of staging's schema (Umar provides the dump).
- [ ] No route changes behaviour (the FYP-I contract tests prove it).

**Evidence.** CI runs, decision file for Alembic. **Compute.** Laptop.
**Stop and ask.** Each dependency; any audit finding you propose to accept rather than fix.

## US-E2 Model profiles, grounding sign-off, Form 13 refresh

**Spec.**
1. **Profiles in the adapter:** cloud chat (Gemini), local chat (Ollama: `qwen2.5:7b` on the M4, `phi4-mini` on the
   VM) and templated. Under `DEPLOY_PROFILE=sovereign` the adapter refuses any non-local base URL at startup and
   reports `external_calls: none` (`CONTRACTS_FYP2.md` section 6). Usman records the interactive-model choice for
   each profile in a decision file, from the FYP-I measurements.
2. **Grounding sign-off (`OPEN-003`, V3 part):** run the human spot-check in `HUMAN_STUDIES.md` section 5.2 with Umar
   as second rater; then activate `SESSION_GROUNDING_FILE` with the signed calibration, or re-set the thresholds from
   the human labels first if agreement is too low.
3. **Form 13:** add Gemini (role: phrasing and chat only, never ranking, validity or scoring), the cross-encoder and
   embedding models, and the coding agents used in FYP-II, each with category, contribution beyond the tool, and
   validation.

**Tests.** Adapter tests for each profile with HTTP mocked; a startup test that the sovereign profile rejects a cloud
URL; grounding tests with the activated file; degraded-mode tests stay green.

**Satisfied when.**
- [ ] Model choice per profile recorded with the measurements it rests on.
- [ ] Human-human and human-AI agreement reported; grounding file activated on staging, shown in status.
- [ ] Form 10 `OPEN-003` (V3 part) closed; Form 13 updated and collated by Shahmeer.

**Evidence.** Decision files, agreement results, CI. **Compute.** Laptop; any model-judge batch through Umar (`J08`).
**Stop and ask.** The model choice; the grounding thresholds; whether agreement is good enough.

## US-E3 Beliefs re-fitted for hybrid_v2, live questions on

**Spec.** Re-fit the belief layer for the production ranker as a new method version, using Umar's dumps (`UM-E4`):
fit the softmax temperature over the top hypotheses plus "other" on 2023 by minimising negative log-likelihood of the
answer part; select the answer threshold and the minimum information gain on 2024 with the frozen selection
procedure from FYP-I (`DEC-20261121-question-conditioned-selection`); pre-register; then test once on 2025. Report
ECE, accuracy against coverage, and the unsupported-suggestion rate beside the FYP-I version. Store parameters with
`ranker_version = hybrid_v2-v1`. Then turn on `SESSION_QUESTIONS_ENABLED` on staging by deploy.

**Tests.** Fitting on a fixture recovers a known temperature; the parameter loader refuses a mismatched
`ranker_version`; the policy chooses answer, ask or abstain correctly at the boundaries; live-question tests pass with
the flag on.

**Satisfied when.**
- [ ] Pre-registration committed with the sealed 2025 dump checksum before the 2025 run.
- [ ] 2025 results committed with intervals beside FYP-I's; the Research page shows both versions.
- [ ] `SESSION_QUESTIONS_ENABLED=true` on staging, visible in status; a live investigation asks a question.
- [ ] RQ4 paragraph rewritten in plain words for the new version.

**Evidence.** Decision file, results, receipts, staging screenshot. **Compute.** Laptop (fitting is light).
**Stop and ask.** The operating point; before opening the 2025 dump.

## US-E4 Academy foundation: case bank, cases, steps (FR-28, FR-29)

**Spec.** Build M07 on the session machinery you already own (`CONTRACTS_FYP2.md` section 4).
1. **Case bank builder** (runs on the VM, `J09`): from 2023 and 2024 correction pairs whose correction names a part,
   with a stated finding, a presenting text of reasonable length and coded fields present. Strip the finding with
   `split_symptom_and_finding`. Snapshot an evidence pool that obeys the leakage rule. Mark difficulty from where the
   answer ranked at the original's time (top 3: guided; lower: assessment). Freeze two disjoint held-out sets of eight
   cases each (sets A and B) with a fixed seed for the RQ5 tests; they never appear in practice. 2025 stays untouched.
   Load the bank into staging's `academy_cases` with a load script run by Umar. No FAA text enters git.
2. **Learner flow, guided mode:** pick a case, read the presenting text and coded fields, ask attribute questions
   (answered from the case's own coded fields, as in the FYP-I simulated technician), open evidence records, see the
   belief bars move, submit up to three ranked parts with a confidence from 0 to 100.
3. **Step recording (FR-29):** every question, evidence opening, hint and submission stored in `training_steps` with
   timestamps.
4. **Roles:** the `instructor` role; learners are any signed-in user of the organisation.

**Tests.** Builder eligibility rules on a fixture; leakage test (no case's pool contains its correction or anything
submitted later); held-out sets disjoint from practice; step recording for each step type; tenancy scoping; role
checks; frontend states.

**Satisfied when.**
- [ ] Case bank receipt with counts per difficulty and the held-out set checksums.
- [ ] A learner on staging can start a case, ask questions, open evidence and submit (FR-28, FR-29 Met).
- [ ] `ACADEMY_ENABLED=true` on staging; the leakage test runs in CI.
- [ ] Frontend definition of done met, including hangar mode.

**Evidence.** Receipt, decision file for eligibility rules, screenshots, tests. **Compute.** VM for the builder.
**Stop and ask.** Eligibility rules; the size of the held-out sets; any synthetic wording.

## US-E5 Academy scoring, feedback and history (FR-30, FR-31)

**Spec.** Score reasoning, not only the answer, along the proposal's dimensions (5.8.5), and show each with links to
the evidence. Definitions, used by the Academy and by the RQ5 study:

- **Answer accuracy:** top-1 correct if the first submitted part matches the case's canonical answer; top-3 correct if
  any of the three does.
- **Question efficiency:** for each question \(a_t\) the learner asks in belief state \(s_t\),
  \(e_t = \mathrm{EIG}(a_t \mid s_t) / \max_a \mathrm{EIG}(a \mid s_t)\), using the same expected-information-gain
  function as live questions; the case's question efficiency is the mean of \(e_t\) (questions asked when no attribute
  has positive gain are not scored).
- **Evidence selection precision:** of the records the learner opened and marked as relevant, the share that support
  the answer (records naming the answer part or its system code), as fixed when the case was built.
- **Correction recognition:** when the pool holds a superseded record relevant to the case, whether the learner
  flagged it.
- **Confidence calibration:** the Brier score of the stated confidence against top-1 correctness, over a learner's
  history.

After submission, the feedback page shows each dimension in words, the evidence behind it, and Halite's most
informative question path for the same case beside the learner's (the "Academy duel" moment). **Completion history
(FR-31):** a learner's own history by dimension over time. There is no composite rank and no leaderboard.

**Tests.** Each metric on hand-computed fixtures, including the zero-gain and no-superseded-record cases; feedback
links resolve to pool records; history aggregation; privacy (a learner cannot read another learner's attempts; an
instructor sees only their organisation).

**Satisfied when.**
- [ ] Every metric matches its fixture; definitions recorded in a decision file (they are the RQ5 instruments).
- [ ] FR-30 and FR-31 at least partial by Week 4 (feedback and history live), Met by the Mid.
- [ ] The duel view is rehearsed on one case.
- [ ] Frontend definition of done met.

**Evidence.** Decision file, tests, screenshots. **Compute.** Laptop. **Stop and ask.** The metric definitions
before freezing them; any wording shown to learners about their performance.

## US-E6 Human-studies setup: outreach log, protocols, recruitment

**Spec.** Make the studies in `docs/fyp2/HUMAN_STUDIES.md` real from Week 1: create
`docs/fyp2/studies/outreach_log.md` with the table in section 6.4; finalise the message template and one-page summary
with the supervisor's name; prepare the information sheet and consent forms; ask the supervisor about ethics approval
and record the answer in Form 10; draft the UAT task script and the RQ5 protocol; open recruitment for the learner
study through aerospace departments and faculty. Agents draft documents and analysis code only.

**Tests.** The RQ5 analysis code (permutation test, Hedges' g with bootstrap interval) on a synthetic fixture with a
known effect; SUS scoring function on known questionnaires.

**Satisfied when.**
- [ ] Outreach log live with real entries made by the team (at least 15 by Week 4).
- [ ] Ethics answer recorded in Form 10; consent and information sheets ready.
- [ ] UAT plan and RQ5 protocol drafted for the Early gate; analysis code tested.
- [ ] One paragraph for Form 10 `FIN-003` written once Umar's `UM-E10` results land: what the temporal split
      means for belief fitting and the simulated-technician experiment (Shahmeer writes the integrity paragraph).

**Evidence.** Log, drafts, tests, the `FIN-003` paragraph. **Compute.** Laptop.
**Stop and ask.** Every participant-facing text; every outreach message before it is sent.
