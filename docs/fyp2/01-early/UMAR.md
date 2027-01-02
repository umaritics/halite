# FYP-II Early: Muhammad Umar (V1 Retrieval and Ranking, staging, compute)

| Version | Date | Author | Status |
| --- | --- | --- | --- |
| 1.0 | 14 Dec 2026 | Team Halite (drafted with agent assistance) | Proposed |

You are the coding agent for Muhammad Umar. Umar owns V1 Retrieval and Ranking (`backend/retrieval/`,
`backend/evaluation/`, `features/retrieval/`, `features/evaluation/`, `features/graph/`), staging, deployment, and
in FYP-II the overnight compute queue and the system status page. Read the files listed in `docs/fyp2/README.md`
first. FYP-I background: `docs/plan/AGENT_GUIDE_UMAR.md`, `docs/plan/BENCHMARK_PROTOCOL.md`,
`knowledge/decisions/DEC-20261207-retrieval-v2-symptom-part.md`.

Starting facts (verify before relying on them): staging serves `RETRIEVAL_MODE=hybrid_v2` over 2,079 Aura records.
B7 on 2025 (n = 141): 33.3% top-1 [26.2, 41.8], 42.6% top-3, 51.8% top-5; B7-lite 31.9% top-1; B5 20.6% top-1
(`backend/evaluation/artifacts/b7_test_2025.json`). Dense vectors were never built for the full corpus. Suite A
exists in `backend/evaluation/suite_a.py` but never ran at full size (Form 10 `OPEN-001`).

| ID | Package | Tier | When |
| --- | --- | --- | --- |
| `UM-E1` | Compute steward and VM baseline | Must | Break, part 1 |
| `UM-E2` | Suite A at full size (RQ1), closes `OPEN-001` | Must | Break to Week 1 |
| `UM-E3` | Dense signal over the full corpus (RQ2), pre-registered | Must | Break to Week 2 |
| `UM-E4` | Ranking dumps for Usman's belief re-fit | Must | Break, part 2 |
| `UM-E5` | Staging capacity, backups, the tenancy migration and V1 scoping | Must | Break to Week 2 |
| `UM-E6` | The time machine (RQ3 on every pair) | Must | Break to Week 2 |
| `UM-E7` | Graph explorer and evidence paths | Must | Weeks 2 to 3 |
| `UM-E8` | System status page (M09 health, versions) | Must | Week 3 |
| `UM-E9` | Panel action `FIN-001`: why a graph database, measured | Must | Weeks 1 to 4 |
| `UM-E10` | Panel action `FIN-003`: temporal split against merged data, measured | Must | Weeks 1 to 4 |

---

## UM-E1 Compute steward and VM baseline

**Spec.** Make the VM a dependable overnight machine for the whole team, following `docs/fyp2/COMPUTE_RUNBOOK.md`.
Create `docs/compute/QUEUE.md` (job cards), `docs/compute/receipts/` and a runner script under `scripts/vm/` that
starts a capped throw-away container at a pinned commit, records peak memory and writes the receipt. Measure the
machine (`nproc`, `free -h`, `df -h`, `docker stats`) and record it in the runbook's section 2. Run the calibration
night `J01` and replace the first estimates in the runbook's job list with measured ones.

**Tests.** A dry-run mode of the runner that prints the container command and the receipt it would write; a unit
test of the receipt builder (fields present, checksums computed, timestamps timezone-aware).

**Satisfied when.**
- [x] Machine facts measured and written into the runbook, with the date (`2026-12-30`).
- [x] `J01` receipt committed (`docs/compute/receipts/J01-20261230-calibration.json`); runbook job estimates replaced by measured rates.
- [x] A teammate can add a job card by pull request (`docs/compute/QUEUE.md`) and Umar can run it with one command (`scripts/vm/run_job.py --job-id <ID>`).
- [x] Staging health unchanged during and after the calibration night (`/api/health` before and after: `status=ok`, `2,085` records, `hybrid_v2`).

**Evidence.** `docs/compute/receipts/J01-20261230-calibration.json` (and `.summary.json`), `docs/fyp2/COMPUTE_RUNBOOK.md`, `docs/compute/QUEUE.md`, `scripts/vm/run_job.py`, `scripts/vm/j01_calibration.py`, `backend/tests/test_vm_job_runner.py`.
**Compute.** VM. **Stop and ask.** Before changing any staging container limit.

## UM-E2 Suite A at full size (RQ1), closes OPEN-001

