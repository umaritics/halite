# Umar — FYP-I Final: work done vs remaining

**Owner:** Muhammad Umar (Retrieval & Ranking)  
**Prepared:** 2026-12-01  
**Sources:** `docs/plan/AGENT_GUIDE_UMAR.md`, `docs/plan/BENCHMARK_PROTOCOL.md`, current `main`  
**Updated:** 2026-12-05

---

## Brief verdict

**All engineering work packages (WP-U0 through WP-U7, Must + Should) are complete and tested.**  
Remaining items are strictly Umar's human-only deliverables (manual ~30 failure classification via `evaluation/error_analysis_export.py`, optional abbreviation audit, and report/defense verification).

---

## Work packages (AGENT_GUIDE §6)

| ID | Tier | Status | Notes |
| --- | --- | --- | --- |
| **WP-U0** Corpus builder & text | Must | **Done** | `common/faa_text.py`, `part_change`/`jasc_change` columns in `fetch_sdr_data.py`, unit tests (`test_umar_final_packages.py`) |
| **WP-U1** B0 freeze + B1 | Must | **Done** | B0 module + B1 in product `diagnostic_retrieval`; tests + 2025 numbers |
| **WP-U2** BM25 + Suite A/B + protocol | Must | **Done** | Analytical BM25 test, `protocol.assert_no_leak`, `suite_a.py` + `Recall@10`/`MRR`/`nDCG@10`, `suite_b.py` |
| **WP-U3** Dense + B4 + B5 | Must | **Done** | B3–B5 (+ B4 ablation); 2025 committed under `docs/mid1/logs/` |
| **WP-U4** `retrieval.service` + routes | Must | **Done** | Live-graph + offline serving for `mid_fixed`/`mid_heuristic`/`bm25`/`dense`/`graph`/`hybrid_rrf`, downgrade status in `/api/health`, latency DEC (`p95≈276ms`) |
| **WP-U5** Part/System/Model graph | Must | **Done on staging Aura** | Backup + migrate 2026-12-02: 300 Part, 159 System, 13 AircraftModel; INVOLVES 2054 / CONCERNS 2079 / OF_MODEL 118 |
| **WP-U6** Evaluation Lab + Evidence Search | Must | **Done** | Lab + Evidence Search + `EvaluationRun` sync + graph parts/systems toggle + theme toggle |
| **WP-U7** B6 + RQ3 + replay + ablation | Should | **Done** | B6 + RQ3 committed; multi-method Case Replay (`b1`/`b2`/`b5`, rank shift, breakdown) + `breakdown` UI + `error_analysis_export.py` |
| **WP-U8** B7 LLM baseline | Stretch | Skip unless agreed | |

---

## What you personally still owe (review & rewrite only)

All engineering & draft deliverables are ready; Umar reviews, verifies against source FAA texts, and puts the report/slides in his own words for defense / Form 13:

1. **Error analysis review (draft ready):** Review the exported 30 2025 failures and AI-drafted classifications in [`docs/work/umar/error_analysis_2025_b2_sheet.csv`](../work/umar/error_analysis_2025_b2_sheet.csv), [`docs/work/umar/error_analysis_2025_b2_draft.csv`](../work/umar/error_analysis_2025_b2_draft.csv), and [`docs/work/umar/error_analysis_2025_b2_classified_draft.md`](../work/umar/error_analysis_2025_b2_classified_draft.md) *(optional: run `--ranker b5` on the staging VM for full 2023–2025 FastEmbed comparison)*.
2. **Narrative abbreviation sign-off (draft ready):** Review the 100 real narratives in [`docs/work/umar/narrative_sample_100.csv`](../work/umar/narrative_sample_100.csv) and [`docs/work/umar/narrative_abbreviations_draft.md`](../work/umar/narrative_abbreviations_draft.md) before populating `ABBREVIATIONS`.
3. **Report & defense prep (drafts ready):** Review & personalize [`docs/fyp1-final/UMAR_FINAL_REPORT_DRAFT.md`](../fyp1-final/UMAR_FINAL_REPORT_DRAFT.md) and [`docs/fyp1-final/UMAR_DEFENSE_SLIDES.md`](../fyp1-final/UMAR_DEFENSE_SLIDES.md). Every metric references `docs/mid1/logs/`.
4. **Optional Presentation verification:** Confirm `/app/evaluation`, `/app/search`, and `/app/graph` render cleanly on staging before defense.

---

## Suggested finish order

1. **WP-U5** apply Part/System/Model migration on Aura (backup already on VM).  
2. Your **error analysis** (~30 B5 failures) + report tables.  
3. Case-replay polish in Lab (Should) if time remains.  
4. Vercel: frontend-only deploy (DEC-20261202); prune old deployments if storage still high.

---

## Current Suite B snapshot (2025 test, n=141)

| Ranker | Top-1 | Top-3 | Top-5 |
| --- | ---: | ---: | ---: |
| B0 | 0.149 | 0.277 | 0.319 |
| B1 | 0.199 | 0.284 | 0.319 |
| B2 | 0.199 | 0.340 | 0.397 |
| B3 | 0.184 | 0.333 | 0.369 |
| B4 | 0.057 | 0.106 | 0.135 |
| B5 (B2+B3) | **0.206** | **0.362** | **0.404** |
| B5 (B2+B3+B4) | 0.192 | 0.348 | 0.397 |
| B6 (2024-fit → BM25) | 0.192 | 0.326 | 0.397 |
