# Suite B offline harness (2026-11-20)

## Purpose

First measurable retrieval baseline on citation-valid correction pairs (resolution prediction), comparing frozen **B0** vs production **B1** rankers.

## Run on staging VM (canonical)

Corpus lives at `/home/umar/halite/corpus_data/` (raw + `evaluation/correction_pairs.csv`).

```bash
docker run --rm --user 0:0 -e PYTHONUNBUFFERED=1 \
  -v /home/umar/halite/backend:/app \
  -v /home/umar/halite/corpus_data:/app/data \
  -w /app halite-api:latest \
  sh -c 'pip install -q -r requirements-eval.txt && python evaluation/run_suite_b.py \
    --raw-dir data/raw \
    --pairs data/processed/correction_pairs.csv \
    --splits data/evaluation/splits.json \
    --split test --ranker b3 \
    --out data/evaluation/suite_b_test_2025_b3.json'
```

Log (example): `/home/umar/halite/logs/suite_b_test_2025.log`

## First numbers (2025 hold-out, n=141)

Committed snapshots (VM 2026-11-20):

- [`logs/suite_b_test_2025.json`](logs/suite_b_test_2025.json) — B0 vs B1  
- [`logs/suite_b_test_2025_with_b2.json`](logs/suite_b_test_2025_with_b2.json) — B0, B1, B2  
- [`logs/suite_b_test_2025_b3.json`](logs/suite_b_test_2025_b3.json) — B3 (VM finished 2026-11-21; 288 MB embedding cache on VM)  
- [`logs/suite_b_test_2025_b5.json`](logs/suite_b_test_2025_b5.json) — B5 (B2+B3 RRF only; 2026-11-23)  
- [`logs/suite_b_test_2025_b4.json`](logs/suite_b_test_2025_b4.json) — B4 graph-only (2026-11-27 VM)  
- [`logs/suite_b_test_2025_b5_triple.json`](logs/suite_b_test_2025_b5_triple.json) — B5 (B2+B3+B4 RRF; 2026-11-27 VM)  
- [`logs/suite_b_test_2025_all_rankers.json`](logs/suite_b_test_2025_all_rankers.json) — one-shot B0–B5 (2026-11-26 VM)  
- [`logs/suite_b_tune_2024_b5.json`](logs/suite_b_tune_2024_b5.json) — B5 on **2024 tune** split (n=345; for threshold work, not 2025)  
- [`logs/suite_b_tune_2024_all.json`](logs/suite_b_tune_2024_all.json) — B0–B6 on **2024 tune** (2026-12-01 VM)  
- [`logs/rq3_test_2025.json`](logs/rq3_test_2025.json) / [`logs/rq3_tune_2024.json`](logs/rq3_tune_2024.json) — RQ3 awareness ablation  
- [`logs/latency_mid_heuristic.json`](logs/latency_mid_heuristic.json) — offline ranking latency

| Ranker | Top-1 | Top-3 | Top-5 | Top-1 95% CI |
| --- | ---: | ---: | ---: | --- |
| B0 (frozen mid) | 0.149 | 0.277 | 0.319 | 0.092 – 0.206 |
| B1 (heuristic fixes) | 0.199 | 0.284 | 0.319 | 0.135 – 0.262 |
| B2 (BM25) | 0.199 | **0.340** | **0.397** | 0.128 – 0.270 |
| B3 (bge-small) | 0.184 | 0.333 | 0.369 | 0.121 – 0.255 |
| B4 (graph only) | 0.057 | 0.106 | 0.135 | 0.021 – 0.099 |
| B5 (RRF B2+B3) | **0.206** | **0.362** | **0.404** | 0.142 – 0.277 |
| B5 (RRF B2+B3+B4) | 0.192 | 0.348 | 0.397 | 0.128 – 0.262 |
| B6 (fitted 2024) | 0.192 | 0.326 | 0.397 | 0.128 – 0.262 |

**B4** (`--ranker graph`): same-aircraft recency, then same make/model — no symptom text (RQ1 ablation).

**B5** (`--ranker b5` or `hybrid`): reciprocal rank fusion of B2+B3+B4 part lists (`evaluation/rrf.py`). Adding B4 did **not** improve 2025 top-1 vs B2+B3-only RRF (0.192 vs 0.206); graph signal is retained for ablation. Re-run on VM reuses `embeddings_fastembed_*.npy` (minutes, not hours).

**B6** (Should): `python evaluation/fit.py` on **2024 only** (n=345, mean MRR 0.341) chose **pure BM25** (`a_bm25=1`); one 2025 eval in [`logs/suite_b_test_2025_b6.json`](logs/suite_b_test_2025_b6.json) / [`logs/b6_weights_2024.json`](logs/b6_weights_2024.json). Does **not** beat B5 RRF (0.206). Negative/neutral result is reportable.

## CI

`backend/tests/test_suite_b_smoke.py` — toy corpus, no FAA download.

## Protocol

See `docs/plan/BENCHMARK_PROTOCOL.md` — **2025 is test-only**; do not tune on test labels.