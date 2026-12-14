# Compute runbook: overnight jobs on the VM

| Version | Date | Author | Status |
| --- | --- | --- | --- |
| 1.0 | 14 Dec 2026 | Team Halite (drafted with agent assistance) | Proposed. Umar owns it |

## 1. The rule

**Any job expected to run longer than about 45 minutes, or overnight, runs on the VM through Umar's queue.** This
covers benchmark runs, embedding builds, model classification batches, ranking dumps, case-bank builds, extraction
evaluations and full reproducibility runs. The M4 stays free for attended model work and demos; the Asus and the HP
stay free for development.

- The **requester** (the owner whose research it is) writes the script, the job card and the success check, and owns
  the result and its interpretation.
- The **steward** (Umar) checks the card, schedules it, runs it, watches it, and returns a receipt. He does not edit
  the requester's code; if it fails, he returns the log and the requester fixes it.

## 2. The machine and its budget

| Fact | Value | Check on day one (`UM-E1`) |
| --- | --- | --- |
| CPU | 4 vCPU, no GPU | `nproc` |
| Memory | About 8 GB (7.6 GiB reported in FYP-I) | `free -h` |
| Disk | About 76 GB | `df -h /` and the Docker data root |
| Reserved by staging | `halite-ollama` 4 GB and 2 CPU, `halite-api` 512 MB and 1 CPU, `halite-postgres` 256 MB and 0.5 CPU | `docker stats --no-stream` |
| Graph | Neo4j Aura (cloud), not on the VM | `/api/health` |

**Batch budget while staging runs: about 2.5 GB RAM and 1.5 CPU.** A job that needs more must either use Ollama
(which is already reserved) or be split. Never stop staging containers to make room unless the team agreed and no
evaluation, rehearsal or teammate demo is scheduled within 24 hours.

## 3. The job card

Every job is a card in `docs/compute/QUEUE.md`, added by the requester in a pull request. Umar does not run a job
without a card.

```markdown
### J-2027-01-04-SH-integrity-top3-2024
- Requester: Shahmeer           Work package: SH-E4
- Purpose: top-3 candidate classification with phi4-mini on the masked 2024 select set
- Commit to run: <full 40-character SHA on main or the requester's pushed branch>
- Command: cd backend && python -m integrity.bench.run --split select --masking M2 --candidates 3 --out <dir>
- Inputs: bench_2024_M2.jsonl (sha256 …), model phi4-mini (Ollama digest …)
- Split touched: 2024 only (2025 locked)        Writes to staging: no
- Needs Ollama: yes            Expected peak RAM outside Ollama: 600 MB      Expected runtime: measured 50 items → extrapolated 7 h
- Checkpointing: writes partial results every 25 items; resumes with --resume
- Success check: output has one row per input pair; no provider errors above 1%
- Abort if: provider error rate above 5% for 30 minutes, or free disk below 15 GB
- Outputs: predictions JSONL (large, stays on the VM), summary JSON (small, returned)
```

Required fields: commit SHA, exact command, inputs with checksums, the split touched, whether it writes to staging,
peak memory, runtime estimate from a measured sample, checkpointing for jobs over two hours, success check, abort
conditions, outputs.

## 4. The receipt

Every run, successful or not, leaves a receipt in `docs/compute/receipts/<job-id>.json`:

```json
{
  "job_id": "J-2027-01-04-SH-integrity-top3-2024",
  "requester": "Shahmeer",
  "steward": "Umar",
  "commit": "…",
  "command": "…",
  "inputs": {"bench_2024_M2.jsonl": "sha256:…"},
  "split": "select",
  "started_at": "2027-01-04T23:10:02+05:00",
  "finished_at": "2027-01-05T06:41:55+05:00",
  "exit_code": 0,
  "peak_rss_mb": 612,
  "cpu_limit": 1.5,
  "memory_limit_mb": 2560,
  "outputs": {"summary.json": "sha256:…", "predictions.jsonl": "stored on VM: /home/umar/halite-compute/outputs/…"},
  "notes": "2 provider timeouts retried; 0 failures"
}
```

A number produced on the VM is quoted in a report or on a page only with its receipt ID beside the result file.

## 5. Running a job

Umar runs every job in a fresh, capped, throw-away container from a clean checkout of the exact commit:

1. `git -C /home/umar/halite-compute/src fetch && git -C … checkout --detach <sha>`; never run from the deploy
   directory `/home/umar/halite`, which staging builds from.
2. Start the container with limits (`--cpus 1.5 --memory 2.5g`), the source mounted read-only, the inputs mounted
   read-only and one writable output directory. Attach it to the compose network only if it needs Ollama.
3. Run it under `tmux` or `nohup` with `nice` and `ionice`, logging to a file, wrapped in `/usr/bin/time -v` so the
   peak memory is recorded.
4. Check the first ten minutes: progress lines, memory, no errors. Then leave it.
5. In the morning: write the receipt, commit the receipt and small outputs to `docs/compute/`, tell the requester.

