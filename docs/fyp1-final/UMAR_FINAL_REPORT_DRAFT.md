# Retrieval and Ranking — FYP-I Final Report Chapter

**Author:** Muhammad Umar  
**Vertical:** V1 — Retrieval and Ranking (`backend/retrieval/`, `backend/evaluation/`, `frontend/src/features/{retrieval,evaluation,graph}/`)  
**Quantitative sources:** committed Suite B / RQ3 / latency artifacts under `docs/mid1/logs/`  
**Qualitative sources:** `docs/work/umar/error_analysis_2025_b2_sheet.csv`, `docs/work/umar/narrative_abbreviations_draft.md`

---

## 1. Mission, Contribution, and Research Questions

Given an aircraft tail number and a free-text fault symptom, Halite’s Retrieval and Ranking vertical returns historical FAA Service Difficulty Reports (SDRs) that were already known at query time, respects correction links (`SUPERSEDES`), and ranks candidate parts. Retrieval itself does not call a language model.

Three research questions guide the work:

- **RQ1 (Graph vs Lexical Scope):** Does graph-constrained retrieval (same aircraft + same make/model) find useful history better than keyword retrieval alone?
- **RQ2 (Hybrid Lexical + Semantic Fusion):** Does combining BM25 and dense rankings beat dense retrieval alone?
- **RQ3 (Correction-Aware Demotion):** Does demoting superseded records reduce misleading recommendations when later corrections change the part label?

Rankings are decision aids for investigation, not calibrated failure probabilities and not airworthiness certificates.

---

## 2. Mid-I Baseline Audit (D1–D4) and Freezing B0 → B1

Audit of the Mid-I pipeline in `backend/services/diagnostic_retrieval.py` found four defects:

1. **D1 — Broken own-aircraft exclusion:** Fleet similarity compared tail strings (`asset_key`) to internal Asset UUIDs (`exclude_asset_id`), so the selected aircraft’s own records were never excluded and were double-counted.
2. **D2 — Symptom-blind history:** Own-aircraft history was scored only by recency (`0.4 * 1/(i+1)`), ignoring the typed symptom.
3. **D3 — Overwritable validity:** Superseded state came from a mutable `status` string instead of `SUPERSEDES` relationships (`integrity.validity.superseded_by`).
4. **D4 — Unbounded scans:** Diagnose and Copilot paths re-fetched up to 2,500 full ServiceRecord payloads twice per turn without an index cache.

Frozen Mid-I behavior is **B0** (`baseline_b0.py` / `rank_b0.py`). **B1** (`mid_fixed`) fixes UUID↔tail exclusion, multiplies history weights by symptom Jaccard overlap (threshold ≥ 0.05), and reads correction validity from graph links.

---

## 3. Retrieval System Architecture

1. **Text normalization (**`backend/common/faa_text.py`**):** Extracts supplemental citations, splits symptom narrative from post-hoc findings, strips boilerplate (`AIRCRAFT WAS GROUNDED:`, `(OPEN)` / `(CLOSED)`), and keeps ATA references (`33-51-00`, `ATA33`).
2. **Rankers (**`backend/evaluation/` **+** `backend/retrieval/`**):**
   - **B2 — BM25:** Okapi BM25 over cleaned part + narrative tokens (no external search service).
   - **B3 — Dense:** FastEmbed `BAAI/bge-small-en-v1.5` (384-d ONNX) with memory-mapped vector cache; no PyTorch in the runtime image.
   - **B4 — Graph scope:** Same-tail and same make|model recency only. Staging Aura migration created `300` Part, `159` System, `13` AircraftModel nodes with `2,054` `INVOLVES`, `2,079` `CONCERNS`, and `118` `OF_MODEL` edges.
   - **B5 — Hybrid RRF:** Reciprocal Rank Fusion (`k=60`) over B2+B3 (and a tested B2+B3+B4 ablation).
   - **B6 — Fitted hybrid:** Coordinate-ascent weights on normalized `[bm25, dense, scope, recency]`, fit only on the 2024 tune split.
3. **Serving and UI:** `retrieval/service.py` honors `RETRIEVAL_MODE`, falls back from offline CSV+vectors to live-graph BM25 / graph / hybrid, and reports downgrades on `/api/health`. Evidence Search (`/app/search`) and Evaluation Lab (`/app/evaluation`) expose live method comparison, bootstrap charts, RQ3 tables, Case Replay, and per-hypothesis signal breakdown. Graph (`/app/graph`) can show Part/System edges.

---

## 4. Benchmark Protocol and Leakage Discipline

Splits follow `docs/plan/BENCHMARK_PROTOCOL.md` and `correction_pairs.csv` / `splits.json`:

- **2023** — fit year (when used).
- **2024** — selection / tune (`n=345` evaluated, `7` skipped).
- **2025** — held-out test (`n=141` evaluated, `0` skipped); no weight fitting on this year.

**Knowledge-time rule:** each query is evaluated at its original `SubmissionDate` (not `DifficultyDate`). Only earlier reports (`submitted_ts < query_submitted_ts`) are visible, and the correcting report is excluded (`assert_no_leak` in `evaluation/protocol.py`).

**Suite B** reports Top-1 / Top-3 / Top-5 part accuracy with 1,000-resample 95% bootstrap CIs. **Suite A** (Recall@10, MRR, nDCG@10) is implemented for ATA-stratified system identification; full multi-year Suite A execution is planned for FYP-II on the staging VM corpus.

---

## 5. Experimental Results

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

*(Isolated* `suite_b_tune_2024_b5.json` *recorded B5 at 27.5% / 41.5% / 47.8% Top-1/3/5 on the same* `n=345`*.)*

### 5.2 Suite B — 2025 Held-Out Test Split (`n = 141`, `0` skipped)

