# Retrieval and Ranking — FYP-I Final Report Chapter Draft

**Author for submission:** Muhammad Umar  
**Vertical:** V1 — Retrieval and Ranking (`backend/retrieval/`, `backend/evaluation/`, `frontend/src/features/{retrieval,evaluation,graph}/`)  
**Status:** AI-assisted engineering draft for Muhammad Umar's review, personal error-label verification, and rewrite before final report submission. Every quantitative figure in Sections 4–5 is taken verbatim from committed benchmark artifacts under `docs/mid1/logs/`; Section 6 summarizes the 30-case error analysis and 100-narrative abbreviation audit exported under `docs/work/umar/`.

---

## 1. Mission, Contribution, and Research Questions

Given a target aircraft tail and a free-text fault symptom from a technician, Halite's V1 Retrieval and Ranking vertical retrieves relevant historical FAA Service Difficulty Reports (SDRs) strictly available prior to query knowledge time, respects report validity (`SUPERSEDES` links), and ranks candidate parts cleanly without calling a language model during retrieval.

This vertical addresses three explicit research questions:
- **RQ1 (Graph vs Lexical Scope):** Does graph-constrained retrieval (same aircraft + same make/model) find relevant historical cases better than keyword retrieval?
- **RQ2 (Hybrid Graph + Semantic Fusion):** Does hybrid lexical and semantic retrieval rank corrective fault evidence better than semantic retrieval alone?
- **RQ3 (Correction-Aware Demotion):** Does demoting records superseded by `SUPERSEDES` links reduce misleading historical recommendations when part classifications change across corrections?

V1 produces supporting evidence rankings and normalized part hypotheses; rankings are decision aids (not calibrated failure probabilities) and do not certify airworthiness.

---

## 2. Mid-I Baseline Audit (D1–D4) and Freezing B0 -> B1

Code audit of the Mid-I retrieval pipeline (`backend/services/diagnostic_retrieval.py`) identified four concrete defects:

1. **D1 — Broken Own-Aircraft Exclusion in Fleet Scan:** `similar_symptom_records` compared each fleet record's `asset_key` (tail number, e.g., `N813SK`) directly against `exclude_asset_id` (the internal Asset UUID), so the selected aircraft's own records were never excluded and were double-counted in both own history and fleet matches.
2. **D2 — Symptom-Blind History Weighting:** `rank_diagnostic_checks` scored own-aircraft history purely by recency (`0.4 * 1/(i+1)`), ranking the most recently touched part high regardless of the technician's typed symptom.
3. **D3 — Overwritable Validity State:** Superseded status was read only from the mutable string property `status == "superseded"` and an unpopulated `superseding_record` field rather than `SUPERSEDES` graph relationships (`integrity.validity.superseded_by`).
4. **D4 — Unbounded Per-Request Full Scans:** Every diagnose and multi-turn Copilot call re-fetched up to 2,500 full ServiceRecord payloads in Python twice per turn without index caching.

The Mid-I behavior was frozen verbatim in `backend/evaluation/baseline_b0.py` and `rank_b0.py` (**B0**), while **B1 (`mid_fixed` / updated `diagnostic_retrieval.py`)** resolved UUID-to-tail exclusion, multiplied history weights by symptom Jaccard overlap (threshold ≥ 0.05), and read `corrected_by` / `SUPERSEDES` validity links.

---

## 3. Retrieval System Architecture

1. **Pure-Python Text Normalization (`backend/common/faa_text.py`):** Extracts supplemental citations (`CITATION_RE`), splits original symptom narratives from post-hoc correction findings (`split_symptom_and_finding`), strips boilerplate markers (`AIRCRAFT WAS GROUNDED:`, `(OPEN)`, `(CLOSED)`), and preserves ATA manual references (`33-51-00` + `ATA33`).
2. **Lexical, Dense, and Graph Retrievers (`backend/evaluation/` & `backend/retrieval/`):**
   - **B2 (`BM25Index`):** Zero-external-dependency Okapi BM25 scorer over cleaned part + narrative tokens, verified analytically on a 5-document toy corpus.
   - **B3 (`EmbeddingBackend`):** CPU-friendly 384-dimensional ONNX dense retrieval using FastEmbed (`BAAI/bge-small-en-v1.5`) with memory-mapped vector caching (no PyTorch dependency in runtime images).
   - **B4 (`rank_parts_graph`):** Pure graph-scope retrieval prioritising same-tail history (`0.4 * 1/(i+1)`) and same `make|model` fleet aircraft (`0.6 * 1/(i+1)`), backed in Neo4j Aura by idempotent migration `001_retrieval_part_system_model.py` (creating `300` `Part` nodes, `159` `System` nodes, `13` `AircraftModel` hubs, `2,054` `INVOLVES` edges, `2,079` `CONCERNS` edges, and `118` `OF_MODEL` edges on staging).
   - **B5 (`reciprocal_rank_fusion`, `k=60`):** Parameter-free rank fusion over candidate rankings (primarily `B2 + B3`, plus a tested triple-channel `B2 + B3 + B4` ablation).
   - **B6 (`rank_parts_fitted`):** Supervised coordinate-ascent linear combination over normalized `[bm25, dense, scope, recency]` fitted strictly on the **2024 tune split**.