The requester copies small result files into their own results folder in their own pull request, citing the receipt.
Large outputs (embedding caches, prediction files, ranking dumps) stay under `/home/umar/halite-compute/outputs/`
and are referenced by path and checksum; jobs that need them run on the VM too.

### 5.1 Jobs that use the model

- Batch classification shares the staging Ollama container (`OLLAMA_NUM_PARALLEL=1`), so staging chat slows while it
  runs. Model batches run **only in the night window** and never on the night before an evaluation or rehearsal.
- The job must use the same model and prompt version that staging uses, or say clearly in the card why not.

## 6. Schedule and freeze windows

| Window | Rule |
| --- | --- |
| Night window, 23:00 to 07:00 PKT | Heavy and model jobs run here |
| Daytime | Light jobs only (under 1 CPU and 1 GB), and only if no teammate is demonstrating |
| Freeze | From 48 hours before each evaluation, rehearsal recording and job-fair day until it ends: no batch jobs, no deploys except agreed fixes |
| One heavy job at a time | Two jobs fighting for 1.5 CPUs both run slower than one after the other |

Queue priority: gate-blocking jobs first (the next gate's checklist), then research jobs in the order the stage
README lists them, then everything else.

## 7. Safety

- Batch jobs never write to staging databases. Jobs read offline corpus files or a read-only export. The two
  exceptions (the tenancy migration and the integrity re-triage) are staging operations, not batch jobs: they need a
  backup first, the owner's written go, and a dry run whose counts are checked before the real run.
- 2025 stays locked. A card that touches 2025 names the pre-registration decision file and the test-unlock reason,
  and the requester confirms in writing the night it runs.
- Keep at least 15 GB of disk free. Delete outputs that the requester has confirmed copied, after a week.
- Secrets never appear in cards, commands or logs. Jobs read them from the environment.
- Never pull a new model, upgrade Ollama or change the API container from a batch job.

## 8. FYP-II job list

Runtimes below are first estimates. Each is replaced by a measured estimate on the calibration night (`J01`).

| ID | Job | Requester | Work package | Needs model | First estimate | Stage |
| --- | --- | --- | --- | --- | --- | --- |
| J01 | Calibration night: time 1,000 embeddings, one BM25 build over the full corpus, 50 `phi4-mini` classifications, 50 B7 rankings | Umar | `UM-E1` | Yes | 1 to 2 h | Break |
| J02 | Suite A at full size (2,000 queries, plus masked), all rankers, 2024; then 2025 once | Umar | `UM-E2` | No | Several hours per ranker set | Break, Week 1 |
| J03 | Dense `bge-small` cache over the 196k corpus, memory-mapped `.npy` | Umar | `UM-E3` | No | 1 to 3 h (70 min on a Windows laptop in FYP-I, which ran out of memory at full batch) | Break |
| J04 | B7 with the dense signal: 2024 sweep, then one 2025 run after pre-registration | Umar | `UM-E3` | No | Several hours | Week 1 to 2 |
| J05 | `hybrid_v2` ranking dumps for 2023, 2024 and 2025 correction pairs | Usman | `US-E3`, run under `UM-E4` | No | 1 to 3 h | Break |
| J06 | Integrity top-3 candidates and the location guard on masked 2024; then 2025 once | Shahmeer | `SH-E4` | Yes | One or more nights | Week 1 to 3 |
| J07 | Integrity re-triage on staging with the calibrated policy (staging operation, backup first) | Shahmeer | `SH-E3` | Yes | One night (12 h 50 min for the full corpus in FYP-I) | Week 2 |
| J08 | Grounding calibration runs after the human spot-check, if a model judge is used | Usman | `US-E2` | Yes | One night | Week 2 to 3 |
| J09 | Academy case bank: select eligible cases, freeze held-out set, precompute best-question paths | Usman | `US-E4` | No | 1 to 2 h | Week 2 |
| J10 | Intake extraction evaluation on 50 hand-labelled reports | Shahmeer | `SH-M3` | Yes | 1 to 2 h | Week 5 to 6 |
| J11 | Learning-from-reviews refit simulations | Shahmeer | `SH-M1` | No | Under 1 h | Week 6 |
| J12 | B7 error-analysis export (30 misses) and ablation table | Umar | `UM-M4` | No | 1 to 2 h | Week 6 |
| J13 | Nightly guest-workspace reset (scheduled task, not a batch job) | Umar | `UM-F3` | No | Minutes | Week 10 onwards |
| J14 | Nightly backups (graph export, `pg_dump`) (scheduled task; restore rehearsed in `UM-M2`) | Umar | `UM-E5` | No | Minutes | Week 1 onwards |
| J15 | Final reproducibility run: every committed results table from a clean checkout | Umar, for all | `UM-F1` | Partly | One or two nights | Weeks 10 to 11 |
| J16 | Temporal against pooled Suite B on 2023 to 2024 only (panel `FIN-003`) | Umar | `UM-E10` | No | A few hours | Weeks 1 to 4 |

Load tests (`UM-M1`) never run on the VM they measure. They run from Umar's HP laptop or a CI runner.
