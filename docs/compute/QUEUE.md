# Halite Compute Queue

| Version | Date | Author | Status |
| --- | --- | --- | --- |
| 1.0 | 30 Dec 2026 | Muhammad Umar | Active (`UM-E1`) |

How to submit a job:

1. Read [`docs/fyp2/COMPUTE_RUNBOOK.md`](../fyp2/COMPUTE_RUNBOOK.md).
2. Add a job card below via pull request, filling in every required field (`Requester`, `Work package`, `Purpose`,
   `Commit to run` full 40-char SHA, `Command`, `Inputs`, `Split touched`, `Writes to staging`, `Needs Ollama`,
   `Expected peak RAM outside Ollama`, `Expected runtime`, `Checkpointing`, `Success check`, `Abort if`, `Outputs`).
3. Umar runs the card in one command from the VM (use `--detach` for any job expected over ~30 minutes, which runs detached with `nohup` semantics and prints the PKT checkback time):
   ```bash
   python3 scripts/vm/run_job.py --job-id <JOB_ID> --detach
   python3 scripts/vm/run_job.py --job-id <JOB_ID> --status
   ```
   Use `--dry-run` first to verify the container command, resource caps (`--cpus 1.5 --memory 2560m`), and receipt preview.

Container paths inside the throw-away container:
- `/src` (read-only): clean detached checkout of the pinned commit (`PYTHONPATH=/src/backend`, `cwd=/src/backend`)
- `/data` (read-only): VM corpus directory (`/home/umar/halite/corpus_data`)
- `/outputs` (read-write): job-specific output directory (`/home/umar/halite-compute/outputs/<JOB_ID>`)
- `/cache` (read-write): shared pip/fastembed/HF cache

---

## Queued / Executed Job Cards

### J01-20261230-calibration
- Requester: Umar           Work package: UM-E1
- Purpose: calibration night measuring 1,000 embeddings, 1 full-corpus PrefixBM25 build, 50 phi4-mini classifications, and 50 B7 rankings on 2024
- Commit to run: 954081cba24bc3b4e03158be80197a61b85d6bfb
- Command: python /src/scripts/vm/j01_calibration.py --raw-dir /data/raw --pairs /data/processed/correction_pairs.csv --out /outputs/j01_summary.json --resume
- Inputs: SDR-2023.csv, SDR-2024.csv, SDR-2025.csv, correction_pairs.csv
- Split touched: 2024 only for pairs/queries (2025 locked)        Writes to staging: no
- Needs Ollama: yes            Expected peak RAM outside Ollama: 1400 MB      Expected runtime: 15 to 45 min
- Checkpointing: writes j01_summary.json after each of the four calibration tasks
- Success check: j01_summary.json contains timings and rates for all four tasks with 0 crashes
- Abort if: free disk below 15 GB or container OOM/failure
- Outputs: j01_summary.json

### J02-20270102-suite-a-2024
- Requester: Umar           Work package: UM-E2
- Purpose: Suite A (2,000 queries + masked variant) on 2024 tune split across B0-B7 and graph-scoped B2
- Commit to run: 984dda76bcbf13f07d3947c82a3e9d83280940c2
- Command: pip install -q -r /src/backend/requirements-eval.txt && python -m evaluation.suite_a --raw-dir /data/raw --splits /data/evaluation/splits.json --split tune --ranker all --sample-size 2000 --seed 42 --embedding-backend fastembed --embedding-cache-dir /data/evaluation --rerank-backend fastembed --rerank-cache-dir /cache/b7_cache --bootstrap-samples 1000 --resume --out /outputs/suite_a_tune_2024.json --out-masked /outputs/suite_a_masked_tune_2024.json
- Inputs: SDR-2023.csv, SDR-2024.csv, SDR-2025.csv, splits.json, embeddings_fastembed_BAAI_bge-small-en-v1.5.npy
- Split touched: 2024 only (2025 locked)        Writes to staging: no
- Needs Ollama: no             Expected peak RAM outside Ollama: 1400 MB      Expected runtime: 240 min
- Checkpointing: writes suite_a_tune_2024.json and suite_a_masked_tune_2024.json after each ranker; --resume skips completed rankers
- Success check: both JSON files exist with 10 rankers each and 2,000 queries_evaluated per ranker
- Abort if: free disk below 15 GB or container OOM/failure
- Outputs: suite_a_tune_2024.json, suite_a_masked_tune_2024.json