**Spec.** Run Suite A (system identification) at full size: 2,000 queries sampled with a fixed seed from 2024 for
selection, and later 2,000 from 2025, plus the masked variant. A hit shares the 4-digit system code and the
canonical part. Rankers: B0 to B7, including B4 (graph only). Metrics: Recall@10, MRR and nDCG@10 with 95% bootstrap
intervals (1,000 resamples). Before the 2025 run, write a short pre-registration naming which comparison answers
RQ1 ("graph-constrained against keyword retrieval"): B4 alone against B2, and B2 with graph scope masks against B2
over the whole fleet.

**Tests.** Existing Suite A unit tests pass; a leakage test proves no query sees its own chain or a later record; a
50-query fixture run in CI reproduces committed fixture numbers exactly.

**Satisfied when.**
- [ ] 2024 results committed for every ranker with intervals and receipts.
- [ ] Pre-registration decision file committed before the single 2025 run.
- [ ] 2025 results committed; the Evaluation Lab shows a Suite A tab (n, year, commit, intervals).
- [ ] Form 10 `OPEN-001` marked Done with the evidence link.
- [ ] A paragraph answers RQ1 in plain words, including if graph-constrained retrieval does not help.

**Evidence.** `backend/evaluation/artifacts/suite_a_*.json`, receipts, decision file, Lab screenshot.
**Compute.** VM (`J02`). **Stop and ask.** Which comparison is the RQ1 answer; before touching 2025.

## UM-E3 Dense signal over the full corpus (RQ2), pre-registered

**Spec.** Build the `BAAI/bge-small-en-v1.5` embedding cache for the full offline corpus on the VM (memory-mapped
`.npy`, batch size chosen to stay inside the batch budget, checkpointed). Then test whether adding the dense signal
to B7 helps: a 2024 sweep over the dense weight and pool size, frozen in a new config file, then one 2025 run. This
is a new method version; B7's published numbers stay beside it.

**Tests.** Embedding cache integrity check (row count equals corpus rows, no NaN, unit-norm rows, checksum); the
existing `FakeEmbedder` tests; a fixture run proving the dense path obeys the visibility prefix.

**Satisfied when.**
- [ ] Cache built with a receipt (rows, size, peak memory, runtime).
- [ ] 2024 sweep logged; config frozen and committed before the 2025 run, in a decision file.
- [ ] 2025 result committed with intervals, and the RQ2 table (B3 against B5, B7, B7 with dense) in the Lab.
- [ ] `RETRIEVAL_MODE` on staging changes only if the new version wins on 2025 and the API stays inside 512 MB; otherwise
      the result is reported and staging stays on `hybrid_v2`.

**Evidence.** Receipts `J03`, `J04`; config file; decision file; Lab screenshot.
**Compute.** VM. **Stop and ask.** Before the 2025 run; before any staging mode change.

## UM-E4 Ranking dumps for Usman's belief re-fit

**Spec.** Usman's beliefs were fitted on the older ranker and live questions stay off until they are re-fitted for
`hybrid_v2-v1` (`knowledge/context/01_domain_scope_deferred.md`). Produce ranking dumps for the 2023, 2024 and 2025
correction pairs with the production ranker: per pair, the ranked parts with scores, evidence IDs and
`ranker_version`, in the format in `CONTRACTS_FYP2.md` section 5. The 2025 file is written but handed over sealed:
Usman opens it only for his single pre-registered test.

**Tests.** Schema validation of every line; a determinism check (two runs on 20 pairs give identical output); the
leakage rule applied to each pair's query.

**Satisfied when.**
- [ ] Three files with checksums and a receipt; Usman confirms the schema works with his fitting code.
- [ ] The 2025 file's checksum is recorded in Usman's pre-registration before he opens it.

**Evidence.** Receipt `J05`, checksums in `docs/compute/`. **Compute.** VM. **Stop and ask.** If any pair cannot be
ranked (missing fields), before dropping it.

## UM-E5 Staging capacity, backups, the tenancy migration and V1 scoping

**Spec.**
1. **Capacity.** Read the Aura instance's plan limits and current node and relationship counts. Write them down
   with the date. Decide with the team: keep the staging corpus at its current size with operator workspaces, grow
   it by whole operator slices up to a stated headroom, or move to self-hosted Neo4j (which competes with Ollama for
   memory). Record the decision.
2. **Backups.** Automate the graph backup procedure used before the FYP-I migration and a `pg_dump`, nightly, keeping
   seven copies, with a restore tested once on a scratch instance (the full rehearsal is `UM-M2`).
3. **Tenancy migration.** Run Shahmeer's `002_tenancy_org_scope.py` on staging: backup, dry run, compare counts per
   operator with the mapping file, real run, verify, hand back for the flag flip.
