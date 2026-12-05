# AI Use in Retrieval & Ranking (V1), 20 November to 5 December 2026 (Draft for Form 13)

> **Draft prepared by the coding agent for Muhammad Umar on 2026-12-05.** It feeds the team's University Disclosure Sheet (**Form 13**, collated by Shahmeer). Every commit hash, file path, and command outcome here comes directly from the repository. **Read, correct anything you handled differently manually, and check off Section 4 before handing to Shahmeer.**

---

## 1. Tools & Models Used

| Tool | What it assisted with | Where recorded |
| --- | --- | --- |
| Coding agents (Antigravity / Codex / Claude) | Implemented & refactored V1 modules (`backend/common/`, `backend/retrieval/`, `backend/evaluation/`, `frontend/src/features/{evaluation,retrieval,graph}/`), unit & UI tests, knowledge-bank ADRs (`DEC-*`), exported 2025 failure/narrative worksheets, and drafted report/slide outlines | Git commits listed below; `knowledge/decisions/DEC-20261201..1205*`; PR summaries |
| `BAAI/bge-small-en-v1.5` (FastEmbed ONNX) | Not a generative coding tool — this is the 384-d CPU dense embedding retriever (`B3`, `B5`, `B6`) measured by the benchmark | `docs/mid1/logs/suite_b_test_2025_all_rankers.json`, `b6_weights_2024.json` |

---

## 2. Summary of V1 Commits (20 Nov – 5 Dec 2026)

| Commit | Date | Summary |
| --- | --- | --- |
| `17beff0` | 2026-11-20 | Added `B3` dense embedding baseline (`FastEmbed`) and vector cache |
| `5d50078` | 2026-11-23 | Added `B5` RRF hybrid ranker and committed 2025 `B3`/`B5` Suite B runs |
| `20850a4` | 2026-11-27 | Added `backend/retrieval/service.py` and wired `RETRIEVAL_MODE` |
| `9c676c1` | 2026-11-27 | Added graph-only `B4` ranker and `B2+B3+B4` fusion ablation |
| `c20203a` | 2026-12-01 | Added `B6` coordinate-ascent weight fit (2024 only) + status matrix |
| `b48740a` | 2026-12-01 | Added `/api/retrieval/*`, `/api/evaluation/*`, WP-U5 Part/System/Model graph migration, RQ3 scripts |
| `5f8d854` | 2026-12-01 | Added offline latency probe (`p50=182.68 ms`, `p95=276.17 ms`) |
| `7b1be5c` | 2026-12-02 | Shipped WP-U6 Evaluation Lab, Evidence Search UI, Graph taxonomy toggle, header theme toggle |
| `caac820` / `0672f8a` | 2026-12-02 | Fixed WP-U5 CLI import & recorded Neo4j Aura migration (`300 Part`, `159 System`, `13 AircraftModel`) |
| `8b962f6` | 2026-12-05 | Completed `common/faa_text.py`, `protocol.py`, `suite_a.py`, live-graph BM25/RRF serving, Case Replay, & `error_analysis_export.py` |

---

## 3. Automated Verification vs Human Review Boundary

- **Verified by tests:** All reported tables in `UMAR_FINAL_REPORT_DRAFT.md` and `UMAR_DEFENSE_SLIDES.md` trace directly to committed JSON logs under `docs/mid1/logs/` and are checked by `backend/tests/test_umar_report_numbers.py`. Live staging `/api/health` confirms `8b962f6` deployed (`graph_mode="neo4j"`, `maintenance_record_count=2079`, `retrieval_mode="mid_heuristic"`).
- **Local vs VM distinction:** Offline multi-year FastEmbed runs (`B3`/`B5`/`B6`) ran on the VM corpus (`/home/umar/halite/corpus_data/`). The local workstation 30-failure worksheet (`docs/work/umar/error_analysis_2025_b2_sheet.csv`) and 100-narrative sample (`narrative_sample_100.csv`) ran against local `SDR-2025.csv` using `B2` because `fastembed` and `SDR-2023`/`SDR-2024` are hosted on the VM.
- **Drafts requiring Umar's human verification:** AI-assisted failure categorizations (`error_analysis_2025_b2_classified_draft.md`), abbreviation list (`narrative_abbreviations_draft.md`), report prose (`UMAR_FINAL_REPORT_DRAFT.md`), and slide script (`UMAR_DEFENSE_SLIDES.md`).

---

## 4. Sign-Off Checklist (To Complete by Muhammad Umar)

- [ ] List any standalone AI chat tools you used directly outside this repository (if any).
- [ ] Confirm you inspected a sample of the 30 exported failure cases in `error_analysis_2025_b2_draft.csv` against the original & correcting FAA texts (or re-ran `--ranker b5` on the VM).
- [ ] Confirm you verified the abbreviations in `narrative_abbreviations_draft.md` before any FYP-II tokenizer update.
- [ ] Rewrite/personalize `docs/fyp1-final/UMAR_FINAL_REPORT_DRAFT.md` in your own words before merging into the team report.
