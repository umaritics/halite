# UM-E1 Design Note: Compute Steward and VM Baseline

| Version | Date | Author | Status |
| --- | --- | --- | --- |
| 1.0 | 30 Dec 2026 | Muhammad Umar | Active |

## Problem

In FYP-I, long benchmark and embedding jobs ran ad-hoc on laptops or via one-off shell scripts on the staging VM without memory/CPU caps, uniform receipts, or protection against starving live staging services (`halite-api`, `halite-postgres`, `halite-ollama`).

## Method

- **Card-driven queue (`docs/compute/QUEUE.md`):** Requesters submit a structured Markdown card per job specifying exact 40-char commit SHA, command, inputs, split touched, Ollama usage, checkpointing, and abort criteria.
- **Isolated capped runner (`scripts/vm/run_job.py`):** Clones/detaches the pinned commit under `/home/umar/halite-compute/src` (separate from `/home/umar/halite`), mounts source and corpus read-only, runs inside a throw-away container capped at `--cpus 1.5 --memory 2560m`, attaches `--network halite_halite_app` only when `Needs Ollama: yes`, records peak container memory from Linux cgroup v2 (`memory.peak`), and writes a SHA-256 + timezone-aware receipt JSON to `docs/compute/receipts/<job_id>.json`.
- **Safety checks:** Enforces 40-char commit pin, refuses `Writes to staging: yes`, blocks `2025` / `test` split jobs unless `Pre-registration` or `Test unlock reason` is present, and verifies >= 15 GB free disk.
- **Calibration (`J01`):** Measures actual VM throughput for 1,000 `bge-small-en-v1.5` embeddings, full-corpus `PrefixBM25` build, 50 `phi4-mini` cascade classifications, and 50 `B7` rankings on 2024 data to replace first estimates in `COMPUTE_RUNBOOK.md`.

## Metric & Acceptance

- Runner dry-run mode prints exact container command and receipt preview without side effects.
- Unit tests cover queue parsing, 2025 split lock, container caps/network isolation, SHA-256 checksums, and timezone-aware timestamps.
- Staging `/api/health` remains `ok` before and after `J01`, and `J01` receipt + measured VM hardware facts are committed.

## Risks & Rejected Alternatives

- **Rejected:** Running jobs directly inside `/home/umar/halite` or on bare host Python (risks dirtying staging deploy tree and leaking host RAM).
- **Risk:** Co-located non-Halite containers (`calibrated-live-control-plane`, `directus-instance`) share the 7.6 GiB host alongside staging; enforcing the 2.5 GiB batch cap and night window avoids OOM/swap thrashing.
