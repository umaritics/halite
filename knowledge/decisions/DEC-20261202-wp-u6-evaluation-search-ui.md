---
id: DEC-20261202-wp-u6-evaluation-search-ui
title: WP-U6 Evaluation Lab, Evidence Search, Graph taxonomy toggle, and global header theme toggle
status: accepted
owners: [Umar]
updated: 2026-12-02
---

# DEC-20261202 — WP-U6 Evaluation Lab & Evidence Search UI

## Context

WP-U6 in `docs/plan/AGENT_GUIDE_UMAR.md` requires product pages for Evidence Search (`features/retrieval/`) and Evaluation Lab (`features/evaluation/`), the `evaluation_runs` SQLAlchemy table, evaluation/search route completion, and a parts/systems toggle on the Knowledge Graph page. Additionally, the dark/light theme toggle previously appeared only on Landing, Login, and Settings rather than in page headers across all screens.

## Decision

1. **Evaluation model and APIs (`backend/db/models/evaluation.py`, `backend/api/routes/evaluation.py`):**
   - Added `EvaluationRun` (`evaluation_runs` table) registered via `db/models/__init__.py`.
   - Added `GET /api/evaluation/overview` (consolidating committed `docs/mid1/logs/` Suite B 2025/2024 runs, RQ3 results, B6 fitted weights, and latency probe) and `GET /api/evaluation/pairs` for Case Replay.
   - Populated `GET /api/evaluation/summary` stats directly from committed 2025 Suite B artifacts (no hand-typed constants).
   - Enhanced `GET /api/evaluation/replay/{pair_id}` to resolve pairs from `correction_pairs.csv` / `ground_truth_pairs.csv` and compute before/after BM25 + correction-demotion comparisons on `sdr_poc_corpus.csv` when available.

2. **Retrieval search endpoint (`backend/api/routes/retrieval.py`):**
   - Added optional `filters` (`jasc_code`, `part_name`, `scope`) on `POST /api/retrieval/search`, resolved `asset_uuid` and `scope` (`same_aircraft`, `same_model`, `fleet`), and returned per-signal `scores` (`part_overlap`, `text_overlap`, `fleet_match`, `validity_factor`, `combined`).
   - Preserved `retrieval.service.rank` output keys unchanged for `mid_heuristic` parity.

3. **Frontend features (`features/retrieval/`, `features/evaluation/`, `features/graph/`):**
   - `EvidenceSearchPage` (`/app/search`): query box, optional aircraft picker, mode toggle (`mid_heuristic`, `bm25`, `dense`, `hybrid_rrf`), scope chips, JASC/part filters, per-signal bars, superseded badge + link to correcting report, and deep links to asset history.
   - `EvaluationLabPage` (`/app/evaluation`): split toggle (2025 held-out vs 2024 tune), Recharts bar chart with 95% Top-1 bootstrap whiskers and winner highlight, ablation table, B6 weight collapse summary, RQ3 comparison, latency NFR-02 readout, and interactive Case Replay.
   - `Graph.jsx`: added `Show shared parts & systems` toggle passing `include=parts,systems` when enabled (default off).

4. **Global header theme toggle (`components/ThemeToggle.jsx`):**
   - Extracted `ThemeToggle` (safely returning `null` outside `ThemeProvider` for isolated unit tests) and placed it inside `PageHeader` (`components/ui/PageHeader.jsx` and `features/investigation/feedback.jsx`), `QuickDiagnose`, `AssetHistory`, and `AcceptInvite` so every screen header exposes the toggle.

## Consequences

- Both WP-U6 pages register cleanly through `src/app/registry.js` manifests without editing `App.jsx` or `Sidebar.jsx`.
- Every metric shown in Evaluation Lab is read from committed JSON artifacts under `docs/mid1/logs/`.
- Existing isolated frontend tests without `ThemeProvider` remain unaffected while all routed screens expose the header toggle.
