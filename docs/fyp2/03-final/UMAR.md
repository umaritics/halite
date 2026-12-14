# FYP-II Final: Muhammad Umar (reproducibility, handover, guest workspace, job-fair operations)

| Version | Date | Author | Status |
| --- | --- | --- | --- |
| 1.0 | 14 Dec 2026 | Team Halite (drafted with agent assistance) | Proposed |

Read `docs/fyp2/README.md`'s file list and the Mid file first. No new scope in this stage.

| ID | Package | Tier | When |
| --- | --- | --- | --- |
| `UM-F1` | Final reproducibility run and numbers freeze | Must | Weeks 10 to 11 |
| `UM-F2` | Handover: deployment documentation and outsider install 2 | Must | Weeks 13 to 14 |
| `UM-F3` | Guest workspace for the job fair | Should (Must if the QR code stays on the poster) | Weeks 9 to 11 |
| `UM-F4` | Job-fair operations and the V1 final chapter | Must | Weeks 12 to 15 |

---

## UM-F1 Final reproducibility run and numbers freeze

**Spec.** Regenerate every committed research table (V1, and the V2 and V3 tables their owners list) from a clean
checkout of the release candidate on the VM (`J15`), compare with the committed files, and explain any difference.
Then freeze: the Lab and Research pages, the report and the poster all read these files.

**Tests.** A comparison script that diffs regenerated against committed results with a stated tolerance (zero for
deterministic tables).

**Satisfied when.**
- [ ] Every table reproduces, or each difference is explained in a decision file.
- [ ] The README lists one command per table, verified by the run.
- [ ] Results files frozen at a commit named in the report.

**Evidence.** Receipts, comparison report. **Compute.** VM. **Stop and ask.** Any difference that changes a reported
conclusion.

## UM-F2 Handover: deployment documentation and outsider install 2

**Spec.** Write the deployment half of the handover package (`03-final/README.md` section 7): package and deployment
diagrams that match the running system, build and run instructions for each profile, the configuration and tool
manual, credentials handling (no values), and the operations runbooks from `UM-M2`. Then run outsider install 2: a
person outside the team installs and operates Halite in a target-like environment from the package alone and
completes UAT tasks T1 and T2.

**Tests.** The outsider's run is the test; every command in the documents is executed during it.

**Satisfied when.**
- [ ] Diagrams and manuals committed and referenced from the report.
- [ ] Outsider install 2 report: time to first answer, issues, fixes; NFR-09 Met with it.

**Evidence.** `docs/fyp2/03-final/HANDOVER.md`, `OUTSIDER_INSTALL_2.md`. **Compute.** VM or a clean machine.
**Stop and ask.** Who the outsider is (with their consent).

## UM-F3 Guest workspace for the job fair

**Spec.** The `guest` profile (`CONTRACTS_FYP2.md` section 6) on a separate deployment or a separate workspace: a
read-only `viewer` role, a demo workspace with public FAA data, per-client rate limits, quota-guarded model calls with
the templated fallback, a nightly reset (`J13`), and a QR code to it for the poster and handout. Usable on a phone.

**Tests.** Every write route refused for `viewer`; rate limit enforced; reset restores a known state; the isolation
suite treats the guest workspace like any other; phone-width screenshots.

**Satisfied when.**
- [ ] The QR code opens a working guest workspace on two different phones.
- [ ] A load check at the expected booth traffic passes without affecting the main staging workspaces.
- [ ] If not ready by Week 11, the QR code is removed from the poster and handout.

**Evidence.** Tests, screenshots, load check. **Compute.** VM. **Stop and ask.** The rate limits and the model quota.

## UM-F4 Job-fair operations and the V1 final chapter

**Spec.** On job-fair days: freeze deploys and batch jobs, monitor staging and the guest workspace, keep the sovereign
laptop and the backup recording ready. Write the V1 chapters of report v4.0 from the frozen files: retrieval design
with rationale, the two suites, RQ1 to RQ3 with ablations and failure analysis, the time machine, load and reliability
results, deployment profiles. Write the reflective account (`03-final/README.md` section 4) by hand.

**Satisfied when.**
- [ ] No unplanned outage during booth hours; any incident written up.
- [ ] V1 chapters merged into report v4.0; reflective account written by Umar.

**Evidence.** Incident notes if any, report chapters. **Compute.** Laptop.
