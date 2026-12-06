---
id: dec-retrieval-v2-symptom-part
title: Retrieval v2 (`hybrid_v2` / `B7`): full-prefix BM25, abbreviation expansion, part canon, cross-encoder rerank, and association prior
status: proposed
owners: [Umar]
created: 2026-12-07
---

# DEC-20261207 — Retrieval v2: closing the symptom → part gap

## Context

1. Live staging `/api/health` runs `RETRIEVAL_MODE="mid_heuristic"` over `2,079` Neo4j records (`retrieval_corpus_available=false`, `fastembed` absent from runtime `requirements.txt`, `SESSION_QUESTIONS_ENABLED=false`). Weak Jaccard matches return `"No relevant service history was found..."`.
2. Offline Suite B baselines (`B0–B6`) clip visible context to `fleet_cap=2500` most recent records out of `~196k` filings, tokenize without aviation shorthand expansion (`HYD`, `APU`, `INOP`, `CB`), and keep `B4` graph co-occurrence at equal `1/(k+rank)` weight with `B2` / `B3`.
3. Building dense `BAAI/bge-small-en-v1.5` vectors across all `196,409` corpus rows on local Windows CPU hit ONNXRuntime single-batch memory limits and ~70-minute runtime; dense support remains intact cleanly for VM/workstation cache builds.

## Decision (Pre-Registered Before Held-Out 2025 Run)

1. **Append-mode abbreviations (`backend/common/faa_abbreviations.py`):** Expand `165` aviation shorthands verified `>= 20` times in `2023` `Discrepancy` narratives (`check_abbreviations.py`), always retaining the original token so literal tokens (`ASSY`, `VLV`, `APU`) remain exact-matchable.
2. **Conservative part canonicalization (`backend/common/part_canon.py`):** Normalize punctuation, trailing `ASSY`/`ASSEMBLY`, `25` curated unambiguous synonyms (`TUBING->TUBE`, `WIRING->WIRE`, `WINDSCREEN->WINDSHIELD`), and `2023`-supported plural folding (`part_canon_plurals.json`). Distinct physical concepts (`SIGN != LIGHT`, `BULB != LIGHT`) are never merged.
3. **Full-prefix leakage-safe BM25 (`backend/evaluation/bm25_prefix.py`):** Replace the `fleet_cap=2500` cutoff with `PrefixBM25` indexed via `np.searchsorted(..., end)` so IDF and `avg_dl` never see future documents (`>= query_time`).
4. **Offline symptom→part association model (`backend/evaluation/assoc.py` & `retrieval/resources/`):** Ship the learned `RESOLVED_BY` prior (`SymptomPartAssociation`, Multinomial NB over expanded `Discrepancy` tokens pruned to top-30 parts/token) as a gzip artifact in Python package code (`backend/retrieval/resources/assoc_v1.json.gz`) rather than Neo4j edges or `backend/data/`, because Docker mounts a persistent volume at `/app/data` that shadows image files. Keep `eval` fit isolated (`2023` for tune, `2023+2024` for test) from production (`2023–2025`, `for_evaluation=false`).
5. **Pre-registered 2024-only greedy sweep & frozen configs:** Tune strictly on `2024` (`n=345`) with `2025` locked (`tune_b7.py` refuses `--split test`). Commit frozen `backend/evaluation/params/b7_config_v1.json` (`expand=True, fleet_cap=None, top_records=40, use_rerank=True, w_bm25=1.0, w_rerank=0.5`) and `backend/evaluation/params/b7_lite_config_v1.json` (`expand=True, fleet_cap=None, top_records=40, use_rerank=False, w_bm25=1.0`) before executing `run_suite_b --split test` **once** on `2025` (`n=141`).
6. **Live citation rule & runtime honesty:** `_rank_live_graph_v2` exposes `"hybrid_v2"` (`"b7"`), drops `assoc`-only parts that lack any matching live graph record, warns `"assoc model unavailable"` if missing, and never claims dense/cross-encoder ran in live serving. `docker-compose.vm.yml` sets `RETRIEVAL_MODE: "hybrid_v2"` (takes effect upon Umar's review & merge).

## Consequences

- `B0–B6` baselines and `tests/test_umar_report_numbers.py` remain byte-for-byte unchanged; all new retrieval code is additive.
- On 2024 tune (`n=345`), removing `fleet_cap=2500` + `+expand` (`B7-lite`) jumped exact accuracy from `B5` `0.2696 / 0.4696` to `0.3507 / 0.5246`, and adding `Xenova/ms-marco-MiniLM-L-6-v2` (`B7`) pushed it to **`0.3623 / 0.5420`** (`+9.27 pp` Top-1, `+7.24 pp` Top-5). Greedy 2024 selection kept `canon=False`, `use_assoc=False`, and `w_graph=0.0` at full 196k scale.
- V3 `beliefs.load_parameters` checks `ranker_version`; `SESSION_QUESTIONS_ENABLED` remains `false` until calibration is re-fit for `hybrid_v2-v1`.