3. **Production Serving & UI (`backend/retrieval/service.py`, `/app/search`, `/app/evaluation`, `/app/graph`):**
   - `RETRIEVAL_MODE` selects the default ranker while preserving `mid_heuristic` parity for investigation session callers (`ranker_port.py`).
   - Supports offline SDR CSV + FastEmbed vectors when mounted and falls back natively to live-graph BM25, Graph-scope, and Hybrid RRF when offline raw CSVs are absent; any embedder unavailability downgrades cleanly to `bm25` and surfaces status in `/api/health`.
   - `EvidenceSearchPage` (`/app/search`) exposes live keyword (`B2`), semantic (`B3`), heuristic (`B1`), and hybrid (`B5`) comparison, scope filters, superseded badges linking to correcting records, and per-hypothesis `breakdown` signal chips.
   - `EvaluationLabPage` (`/app/evaluation`) renders committed benchmarks from JSON/DB (`EvaluationRun`) with 95% bootstrap whiskers, ablation tables, RQ3 tables, NFR-02 latency readouts, and multi-method Case Replay.

---

## 4. Benchmark Protocol and Leakage Discipline

Per `docs/plan/BENCHMARK_PROTOCOL.md`, temporal integrity is enforced strictly across three non-overlapping annual splits built from FAA SDR data (`correction_pairs.csv`, `splits.json`):
- **Fit year (`2023`)** and **Selection/Tune year (`2024`, `n=345` evaluated, `7` skipped)** are used for parameter choices and ablation checks.
- **Held-out Test year (`2025`, `n=141` evaluated pairs, `0` skipped)** is untouched by weight/threshold fitting.
- **Knowledge Time Rule:** Every query evaluates at its original report `SubmissionDate` (not `DifficultyDate`, which is identical on FAA corrections), exposing only reports strictly earlier (`submitted_ts < query_submitted_ts`) and excluding the correcting report (`assert_no_leak` in `evaluation/protocol.py`).
- **Suites:** **Suite B** measures Top-1, Top-3, and Top-5 resolution part accuracy on citation-valid correction pairs with 1,000-resample 95% bootstrap confidence intervals; **Suite A** (`evaluation/suite_a.py`) evaluates ATA-stratified system identification using Recall@10, MRR, and nDCG@10.

---

## 5. Experimental Results (File-Backed from `docs/mid1/logs/`)

### 5.1 Suite B — 2024 Selection (Tune) Split (`n = 345`, `7` skipped)

Source: `docs/mid1/logs/suite_b_tune_2024_all.json`

| Method | Top-1 | 95% Bootstrap CI | Top-3 | Top-5 |
| --- | ---: | --- | ---: | ---: |
| **B0** Mid heuristic (frozen) | 20.0% | [15.9%, 24.6%] | 30.1% | 32.5% |
| **B1** Mid fixed (D1–D3) | 21.2% | [16.8%, 25.5%] | 31.0% | 32.5% |
| **B2** BM25 lexical | 26.4% | [22.0%, 31.3%] | 38.8% | 45.5% |
| **B3** Dense (`bge-small-en-v1.5`) | 26.1% | [22.0%, 31.0%] | 40.6% | 46.1% |
| **B4** Graph scope only | 6.4% | [4.1%, 9.0%] | 15.1% | 17.4% |
| **B5** Hybrid RRF (`B2+B3`) | **27.0%** | [22.3%, 31.9%] | **40.6%** | **47.0%** |
| **B6** Fitted hybrid (2024 fit) | 24.4% | [20.0%, 29.0%] | 39.1% | 47.5% |

