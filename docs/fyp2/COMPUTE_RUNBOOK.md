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

Measured on **30 Dec 2026** (`UM-E1`, `J01-20261230-calibration`):

| Fact | Measured Value (30 Dec 2026) | Source command |
| --- | --- | --- |
| CPU | 4 vCPU, no GPU | `nproc` (`4`) |
| Memory | 7.6 GiB RAM (1.7 GiB used, 5.8 GiB available) + 4.0 GiB swap (1.6 GiB used, 2.4 GiB free) | `free -h` |
| Disk | `/dev/sda1`: 74 GB total, 41 GB used, 30 GB available (58%); Docker root `/var/lib/docker` | `df -h /` and `docker info` |
| Reserved by Halite staging | `halite-ollama` 4 GiB / 2 CPU (31–93 MiB idle), `halite-api` 512 MiB / 1 CPU (72–87 MiB used), `halite-postgres` 256 MiB / 0.5 CPU (12–15 MiB used) | `docker stats --no-stream` |
| Co-located non-Halite containers | `calibrated-live-control-plane` (~0.81–1.04 GiB), `directus-instance-directus-1` (~146–164 MiB), `directus-instance-clamav-1` (~8–22 MiB) | `docker stats --no-stream` |
| Graph | Neo4j Aura (cloud), `2,085` `ServiceRecord` nodes (`hybrid_v2`), not on the VM | `GET /health` |

**Batch budget while staging runs: 2.5 GiB (`2560m`) RAM and 1.5 CPU** (`scripts/vm/run_job.py`). `J01` peaked at
`1,129.4 MB` cgroup memory (`1,094.4 MB` in Task 4), well within the cap. Never stop staging containers to make room
unless the team agreed and no evaluation, rehearsal or teammate demo is scheduled within 24 hours.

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
3. Run it detached (`--detach` / `nohup` semantics so closing SSH never interrupts the run) for any job expected over ~30 minutes, logging to `/home/umar/halite-compute/logs/<job-id>.log` and recording container peak memory from `/sys/fs/cgroup/memory.peak`:
   ```bash
   python3 /home/umar/halite-compute/run_job.py --job-id <JOB_ID> --detach
   python3 /home/umar/halite-compute/run_job.py --job-id <JOB_ID> --status
   ```
   `.agents/hooks.json` enforces this automatically on `run_command` and reminds the agent to report the PKT checkback time and confirm the user can close the session.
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

Measured baseline rates from `J01-20261230-calibration` (`docs/compute/receipts/J01-20261230-calibration.summary.json`):
- **Raw 196,424-row corpus load:** `116.1–120.0 s` (`347 MB` RSS)
- **`bge-small-en-v1.5` embeddings (`fastembed`, 1,000 docs):** `63.68 s` (`15.7 docs/s`, `562.2 MB` RSS) → `~3.48 h` for `196,424` rows
- **Full-corpus `PrefixBM25` build (`196,424` rows, `174,221` vocab):** `14.00 s` (`908.7 MB` RSS)
- **`phi4-mini` cascade classification (`50` 2024 pairs, `136` votes, `0` parse failures):** `2,281.49 s` (`45.63 s/pair` mean, `77.72 s` p95) → `~12.68 h` per `1,000` pairs
- **`B7-lite` (`b7_lite_config_v1`, `50` queries):** `14.93 s` prep + `9.8 ms/query` mean (`18.92 ms` p95) → `~0.6 min` per `2,000` queries
- **`B7` with `Xenova/ms-marco-MiniLM-L-6-v2` reranker (`b7_config_v1`, `20` queries):** `1,235.0 ms/query` mean → `~41.4 min` per `2,000` queries (plus `~2 min` corpus load)

