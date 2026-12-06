# Retrieval v2 (`hybrid_v2` / `B7`) — Symptom-to-Part Upgrade Results

**Branch:** `feat/retrieval-v2-symptom-part`  
**Decision Record:** [DEC-20261207-retrieval-v2-symptom-part](../../../knowledge/decisions/DEC-20261207-retrieval-v2-symptom-part.md)  
**Pre-Test Frozen Commit:** `d9a07ebbb03237d14b5ea2b8472a8258e5d8223a`  
**Protocol:** Fit 2023 -> Greedy Sweep 2024 (`n=345`) -> Freeze Configs -> Held-Out 2025 Once (`n=141`, zero post-test edits)

---

## 1. Suite B Benchmark Comparison (2024 Tune & Held-Out 2025 Test)

| Split (`n`) | Method | Exact Top-1 | Exact Top-3 | Exact Top-5 | Exact Top-1 95% CI | Canon Top-1 | Canon Top-3 | Canon Top-5 | Canon Top-1 95% CI | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2024 Tune (`345`) | `B2` (BM25) | 26.38% | 38.84% | 45.51% | [22.03%, 31.30%] | — | — | — | — | Committed baseline & exact local repro (`repro_b2_tune_2024.json`) |
| 2024 Tune (`345`) | `B5` (Hybrid RRF) | 26.96% | 40.58% | 46.96% | [22.32%, 31.88%] | — | — | — | — | Committed baseline (`suite_b_tune_2024_all.json`) |
| 2024 Tune (`345`) | **`B7-lite`** | **35.07%** | **46.67%** | **52.46%** | [30.43%, 40.29%] | 35.07% | 46.67% | 52.46% | [30.43%, 40.29%] | `expand=True`, `fleet_cap=None`, `top_records=40` |
| 2024 Tune (`345`) | **`B7` (full)** | **36.23%** | **47.25%** | **54.20%** | [31.30%, 41.45%] | 36.23% | 47.25% | 54.20% | [31.30%, 41.45%] | Adds `ms-marco-MiniLM-L-6-v2` reranker (`w=0.5`, `dense_used=false`) |
| 2025 Test (`141`) | `B2` (BM25) | 19.86% | 34.04% | 39.72% | [12.77%, 26.95%] | 20.57% | 35.46% | 41.13% | [13.48%, 27.66%] | Held-out 2025 harness run |
| 2025 Test (`141`) | `B5` (Hybrid RRF) | 20.57% | 36.17% | 40.43% | [14.18%, 27.66%] | — | — | — | — | Committed baseline (`suite_b_test_2025_all_rankers.json`) |
| 2025 Test (`141`) | **`B7-lite`** | **31.91%** | **41.84%** | **49.65%** | [24.82%, 39.72%] | **32.62%** | **43.26%** | **51.77%** | [25.53%, 41.13%] | **+11.34 pp Top-1 / +9.22 pp Top-5** vs `B5` |
| 2025 Test (`141`) | **`B7` (full)** | **33.33%** | **42.55%** | **51.77%** | [26.24%, 41.84%] | **34.04%** | **43.97%** | **53.19%** | [26.24%, 42.55%] | **+12.76 pp Top-1 / +11.34 pp Top-5** vs `B5` |

### Key Ablation Observations (2024 Tune)
- **Biggest bottleneck removed:** Dropping `fleet_cap=2500` in favor of the full visible prefix (`PrefixBM25`, `fleet_cap=None`) + abbreviation expansion jumped exact accuracy from `26.38% / 45.51%` (`B2`) to `35.07% / 52.46%`.
- **Cross-encoder reranker:** Reranking top-50 candidate records with `Xenova/ms-marco-MiniLM-L-6-v2` added another `+1.16 pp` Top-1 / `+1.74 pp` Top-5 on 2024 tune and held on 2025 (`+1.42 pp` Top-1 / `+2.12 pp` Top-5 over `B7-lite`).
- **Why `canon=False` and `use_assoc=False` stayed off at 196k scale:** Pre-registered greedy 2024 selection kept both off because (a) with `fleet_cap=None` across `~196k` records BM25 already had high recall so naive Bayes `assoc` (`top1=22.9%` alone) pulled generic structural parts slightly above exact root causes at `w_assoc=0.5`, and (b) canonicalization showed up on canonical metrics (`+1.42 pp` on 2025 Top-5) without beating exact Top-1 on 2024. Both remain cleanly configurable via `b7_lite_config_v1.json`.

---

## 2. Serving Artifact (`backend/retrieval/resources/assoc_v1.json.gz`)

- **Fit years:** `2023, 2024, 2025` (`n_docs=170,946`, `n_parts=864`, `vocab_size=31,622`, `for_evaluation=false`)
- **Disk footprint:** `0.702 MB` (budget `<= 8.0 MB`)
- **Memory on load:** `13.098 MB` `tracemalloc` current / `31.035 MB` peak / `17.941 MB` RSS delta (budget `<= 60.0 MB`)

---

## 3. Live Graph 40-Query Smoke Test (`mid_heuristic` vs `hybrid_v2`)

Evaluated via `python -m scripts.live_smoke_v2` over a `2,085`-record 2025 POC `MemoryGraphStore` (offline `data/raw` hidden so live graph path executed) on `40` random non-POC 2025 complaints (`seed=42`, source receipt: [`live_smoke.json`](live_smoke.json)):

| Live Mode | Empty Hypotheses Rate ("I don't know") | Mean Hypotheses | p50 Latency | p95 Latency |
| --- | --- | --- | --- | --- |
| `mid_heuristic` (previous staging default) | **67.5% (`27 / 40`)** | 0.80 | 113.63 ms | 155.80 ms |
| **`hybrid_v2`** (Retrieval v2 live mode) | **0.0% (`0 / 40`)** | **10.00** | **133.46 ms** | **194.51 ms** (`<= 500 ms` SLA) |
