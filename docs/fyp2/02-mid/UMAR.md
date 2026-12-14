# FYP-II Mid: Muhammad Umar (load, reliability, deployment, final retrieval results)

| Version | Date | Author | Status |
| --- | --- | --- | --- |
| 1.0 | 14 Dec 2026 | Team Halite (drafted with agent assistance) | Proposed |

Read `docs/fyp2/README.md`'s file list and `01-early/UMAR.md` first. This stage turns Halite from "works on staging"
into "proven under load, recoverable, installable by a stranger". Gate 4 of the handbook asks for exactly this:
non-functional targets measured, deployment and rollback rehearsed rather than described.

| ID | Package | Tier | When |
| --- | --- | --- | --- |
| `UM-M1` | Performance and load testing (NFR-02, NFR-03) | Must | Weeks 5 to 6 |
| `UM-M2` | Reliability: degradation table, restore and rollback rehearsals | Must | Weeks 6 to 7 |
| `UM-M3` | Deployment profiles, the sovereign bundle, outsider install 1 | Must | Weeks 5 to 7 |
| `UM-M4` | RQ1 to RQ3 consolidation, error analysis v2, Lab final | Must | Weeks 6 to 7 |
| `UM-M5` | Part-name alias curation with human approval | Should | Week 7, only if the Must tier is merged |

---

## UM-M1 Performance and load testing (NFR-02, NFR-03)

