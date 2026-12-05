# V1 Retrieval & Ranking — 15-Minute Defense Slide Outline & Demo Script

**Owner:** Muhammad Umar  
**Linked Screens (`/app/*`):** [Evaluation Lab](/app/evaluation), [Evidence Search](/app/search), [Knowledge Graph](/app/graph)

---

## Slide Structure (Vertical V1 Segment)

### Slide 1 — Problem & Research Questions
- **Problem:** Technicians write symptoms in noisy FAA jargon; historical service logs contain superseded wrong guesses and 196k+ records.
- **V1 Goal:** Given aircraft tail + symptom, return strictly prior valid cases (`SubmissionDate < t_query`) and rank candidate parts **without calling an LLM**.
- **RQs:** RQ1 (Graph vs Lexical) · RQ2 (Hybrid RRF vs Dense) · RQ3 (Correction-Aware Demotion).

### Slide 2 — Fixing Mid-I Defects (B0 -> B1)
- **What broke in Mid-I (`service/diagnostic_retrieval.py`):**
  1. `D1`: Tail number vs Asset UUID mismatch double-counted own aircraft history.
  2. `D2`: History weighted solely by recency regardless of typed symptom.
  3. `D3`: Read overwritable `status` string instead of `SUPERSEDES` edges.
- **Proof:** Frozen **B0** (`14.9%` Top-1) vs **B1** (`19.9%` Top-1 on 2025 `n=141`, `suite_b_test_2025_with_b2.json`).

### Slide 3 — Retrieval Pipeline & Graph Schema
- **One Code Path:** `evaluation` imports `retrieval`; `RETRIEVAL_MODE` serves the exact ranker tested.
- **Signals:** `BM25Index` (Okapi BM25) + ONNX `BAAI/bge-small-en-v1.5` (384-d, zero PyTorch) + Graph Layer (`Part`, `System`, `AircraftModel` on Neo4j Aura: `300` Parts, `159` Systems, `13` Models).
- **Fusion:** Parameter-free Reciprocal Rank Fusion (`k = 60`), zero risk of overfitting on sparse pairs.

### Slide 4 — Quantitative Benchmark (Show Live on `/app/evaluation`)
- **2025 Held-Out Test (`n = 141`, 95% bootstrap CIs):**
  - `B0` Frozen Mid: `14.9%` Top-1 · `31.9%` Top-5
  - `B2` BM25 Lexical: `19.9%` Top-1 · `39.7%` Top-5
  - `B3` Dense Only: `18.4%` Top-1 · `36.9%` Top-5
  - `B4` Graph Only: `5.7%` Top-1 · `13.5%` Top-5 *(honest negative: scope without text cannot name parts)*
  - **`B5` Hybrid RRF (`B2+B3`): `20.6%` [14.2%, 27.7%] Top-1 · `36.2%` Top-3 · `40.4%` Top-5 (Best)**
  - `B6` Fitted Weights (`2024` fit): collapsed to `[a_bm25=1.0, rest=0.0]` (`19.1%` Top-1 on 2025), justifying parameter-free `B5` RRF.
- **Latency (NFR-02):** `p50 = 182.7 ms`, `p95 = 276.2 ms` (`≤ 500 ms` threshold passed).

### Slide 5 — Live Demo Walk-Through (2 Minutes)
1. **Evaluation Lab (`/app/evaluation`):** Show the 2025 chart with 95% CIs, toggle to `2024 Selection (Tune)` (`n=345`), point out `B6` collapse note and NFR-02 `276.17 ms p95`.
2. **Case Replay (bottom of `/app/evaluation`):** Pick a `named_to_named` pair, point out the Target Part rank movement badge and `Unaware (λ=1.0)` vs `Aware (λ=0.3)` shift + `breakdown`.
3. **Evidence Search (`/app/search`):** Run `"emergency ceiling light inoperative"` under `Keyword · BM25 (B2)`, then toggle to `Hybrid · RRF (B5)` and highlight per-hypothesis `BM25 / Dense / Graph / Validity` breakdown bars + superseded badge link.
4. **Knowledge Graph (`/app/graph`):** Toggle `Show shared parts & systems` to show live `INVOLVES` -> `Part` and `CONCERNS` -> `System` edges on Aura.

### Slide 6 — Error Analysis & FYP-II Roadmap
- **Top Failure Mode (50% of 30 read 2025 failures):** Symptom-to-root-cause lexical gap (`INDICATOR -> COMPENSATOR`, `ENGINE STALL -> BLEED VALVE`, `WARNING -> INTERRUPTER`).
- **Next in FYP-II:** Full 3-year Suite A run (`Recall@10`, `nDCG@10`), symptom-to-resolution graph links, and domain abbreviation expansion validated on 2024.

---

## Likely Panel Questions & Crisp Answers

- **Q: Why didn't your fitted hybrid B6 beat unweighted RRF B5?**
  *Answer:* Coordinate ascent maximizing mean MRR on 2024 (`n=345`) pushed 100% weight onto `a_bm25=1.0` because min-max scaled dense/scope features added variance on exact-term matches. Unweighted RRF (`k=60`) combines rank order without fitting hyperparameters, generalizing better on 2025 (`20.6%` vs `19.1%`).
- **Q: How did you guarantee no future data leaked into retrieval scores?**
  *Answer:* Both benchmarks split strictly by `SubmissionDate` (not `DifficultyDate`, which duplicates across corrections), slice sorted arrays via `searchsorted(..., side="left")` (`submitted_ts < query_ts`), exclude the citation chain, and enforce `assert_no_leak` in unit tests and evaluation runs.
- **Q: Why is B4 graph-only accuracy only 5.7%?**
  *Answer:* `B4` inspects only which tail and aircraft make/model reported recently, completely ignoring what fault the technician typed. That proves RQ1's boundary: graph scope complements textual matching rather than replacing it.