*(Note: isolated `suite_b_tune_2024_b5.json` recorded `B5` at 27.5% Top-1 / 41.5% Top-3 / 47.8% Top-5 on `n=345`.)*

### 5.2 Suite B — 2025 Held-Out Test Split (`n = 141`, `0` skipped)

Sources: `suite_b_test_2025_with_b2.json` (`B0`/`B1`/`B2`), `suite_b_test_2025_all_rankers.json` (`B0`–`B5`), `suite_b_test_2025_b4.json`, `suite_b_test_2025_b5_triple.json`, `suite_b_test_2025_b6.json`.

| Method | Top-1 | 95% Bootstrap CI | Top-3 | Top-5 | Artifact source |
| --- | ---: | --- | ---: | ---: | --- |
| **B0** Mid heuristic (frozen) | 14.9% | [9.2%, 20.6%] | 27.7% | 31.9% | `suite_b_test_2025_all_rankers.json` |
| **B1** Mid fixed (D1–D3) | 19.9% | [13.5%, 26.2%] | 28.4% | 31.9% | `suite_b_test_2025_with_b2.json` *(note: `all_rankers` snapshot matched `14.9%`)* |
| **B2** BM25 lexical | 19.9% | [12.8%, 27.0%] | 34.0% | 39.7% | `suite_b_test_2025_all_rankers.json` |
| **B3** Dense (`bge-small-en-v1.5`) | 18.4% | [12.1%, 25.5%] | 33.3% | 36.9% | `suite_b_test_2025_all_rankers.json` |
| **B4** Graph scope only | 5.7% | [2.1%, 9.9%] | 10.6% | 13.5% | `suite_b_test_2025_b4.json` |
| **B5** Hybrid RRF (`B2+B3`) | **20.6%** | **[14.2%, 27.7%]** | **36.2%** | **40.4%** | `suite_b_test_2025_all_rankers.json` |
| **B5** Hybrid RRF (`B2+B3+B4`) | 19.1% | [12.8%, 26.2%] | 34.8% | 39.7% | `suite_b_test_2025_b5_triple.json` |
| **B6** Fitted hybrid (2024 weights) | 19.1% | [12.8%, 26.2%] | 32.6% | 39.7% | `suite_b_test_2025_b6.json` |

### 5.3 Honest Negatives & Ablation Analysis

- **RQ1 (Graph-only `B4` loses to text):** Graph traversal without symptom text (`B4`: `5.7%` Top-1, `13.5%` Top-5) confirms that tail + aircraft-model recency alone cannot distinguish specific component faults. Adding unweighted `B4` into triple RRF (`B5 B2+B3+B4`: `19.1%`) slightly dilutes `B2+B3` (`20.6%`) because equal RRF voting gives non-textual graph priors too much weight.
- **RQ2 (Hybrid `B5 B2+B3` leads across splits):** Combining lexical BM25 (`B2`) and dense embeddings (`B3`) via parameter-free RRF improves every metric on 2025 over dense retrieval alone (`18.4% -> 20.6%` Top-1, `36.9% -> 40.4%` Top-5), while overlapping bootstrap intervals due to `n=141` size keep claims appropriately conservative.
- **B6 Weight Collapse (`b6_weights_2024.json`):** Coordinate ascent maximising mean MRR on 2024 (`n=345`, `mean_mrr = 0.341209`) collapsed onto pure BM25 (`a_bm25 = 1.0`, `b_dense = 0.0`, `c_scope = 0.0`, `e_recency = 0.0`). On 2025 this trailed unweighted RRF `B5` (`19.1%` vs `20.6%`), confirming why `B5` RRF (zero tuned weights to overfit) is preferred (`DEC-20261201-b6-fit-collapses-to-bm25.md`).

### 5.4 RQ3 — Correction Awareness & NFR-02 Latency

- **RQ3 (`rq3_tune_2024.json` `n=160` & `rq3_test_2025.json` `n=82`, `named_to_named` pairs, `λ = 0.3`):**
  - On 2024 tune (`n=160`), enabling `λ = 0.3` nudged "correcting part `Y` ranked above superseded `X`" from `87.5%` to `88.1%` (both `28.8%` Top-1).
  - On 2025 held-out (`n=82`), aggregate Top-1 (`11.0%`, 95% CI `[4.9%, 17.1%]`) and `Y` above `X` (`90.2%`) tied between unaware and aware settings under pure recency scoring (`DEC`-verified), while Case Replay in Evaluation Lab demonstrates local promotion on individual symptom-bearing pairs where the superseded report would otherwise dominate.