**Spec.** Agree the test load with the team and write it down before measuring (the proposal says "under the agreed
test load"). Proposed: 25 virtual users, a 2-minute ramp, 10 minutes steady, 1 to 3 seconds of think time, over a
realistic mix of non-generation endpoints (assets list, asset history, records page, evidence search with
`hybrid_v2`, integrity dashboard, reliability series, Academy case list, status). Generation endpoints (chat,
explanations) are measured separately at 3 concurrent users for median, p95 and timeout rate. Scripts in
`scripts/load/` (k6), run from the HP laptop or a CI runner against staging, never from the VM itself. Three runs;
fix the three slowest endpoints; run again.

**Tests.** The load scripts check response codes and shapes, not only timings; a smoke mode with 2 users runs in CI
against the local stack.

**Satisfied when.**
- [ ] The agreed load is recorded in a decision file before the first measured run.
- [ ] Non-generation p95 at most 500 ms per endpoint and error rate under 1% on the final run, or a written
      disposition for any endpoint that misses, with its cause.
- [ ] Generation latency reported (median, p95, timeouts) for the staging and sovereign profiles.
- [ ] Results committed and shown on the status page (`UM-E8`); NFR-02 and NFR-03 updated in the scorecard.

**Evidence.** `docs/fyp2/02-mid/results/load_*.json`, decision file, status screenshot. **Compute.** HP laptop.
**Stop and ask.** The agreed load; before any load run during a teammate's demo or a freeze window.

## UM-M2 Reliability: degradation table, restore and rollback rehearsals

**Spec.** Prove that Halite fails well and recovers.
1. **Degradation table:** for each failure, the expected behaviour and a test that checks it. At least: Ollama down,
   Gemini down or over quota, model slower than its deadline, Aura unreachable, PostgreSQL down, a bad deploy.
   Expected behaviour is honest: deterministic content stays, the failing part says what failed, nothing is invented.
2. **Restore rehearsal:** restore the latest graph backup and `pg_dump` into scratch instances; verify counts per
   operator and run the smoke checks against them; measure the time to restore (RTO) and state the data-loss window
   from the backup interval (RPO).
3. **Rollback rehearsal:** in an agreed quiet window, roll staging back to the previous release through the deploy
   workflow's rollback path, verify health and version, then roll forward; time both.

**Tests.** Automated tests for every row of the degradation table that can run in CI (with services stopped or mocked);
the rest as a manual checklist with timestamps.

**Satisfied when.**
- [ ] Degradation table committed; every row has a passing test or a dated manual check.
- [ ] Restore and rollback each done once, with measured times, written as runbooks a teammate could follow.
- [ ] No open Critical or High reliability defect at the Mid.

**Evidence.** `docs/fyp2/02-mid/RELIABILITY.md`, receipts, CI runs. **Compute.** VM and a scratch database.
**Stop and ask.** The rollback window; before restoring anything onto a live instance.

## UM-M3 Deployment profiles, the sovereign bundle, outsider install 1

**Spec.** Implement `DEPLOY_PROFILE` (`CONTRACTS_FYP2.md` section 6) with Usman, who owns the adapter side.
1. **Production-style release:** staging serves a release tag with a changelog; versions pinned; nightly backup on.
2. **Sovereign bundle** in `deploy/sovereign/`: one `docker compose up` that runs the API, PostgreSQL, a local graph
   with a public FAA demo slice in operator workspaces, Ollama with the chosen local model, and the built frontend,
   with no outbound calls. State the hardware it needs from measurement (for example 16 GB for a 7B model, 8 GB with
   `phi4-mini`).
3. **No-egress test** in CI: start the sovereign profile on a network with no internet; ranking, evidence, questions,
   the Academy and a local or templated explanation still work.
4. **Outsider install 1:** a classmate outside the team installs the sovereign bundle on their own machine using only
   the README. Record the time to the first answer, every question they asked and every fix made to the README.

**Tests.** Profile startup tests; the no-egress CI job; README commands checked by the outsider, not by us.

**Satisfied when.**
- [ ] `/api/health` shows the profile and `external_calls`; the sovereign profile reports `none`.
- [ ] The "pull the cable" moment works on the M4 three times in a row.
- [ ] Outsider install 1 completed with a written report (time to first answer, issues, fixes); target under 60 minutes.
- [ ] NFR-09 updated with the outsider's result.

**Evidence.** `deploy/sovereign/README.md`, CI runs, `docs/fyp2/02-mid/OUTSIDER_INSTALL_1.md`. **Compute.** M4 and the
outsider's machine. **Stop and ask.** Which demo slice to bundle (size, licence note); the outsider's identity is
recorded with their consent.

## UM-M4 RQ1 to RQ3 consolidation, error analysis v2, Lab final

**Spec.** Bring V1's research to its final shape for the Mid. One ablation table for the production ranker (remove one
signal at a time: abbreviation expansion, full-prefix BM25, reranker, dense if adopted, demotion) on 2024, plus the
final 2025 numbers already committed. Umar reads and classifies 30 new misses of the production ranker by cause,
by hand, as in FYP-I. The Evaluation Lab shows RQ1, RQ2 and RQ3 with plain-language answers and limits beside each.

**Tests.** Ablation runs reproduce from one command; Lab tests read committed files only (no hand-typed numbers).

**Satisfied when.**
- [ ] Ablation table and the 30-case error analysis committed (the classification is Umar's own work).
- [ ] The Lab answers RQ1 to RQ3 in plain words with n, year, intervals and the commit.
- [ ] The V1 report chapter for v3.0 drafted from these files.

**Evidence.** Results files, error-analysis sheet, Lab screenshots. **Compute.** VM (`J12`).
**Stop and ask.** None for the code; the error classification and the plain-language answers are Umar's to write.

## UM-M5 Part-name alias curation with human approval (Should)

**Spec.** FAA part names vary ("ELEC CONNECTOR", "CONNECTOR, ELECTRICAL"). Propose alias clusters by text and
embedding similarity, and let an admin approve or reject each cluster in a small curation page; approved aliases feed
`common/part_canon.py` as a versioned list. Distinct physical concepts are never merged automatically.

**Tests.** Clustering on a fixture; approval writes a new version; ranking uses only approved aliases.

**Satisfied when.**
- [ ] At least one approved alias version in use; its effect measured on 2024 before any 2025 use.

**Evidence.** Decision file, results. **Compute.** Laptop. **Stop and ask.** Every cluster is approved by Umar.