4. **Scope V1.** Make every V1 graph query and in-memory index honour the organisation (`for_org()`, an `org_id`
   array beside `record_id`), with Cypher and memory-store branches and contract tests.

**Tests.** Tenancy contract tests for every V1 route with the flag on; the isolation suite passes for V1 routes;
backup script dry run; restore check on the scratch instance.

**Satisfied when.**
- [ ] Capacity numbers and the decision recorded in a decision file.
- [ ] Nightly backups running with a receipt; one restore verified.
- [ ] Migration receipts: dry-run counts, real-run counts, per-operator totals that sum to the record count.
- [ ] Every V1 route passes the isolation suite with `TENANCY_ENFORCED=true`.

**Evidence.** Decision file, receipts, CI run. **Compute.** VM and Aura.
**Stop and ask.** The capacity decision; before the real migration run (needs Shahmeer's go and a fresh backup).

## UM-E6 The time machine (RQ3 on every pair)

**Spec.** A page (inside the Evaluation Lab or `features/replay/`) that replays one correction pair through time.
A slider moves knowledge time across three marked moments: before the original report, after the original, after
the correction. At each position the page shows the ranking `rank(..., as_of=t)` would have produced, with the
original part and the corrected part highlighted, and a toggle that turns correction demotion off. Below it, the
aggregate RQ3 measure over all 2025 pairs where the part changed: the **misleading-top-answer rate**, the share of
pairs where the original (later corrected) part is still ranked first after the correction is known, with demotion
on and off, with 95% intervals. Backend: `GET /api/retrieval/replay?pair_id=&as_of=` (contract section 5).

**Tests.** Replay endpoint contract test; a test that a pair's correction is invisible before its submission time;
the aggregate computed on a fixture matches a hand-computed value; frontend tests for every state (no pair selected,
loading, model-free success, error).

**Satisfied when.**
- [ ] Works for every pair in the staging pair file, using the production ranker.
- [ ] The aggregate RQ3 numbers are committed with intervals and shown on the page.
- [ ] The slider's moment of change is the signature-moment demo (master plan section 10), rehearsed once.
- [ ] Frontend definition of done met (`FRONTEND_STANDARDS.md` section 18).

**Evidence.** Results file, screenshots, test run. **Compute.** Laptop; aggregate over 2025 pairs on the VM if slow.
**Stop and ask.** The exact definition of "misleading" if a pair's original part is UNKNOWN.

## UM-E7 Graph explorer and evidence paths

**Spec.** Complete M03's remaining proposal features: graph traversal, subgraph view and evidence-path exploration
(FR-14). From any ranked part in an investigation or the evidence search, "Why this part?" opens the path that
supports it: aircraft, the reports that mention the part, other aircraft with the same part and system, and any
`SUPERSEDES` link that changed it. Paths are bounded (depth at most 3, at most 300 nodes) and show only stored edges.
A 2D path view explains; the existing 3D view stays for overview.

**Tests.** Path queries on Cypher and memory-store branches with a contract test; depth and node caps enforced;
tenancy scoping; p95 measured on staging; frontend states.

**Satisfied when.**
- [ ] "Why this part?" works from the investigation and the evidence search.
- [ ] p95 at most 800 ms on staging over 50 recorded path requests.
- [ ] No edge is drawn that is not stored; `SUPERSEDES` is styled apart, as in FYP-I.
- [ ] Frontend definition of done met.

**Evidence.** Latency file, screenshots, tests. **Compute.** Laptop. **Stop and ask.** Before adding any new
relationship type to the graph.

## UM-E8 System status page (M09 health and versions)

**Spec.** An admin-only page and `GET /api/ops/status` (contract section 5) that show, from live and committed
sources only: deployment profile and external calls; git SHA and release tag; flags and their values; ranker,
integrity model, belief parameters and prompt versions; corpus fingerprint and record counts per operator; last
backup; last load test and last isolation-suite result from committed result files, each with its date and commit.

**Tests.** Route contract and admin-only test; isolation suite; each panel's states; a test that a missing source
shows "not yet measured", never a default number.

**Satisfied when.**
- [ ] Every value on the page traces to a live endpoint or a committed file named on hover.
- [ ] Non-admins get 403; the page passes the isolation suite.
- [ ] Frontend definition of done met.

**Evidence.** Screenshots, tests. **Compute.** Laptop. **Stop and ask.** Before exposing any value that could help
an attacker (internal hostnames, keys, paths).

## UM-E9 Panel action FIN-001: why a graph database, measured

**The panel asked** why Halite uses a graph database instead of another NoSQL database. Answer it with research and a
measurement, not only an argument.

**Spec.**
1. **Frame it correctly.** Neo4j is itself a NoSQL database (the graph family). The real question is graph model
   against the document and key-value models (MongoDB, DynamoDB, Redis-style stores) and against relational with
   JSON columns. Write a one-page comparison from primary sources (vendor documentation, a survey paper on NoSQL data
   models, and the graph-database literature), cited.
2. **Name the workload.** Halite's defining queries are relationship queries whose links change after the data is
   written: supersession chains (`SUPERSEDES` with provenance on the edge: method, confidence, decided by, decided
   at), aircraft to reports to part to other aircraft with the same part, evidence paths for "Why this part?", and
   fault cases grouping a report with its corrections. Also state honestly what does not use the graph: BM25, dense
   and reranker scoring run in-process over arrays, so the graph is the system of record and the relationship engine,
   not the search engine.
3. **Measure it.** Implement three representative queries on the staging corpus in Neo4j and in a document model,
   using PostgreSQL JSONB (already in the stack, so no new dependency) as the document store, with recursive queries
   where needed: (a) resolve the current valid report for a chain of corrections, (b) the depth-3 evidence path for a
   ranked part, (c) all reports on other aircraft sharing a part and system with this one. Compare p50 and p95
   latency over 100 runs, number of round trips, query and code size, and what happens when a correction link is
   added or reversed after the fact (how many documents must be rewritten). A MongoDB comparison is optional and only
   in an offline script with Umar's approval of the dependency.
4. **Conclude with the trade-off.** What the graph costs us (Aura limits, a second store, operations) and when a
   document store would have been the right choice.

**Tests.** The comparison scripts check that both implementations return the same IDs for every query before timing
them.

**Satisfied when.**
- [ ] Decision record `DEC-...-graph-vs-document-store` with the cited comparison, the measurements and the trade-off.
- [ ] Results file with receipts; a design-rationale paragraph and table ready for report v3.0 chapter 5.
- [ ] Umar can give the answer in 30 seconds and in 3 minutes (added to the job-fair question bank).
- [ ] Form 10 `FIN-001` marked Done with the evidence link.

**Evidence.** Decision file, results file, report paragraph. **Compute.** Laptop against a copy of the staging corpus,
never against staging. **Stop and ask.** The three queries; the conclusion is Umar's to write.

## UM-E10 Panel action FIN-003: temporal split against merged data, measured

**The panel asked** why we did not merge the yearly datasets and instead trained on earlier years and tested on a
later year. Answer it with an experiment.

**Spec.**
1. **State what we actually do.** Evaluation already merges the past: for a 2025 test query, B7's full-prefix index
   holds every report submitted before that query (all of 2023 and 2024 and the earlier part of 2025), and the
   association model is fitted on 2023 and 2024 together; 2023 alone is used only while tuning on 2024
   (`DEC-20261207-retrieval-v2-symptom-part`). The production model is trained on all three years. What we refused to
   do is let a test query see records from its own future, which a random split over pooled data does. Verify these
   statements against the code before using them.
2. **Explain why, from our data.** A deployed system always predicts the future from the past; in 787 of 981
   correction pairs the correction repeats at least 80% of the original's words, so a random split puts near-copies on
   both sides; reports cluster by aircraft and fault episode; vocabulary and fleet mix drift by year.
3. **Measure the difference without touching 2025.** On 2023 and 2024 only, run the production ranker on Suite B under
   (a) the temporal protocol, fit on 2023 and evaluate on 2024, and (b) a pooled random split, 5 folds over 2023 and
   2024 together with the same number of evaluation pairs, and (c) a pooled split grouped by correction chain and
   aircraft (leak-controlled pooling). Report top-1, top-3 and top-5 with intervals for each. The expected pattern is
   that random pooling inflates the numbers and grouped pooling recovers most of the gap; report whatever happens.
4. **Hand the result to the other verticals.** Shahmeer and Usman each write one paragraph on what the same choice
   means for integrity calibration and belief fitting, citing this result.

**Tests.** Fold assignment is deterministic with its seed; a test proves the grouped split never puts two reports of
one correction chain or one aircraft episode in different folds; the leakage counter reports how many test queries
have a near-duplicate in training under each protocol.

**Satisfied when.**
- [ ] Results for the three protocols committed with intervals, the near-duplicate leakage counts and receipts.
- [ ] Decision record and a report v3.0 paragraph and table; paragraphs from Shahmeer and Usman added.
- [ ] Each of the three can give the answer in 30 seconds.
- [ ] Form 10 `FIN-003` marked Done with the evidence link.

**Evidence.** Results file, decision file, report text. **Compute.** VM (`J16`). **Stop and ask.** The grouping rule
for "episode"; anything that would touch 2025.
