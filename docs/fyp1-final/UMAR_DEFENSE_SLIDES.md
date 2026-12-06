# V1 Retrieval & Ranking — Defense Slide Outline and Demo Script

**Owner:** Muhammad Umar  
**Segment length:** ~15 minutes  
**Live screens:** `/app/evaluation`, `/app/search`, `/app/graph`

---

## Slide Structure

### Slide 1 — Problem and Research Questions

- **Problem:** Technicians write noisy FAA symptom text; the corpus has superseded wrong guesses and 196k+ records.
- **Goal:** Given aircraft tail + symptom, return strictly prior valid cases (`SubmissionDate < t_query`) and rank candidate parts **without calling an LLM during retrieval**.
- **RQs:** RQ1 Graph vs Lexical · RQ2 Hybrid RRF vs Dense · RQ3 Correction-aware demotion.

### Slide 2 — Fixing Mid-I Defects (B0 → B1)

- **D1:** Tail string vs Asset UUID mismatch double-counted own history.
- **D2:** History weighted by recency only, ignoring typed symptom.
- **D3:** Read mutable `status` instead of `SUPERSEDES` edges.
- **Proof (2025,** `n=141`**):** frozen B0 **14.9%** Top-1 → B1 **19.9%** Top-1 (`suite_b_test_2025_with_b2.json`).

### Slide 3 — Retrieval Pipeline and Graph Schema

- One code path: evaluation imports retrieval; `RETRIEVAL_MODE` serves the tested ranker.
- Signals: Okapi BM25 (B2) + ONNX `BAAI/bge-small-en-v1.5` 384-d (B3) + Part/System/AircraftModel graph on Aura (300 / 159 / 13).
- Fusion: Reciprocal Rank Fusion, `k=60` (B5) — no fitted weights to overfit on sparse pairs.

### Slide 4 — Quantitative Benchmark (show live on `/app/evaluation`)

**2025 held-out test (**`n=141`**, 95% bootstrap CIs):**

| Method | Top-1 | Top-5 |
| --- | ---: | ---: |
| B0 Frozen Mid | 14.9% | 31.9% |
| B2 BM25 | 19.9% | 39.7% |
| B3 Dense only | 18.4% | 36.9% |
| B4 Graph only | 5.7% | 13.5% |
| **B5 Hybrid RRF (B2+B3)** | **20.6% [14.2%, 27.7%]** | **40.4%** |
| B6 Fitted (2024 weights) | 19.1% | 39.7% |

- B4 is an honest negative: scope without text cannot name parts.
- B6 collapsed to pure BM25 on 2024 fit (`a_bm25=1.0`), trailing B5 on 2025.
- **Latency (NFR-02):** p50 = 182.68 ms, p95 = 276.17 ms (≤ 500 ms).

### Slide 5 — Live Demo Walk-Through (~2 minutes)

1. **Evaluation Lab (**`/app/evaluation`**):** 2025 chart with CIs → toggle 2024 tune (`n=345`) → point at B6 collapse note and NFR-02 p95.
2. **Case Replay:** open a `named_to_named` pair; show target-part rank shift, unaware (`λ=1.0`) vs aware (`λ=0.3`), and signal breakdown.
3. **Evidence Search (**`/app/search`**):** query `emergency ceiling light inoperative` under Keyword BM25 (B2), then Hybrid RRF (B5); show breakdown chips and any superseded badge.
4. **Knowledge Graph (**`/app/graph`**):** enable shared parts & systems; show `INVOLVES` → Part and `CONCERNS` → System.

### Slide 6 — Error Analysis and FYP-II Roadmap

- **Dominant failure (17/30 = 56.7% of inspected 2025 B2 misses):** symptom → root-cause lexical gap (`INDICATOR`→`COMPENSATOR`, `ENGINE STALL`→`BLEED VALVE`, `PUMP`→`INTERRUPTER`/`CONNECTOR`).
- **Also seen:** taxonomy synonymy (20%), blank multi-cause odors/vibration (10%), Top-5 near-misses (10%).
- **FYP-II:** full Suite A on 2023–2025, symptom→resolution graph edges, abbreviation ablation on 2024, light rerank for near-misses.

---

## Likely Panel Questions

**Q: Why didn’t fitted B6 beat unweighted B5?**  
Coordinate ascent on 2024 mean MRR (`n=345`) put 100% weight on BM25. Dense/scope features added variance after min-max scaling. Unweighted RRF (`k=60`) needs no fit hyperparameters and generalized better on 2025 (20.6% vs 19.1%).

**Q: How do you prevent future leakage?**  
Splits use `SubmissionDate` (not duplicated `DifficultyDate`). Visible history is `submitted_ts < query_ts` via `searchsorted(..., side="left")`. Correcting reports are excluded. `assert_no_leak` runs in unit tests and evaluation.

**Q: Why is graph-only B4 only 5.7% Top-1?**  
B4 looks only at which tail/model reported recently and ignores the typed symptom. That answers RQ1: graph scope complements text; it does not replace it.

**Q: What is the main remaining error?**  
Technicians write the symptom; shops fix a different root part. About 57% of the 30 inspected misses are that gap. FYP-II should mine correction pairs into explicit symptom→part links.

---
