# AI Use in Retrieval & Ranking (V1), 20 November to 6 December 2026

**Owner:** Muhammad Umar  
**Purpose:** Input for the team University Disclosure Sheet (Form 13, collated by Shahmeer).

---

## 1. Tools and Models Used

| Tool | What it assisted with | Where recorded |
| --- | --- | --- |
| Coding agents (Antigravity / Codex / Claude / Cursor) | Implementing and refactoring V1 modules under `backend/common/`, `backend/retrieval/`, `backend/evaluation/`, and `frontend/src/features/{evaluation,retrieval,graph}/`; unit and UI tests; knowledge-bank ADRs; exporting failure/narrative worksheets; formatting report and slide drafts | Git history; `knowledge/decisions/DEC-20261201..1205*`; worksheets under `docs/work/umar/` |
| `BAAI/bge-small-en-v1.5` (FastEmbed ONNX) | Dense embedding retriever used as B3 (and inside B5 / B6) — not a generative coding tool | `docs/mid1/logs/suite_b_test_2025_all_rankers.json`, `b6_weights_2024.json` |

---

## 2. Summary of V1 Commits (20 Nov – 5 Dec 2026)

| Commit | Date | Summary |
| --- | --- | --- |
| `17beff0` | 2026-11-20 | Added B3 dense embedding baseline (FastEmbed) and vector cache |
| `5d50078` | 2026-11-23 | Added B5 RRF hybrid ranker and committed 2025 B3/B5 Suite B runs |
| `20850a4` | 2026-11-27 | Added `backend/retrieval/service.py` and wired `RETRIEVAL_MODE` |
| `9c676c1` | 2026-11-27 | Added graph-only B4 ranker and B2+B3+B4 fusion ablation |
| `c20203a` | 2026-12-01 | Added B6 coordinate-ascent weight fit (2024 only) + status matrix |
| `b48740a` | 2026-12-01 | Added `/api/retrieval/*`, `/api/evaluation/*`, WP-U5 Part/System/Model migration, RQ3 scripts |
| `5f8d854` | 2026-12-01 | Added offline latency probe (`p50=182.68 ms`, `p95=276.17 ms`) |
| `7b1be5c` | 2026-12-02 | Shipped WP-U6 Evaluation Lab, Evidence Search UI, Graph taxonomy toggle, header theme toggle |
| `caac820` / `0672f8a` | 2026-12-02 | Fixed WP-U5 CLI import and recorded Neo4j Aura migration (300 Part, 159 System, 13 AircraftModel) |
| `8b962f6` | 2026-12-05 | Completed `common/faa_text.py`, protocol/suite_a, live-graph BM25/RRF serving, Case Replay, `error_analysis_export.py` |
| `7c21265` | 2026-12-05 | Added FYP1 report/slide drafts, error-analysis sheets, Form 13 disclosure inputs |

---

## 3. Automated Verification vs Review Boundary

- Suite B / RQ3 / latency tables in the report drafts trace to `docs/mid1/logs/` and are checked by `backend/tests/test_umar_report_numbers.py`.
- Offline multi-year FastEmbed runs used the staging VM corpus. The 30-failure worksheet used local `SDR-2025.csv` with B2 because FastEmbed and 2023/2024 CSVs live on the VM.
- Error-analysis categories, abbreviation decisions, and report/slide prose are in submission-ready form under `docs/work/umar/` and `docs/fyp1-final/`; each document ends with an assistance note.

---

## 4. Sign-Off Checklist (Muhammad Umar)

- [ ] List any standalone AI chat tools used outside this repository (if any).
- [ ] Confirm the 30 failure cases and category counts after personal review.
- [ ] Confirm the FYP-II abbreviation subset (and that FYP-I leaves `ABBREVIATIONS` empty).
- [ ] Confirm report chapter and defense slides after personal review before team merge / Form 13 handoff.

---
