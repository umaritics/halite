---
id: DEC-20261205-umar-v1-completion
title: Complete remaining V1 (Umar) FYP-I Final retrieval, evaluation, and replay items
status: accepted
owners: [Umar]
updated: 2026-12-05
---

# DEC-20261205 — Remaining V1 Retrieval & Evaluation Completion

## Context

Most of Umar's V1 Retrieval & Ranking work packages (`WP-U1` through `WP-U6`, plus `WP-U5` staging Aura migration) were already delivered, leaving specific gaps from `docs/plan/AGENT_GUIDE_UMAR.md` and `docs/final1/umar_fyp1_final_status.md`:
1. `backend/common/faa_text.py` and explicit `part_change`/`jasc_change` columns in `fetch_sdr_data.py` (`WP-U0`).
2. `evaluation/protocol.py` (`assert_no_leak`), Suite A metrics (`recall_at_k`, `mrr`, `ndcg_at_k`, `paired_bootstrap_ci`), `evaluation/suite_a.py`, and analytical BM25 / leakage unit tests (`WP-U2`).
3. Live-graph serving for `bm25`, `graph`, and `hybrid_rrf` in `retrieval/service.py` when offline `SDR-*.csv` files are not mounted, per-hypothesis `breakdown` in Evidence Search, embedder downgrade visibility in `/api/health`, and raw-corpus caching (`WP-U4`/`WP-U7`).
4. Multi-method & rank-shift Case Replay (`GET /api/evaluation/replay/{pair_id}`, `EvaluationRun` sync via `sync_evaluation_runs_to_db`), Lab & Search UI breakdowns, and a blank human error-analysis worksheet exporter (`evaluation/error_analysis_export.py`) (`WP-U7` / `§7`).

## Decision

1. **WP-U0 & Suite A (`common/faa_text.py`, `scripts/fetch_sdr_data.py`, `evaluation/protocol.py`, `evaluation/metrics.py`, `evaluation/suite_a.py`):**
   - Added pure-Python FAA narrative splitting, boilerplate stripping, manual-reference (`33-51-00` -> `ATA33`) tokenization, `part_change` classification, and fixture tests.
   - Implemented `assert_no_leak` and the stratified Suite A harness + metrics (`Recall@10`, `MRR`, `nDCG@10`, masked-part variant) with analytical 5-doc BM25 and leakage tests.

2. **Retrieval Service, Live Modes & Health (`retrieval/service.py`, `api/routes/retrieval.py`, `main.py`):**
   - Added cached offline CSV loading (`_load_cached_corpus`), graceful FastEmbed -> BM25 downgrade tracking, live-graph `bm25`/`graph`/`hybrid_rrf` execution with `SUPERSEDES` awareness when offline CSVs are absent, and additive `retrieval_mode`/`retrieval_corpus_available`/`retrieval_downgraded` fields in `main.py` `/api/health` (additive change flagged for steward Usman).
   - Preserved `rank(..., mode="mid_heuristic")` byte-for-byte parity with legacy `rank_copilot_checks` while attaching per-hypothesis `breakdown` on non-heuristic modes and on `/api/retrieval/search`.

3. **WP-U7 Case Replay, DB Sync & Human Tooling (`api/routes/evaluation.py`, `EvaluationLabPage.jsx`, `EvidenceSearchPage.jsx`, `evaluation/error_analysis_export.py`):**
   - Enhanced `/api/evaluation/replay/{pair_id}` to compute unaware vs aware (`λ=0.3`) rank shifts, per-item `breakdown`, and `b1`/`b2`/`b4`/`b5` method comparisons across either `sdr_poc_corpus.csv` or live graph records.
   - Synced committed evaluation runs idempotently into `evaluation_runs` (`EvaluationRun`) via `/api/evaluation/runs`.
   - Rendered rank-shift badges, breakdown pills, and method comparisons in `EvaluationLabPage.jsx` and `breakdown` readouts in `EvidenceSearchPage.jsx`.
   - Provided `evaluation/error_analysis_export.py` to export blank 30-case failure / 100-narrative review sheets for Umar without fabricating human judgements.

## Consequences

- Every automated engineering item in Umar's V1 FYP-I Final roadmap (WP-U0 through WP-U7) is backed by tests and committed code.
- Draft error-analysis, 100-narrative abbreviation, final report chapter, and defense slide packages are prepared under `docs/work/umar/` and `docs/fyp1-final/` (all AI-assisted drafts flagged for Umar's own verification and Form 13 disclosure).