- **Serving Latency (`latency_mid_heuristic.json`, `n=141`):** `p50 = 182.68 ms`, `p95 = 276.17 ms`, `mean = 191.95 ms` — comfortably within the **NFR-02 ≤ 500 ms p95** requirement (`DEC-20261201-retrieval-latency-mid-heuristic.md`).

---

## 6. Qualitative Error Analysis & Narrative Abbreviation Audit (Draft)

Inspected 30 exported 2025 failure cases (`docs/work/umar/error_analysis_2025_b2_sheet.csv` & `error_analysis_2025_b2_classified_draft.md`):
- **50.0% (`15/30`) Symptom-to-Root-Cause Shift:** Narratives describe cockpit indications or downstream symptoms (`INDICATOR`, `WARNING MESSAGE`, `PUMP`, `ENGINE`), while repairs replace root-cause electrical or fluid parts (`COMPENSATOR`, `TRANSMITTER`, `INTERRUPTER`, `CONNECTOR`, `WIRE`, `BLEED VALVE`, `EXTINGUISHER`).
- **20.0% (`6/30`) Part-Name Granularity / Synonymy:** Lexical variants (`SIGN` vs `LIGHT`, `BUTTON` vs `FLASHLIGHT ASSY`, `HEATSHRINK TUBING` vs `TUBE`, `DOOR` vs `THRESHOLD`).
- **13.3% (`4/30`) Blank Original Part + Multi-Cause Symptoms:** Missing initial `PartName` with cross-system complaints such as cabin odors (`TRANSFER TUBE`, `APU`, `A/C PACK`).
- **10.0% (`3/30`) Near-Miss Aggregation Ties:** Target part ranked #2–#3 (`OVEN` #2, `APU` #3, `RIB` #3) behind high-document-count parts.
- **6.7% (`2/30`) Early-Year Sparse History:** January 2–3, 2025 queries under single-year local evaluation slices.

100 real 2025 narratives were also sampled (`docs/work/umar/narrative_sample_100.csv` & `narrative_abbreviations_draft.md`), cataloging observed FAA manuals (`AMM`, `SRM`, `FIM`, `WDM`, `CMM`), actions (`IAW`, `C/W`, `R&R`, `OPS`, `INOP`), and component tokens (`XMTR`, `EPSU`, `CIDS`, `PTU`, `FSEU`) for controlled 2024 validation.

---

## 7. FYP-II Evaluation & Extension Plan

1. **Multi-Year Suite A Benchmark Execution on Staging VM:** Execute `evaluation.suite_a` (`A` and `A-masked`, `2,000` ATA-stratified 2025 queries) over the complete 2023–2025 corpus cached on the VM and commit results to Evaluation Lab.
2. **Causal Symptom -> Part Graph Edges:** Address the 50% `symptom_root_cause_shift` error mode by adding mined `(SymptomPattern)-[:RESOLVED_BY]->(Part)` relationships from confirmed `SUPERSEDES` correction pairs (`named_to_named`), evaluated on 2024 tune prior to any 2025 re-run.
3. **Domain Abbreviation Validation & Reranking:** Measure ablation impact of the curated `ABBREVIATIONS` subset on 2024 Suite A/B before enabling in `retrieval/text.py`.
4. **Ranker-Integrated Hypothesis Scoring:** Compare lightweight cross-encoder / score normalization to fix Top-3 near-misses where generic parts win sum aggregation (`OVEN`, `RIB`).

---

## 8. AI-Assistance Disclosure Note (Form 13 Input)

- **Code & Infrastructure:** Coding agents assisted with modularizing `common/faa_text.py`, `evaluation/{bm25,embeddings,protocol,suite_a,suite_b,fit,rq3,error_analysis_export}.py`, `retrieval/service.py`, API routes, tests, and the React pages (`EvaluationLabPage.jsx`, `EvidenceSearchPage.jsx`, `Graph.jsx`), with all benchmark numbers run strictly against real FAA SDR files (`SDR-2023..2025.csv`) and verified tests.
- **To Verify Personally (Muhammad Umar):** Review the 30 error-analysis notes against source FAA narratives, approve any abbreviations added in FYP-II, confirm live staging numbers, and rewrite this chapter in your own voice.