Sources: `suite_b_test_2025_with_b2.json`, `suite_b_test_2025_all_rankers.json`, `suite_b_test_2025_b4.json`, `suite_b_test_2025_b5_triple.json`, `suite_b_test_2025_b6.json`.

| Method | Top-1 | 95% Bootstrap CI | Top-3 | Top-5 | Artifact |
| --- | ---: | --- | ---: | ---: | --- |
| **B0** Mid heuristic (frozen) | 14.9% | [9.2%, 20.6%] | 27.7% | 31.9% | `suite_b_test_2025_all_rankers.json` |
| **B1** Mid fixed (D1–D3) | 19.9% | [13.5%, 26.2%] | 28.4% | 31.9% | `suite_b_test_2025_with_b2.json` |
| **B2** BM25 lexical | 19.9% | [12.8%, 27.0%] | 34.0% | 39.7% | `suite_b_test_2025_all_rankers.json` |
| **B3** Dense (`bge-small-en-v1.5`) | 18.4% | [12.1%, 25.5%] | 33.3% | 36.9% | `suite_b_test_2025_all_rankers.json` |
| **B4** Graph scope only | 5.7% | [2.1%, 9.9%] | 10.6% | 13.5% | `suite_b_test_2025_b4.json` |
| **B5** Hybrid RRF (`B2+B3`) | **20.6%** | **[14.2%, 27.7%]** | **36.2%** | **40.4%** | `suite_b_test_2025_all_rankers.json` |
| **B5** Hybrid RRF (`B2+B3+B4`) | 19.1% | [12.8%, 26.2%] | 34.8% | 39.7% | `suite_b_test_2025_b5_triple.json` |
| **B6** Fitted hybrid (2024 weights) | 19.1% | [12.8%, 26.2%] | 32.6% | 39.7% | `suite_b_test_2025_b6.json` |

### 5.3 Honest Negatives and Ablations

- **RQ1:** Graph-only B4 (5.7% Top-1, 13.5% Top-5) shows that tail/model recency without symptom text cannot name parts. Adding unweighted B4 into triple RRF (19.1%) slightly dilutes B2+B3 (20.6%).
- **RQ2:** Hybrid B5 improves every 2025 metric over dense-only B3 (Top-1 18.4% → 20.6%, Top-5 36.9% → 40.4%). Bootstrap intervals overlap at `n=141`, so claims stay conservative.
- **B6 collapse:** Coordinate ascent on 2024 MRR put all weight on BM25 (`a_bm25=1.0`). On 2025, B6 (19.1%) trailed unweighted B5 (20.6%), which is why production prefers parameter-free RRF (`DEC-20261201-b6-fit-collapses-to-bm25.md`).

### 5.4 RQ3 and Latency

- **RQ3** (`rq3_tune_2024.json` `n=160`; `rq3_test_2025.json` `n=82`; `λ=0.3` on `named_to_named` pairs): on 2024, “correcting part Y above superseded X” moved from 87.5% to 88.1% (Top-1 stayed 28.8%). On 2025, aggregate Top-1 was 11.0% (95% CI [4.9%, 17.1%]) with Y-above-X at 90.2% for both unaware and aware settings under pure recency scoring; Case Replay still shows local promotion on individual pairs.
- **NFR-02 latency** (`latency_mid_heuristic.json`, `n=141`): p50 = 182.68 ms, p95 = 276.17 ms, mean = 191.95 ms (requirement ≤ 500 ms p95).

---

## 6. Qualitative Error Analysis and Abbreviation Audit

Thirty 2025 Top-1 misses under B2 were read against original and correcting FAA text (`docs/work/umar/error_analysis_2025_b2_classified_draft.md`):

| Cause | Count | Share | Pattern |
| --- | ---: | ---: | --- |
| Symptom → root-cause shift | 17 | 56.7% | Alert/indicator language vs repaired `COMPENSATOR`, `TRANSMITTER`, `CONNECTOR`, `WIRE`, `BLEED VALVE`, `EXTINGUISHER` |
| Part taxonomy / synonymy | 6 | 20.0% | `SIGN`/`LIGHT`, `BUTTON`/`FLASHLIGHT ASSY`, `DOOR`/`THRESHOLD`, `TUBING`/`TUBE` |
| Blank original + multi-cause | 3 | 10.0% | Missing `PartName` with odor/vibration symptoms (`TRANSFER TUBE`, `CONTROL SERVO`) |
| Near-miss Top-5 | 3 | 10.0% | True part at #2–#3 (`OVEN`, `APU`, `RIB`) behind generics such as `DOOR` |
| Early-year sparse history | 1 | 3.3% | 3 Jan 2025 query with almost no prior local history |

One hundred 2025 narratives were sampled for abbreviation inventory (`narrative_abbreviations_draft.md`). Manual and structural tokens are kept as a glossary only. A small component/action subset (`XMTR`, `INOP`, `HYD`, `PWR`, `EMER`, `APU`, `CB`, `R&R`, …) is reserved for FYP-II ablation on 2024; FYP-I production leaves `ABBREVIATIONS` empty.

---

## 7. FYP-II Evaluation and Extension Plan

1. Run full Suite A (`A` / `A-masked`) over the 2023–2025 staging corpus and publish results in Evaluation Lab.
2. Mine `(SymptomPattern)-[:RESOLVED_BY]->(Part)` edges from confirmed `named_to_named` corrections to attack the dominant symptom→root-cause error mode; tune on 2024 before any 2025 claim.
3. Ablate the curated abbreviation subset on 2024 Suite A/B before enabling it in `retrieval/text.py`.
4. Add light score normalization or reranking for Top-3 near-misses where exact named parts lose to high-frequency generics.

---