| ID | Job | Requester | Work package | Needs model | Calibrated estimate (from `J01`) | Stage |
| --- | --- | --- | --- | --- | --- | --- |
| J01 | Calibration night: time 1,000 embeddings, one BM25 build over the full corpus, 50 `phi4-mini` classifications, 50 B7 rankings | Umar | `UM-E1` | Yes | **Done** (`41m 57s` Tasks 1–3 + `2m 53s` Task 4; peak `1,129.4 MB`; receipt `J01-20261230-calibration`) | Break |
| J02 | Suite A at full size (2,000 queries, plus masked), all rankers, 2024; then 2025 once | Umar | `UM-E2` | No | `~3 min` (B0–B5 + B7-lite, per 2k split); `~45 min` with B7 cross-encoder reranker per 2k split (`~1.5 h` with masked) | Break, Week 1 |
| J03 | Dense `bge-small` cache over the 196k corpus, memory-mapped `.npy` | Umar | `UM-E3` | No | `~3.5 h` at `15.7 docs/s` | Break |
| J04 | B7 with the dense signal: 2024 sweep, then one 2025 run after pre-registration | Umar | `UM-E3` | No | `~5–10 min` per `B7-lite` sweep point on 396 pairs; `~45 min` for full `B7` with reranker | Week 1 to 2 |
| J05 | `hybrid_v2` ranking dumps for 2023, 2024 and 2025 correction pairs | Usman | `US-E3`, run under `UM-E4` | No | `~20 min` total (885 pairs across 3 years at `1.24 s/pair` with reranker, `< 3 min` for `B7-lite`) | Break |
| J06 | Integrity top-3 candidates and the location guard on masked 2024; then 2025 once | Shahmeer | `SH-E4` | Yes | `~5.0 h` for 396 pairs × 1 candidate (`~15 h` / 2 nights for 396 pairs × 3 candidates at `45.6 s/pair` cascade) | Week 1 to 3 |
| J07 | Integrity re-triage on staging with the calibrated policy (staging operation, backup first) | Shahmeer | `SH-E3` | Yes | `~12–13 h` for full staging corpus (`12 h 50 min` in FYP-I; consistent with `12.68 h / 1k` pairs) | Week 2 |
| J08 | Grounding calibration runs after the human spot-check, if a model judge is used | Usman | `US-E2` | Yes | `~2–6 h` (150–500 sentences at ~15–45 s each depending on single vs cascade) | Week 2 to 3 |
| J09 | Academy case bank: select eligible cases, freeze held-out set, precompute best-question paths | Usman | `US-E4` | No | `~5–15 min` (corpus load `2 min` + `B7` ranking on eligible 2023–2024 pairs) | Week 2 |
| J10 | Intake extraction evaluation on 50 hand-labelled reports | Shahmeer | `SH-M3` | Yes | `~20–40 min` (50 single-pass `phi4-mini` calls at ~17–45 s) | Week 5 to 6 |
| J11 | Learning-from-reviews refit simulations | Shahmeer | `SH-M1` | No | `< 5 min` (CPU logistic regression refit) | Week 6 |
| J12 | B7 error-analysis export (30 misses) and ablation table | Umar | `UM-M4` | No | `~15–45 min` (5–7 ablation configs over 396 2024 pairs) | Week 6 |
| J13 | Nightly guest-workspace reset (scheduled task, not a batch job) | Umar | `UM-F3` | No | `< 2 min` | Week 10 onwards |
| J14 | Nightly backups (graph export, `pg_dump`) (scheduled task; restore rehearsed in `UM-M2`) | Umar | `UM-E5` | No | `< 5 min` | Week 1 onwards |
| J15 | Final reproducibility run: every committed results table from a clean checkout | Umar, for all | `UM-F1` | Partly | `~4–6 h` non-LLM tables + `1–2` nights for `J06`/`J08` LLM tables | Weeks 10 to 11 |
| J16 | Temporal against pooled Suite B on 2023 to 2024 (and 2023–2025 diagnostic) (panel `FIN-003`) | Umar | `UM-E10` | No | `~25–60 min` (5 folds × ~170–200 pairs with `B7` reranker, `< 5 min` for `B7-lite`) | Weeks 1 to 4 |

Load tests (`UM-M1`) never run on the VM they measure. They run from Umar's HP laptop or a CI runner.
