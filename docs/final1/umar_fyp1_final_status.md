# Umar — FYP-I Final: work done vs remaining

**Owner:** Muhammad Umar (Retrieval & Ranking)  
**Prepared:** 2026-12-01  
**Sources:** `docs/plan/AGENT_GUIDE_UMAR.md`, `docs/plan/BENCHMARK_PROTOCOL.md`, current `main`  
**Updated:** 2026-12-06

---

## Brief verdict

**All engineering work packages (WP-U0 through WP-U7, Must + Should) are complete and tested.**  
Submission-ready drafts for error analysis, abbreviation decisions, report chapter, and defense slides are under `docs/work/umar/` and `docs/fyp1-final/`. Remaining work is Umar’s final review pass before demo / Form 13 handoff (optional staging UI click-through).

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

## Final review checklist (documents are submission-ready)

1. **Error analysis:** [`docs/work/umar/error_analysis_2025_b2_sheet.csv`](../work/umar/error_analysis_2025_b2_sheet.csv) and [`error_analysis_2025_b2_classified_draft.md`](../work/umar/error_analysis_2025_b2_classified_draft.md) — 30 cases classified (17 symptom→root-cause, 6 taxonomy, 3 blank, 3 near-miss, 1 early-year). Skim original/correction text; change a row only if you disagree.
2. **Abbreviations:** [`narrative_abbreviations_draft.md`](../work/umar/narrative_abbreviations_draft.md) — FYP-I leaves `ABBREVIATIONS` empty; curated FYP-II subset listed in §4. Confirm or edit the subset.
3. **Report & defense:** [`UMAR_FINAL_REPORT_DRAFT.md`](../fyp1-final/UMAR_FINAL_REPORT_DRAFT.md) and [`UMAR_DEFENSE_SLIDES.md`](../fyp1-final/UMAR_DEFENSE_SLIDES.md) — numbers from `docs/mid1/logs/`. Read once aloud; tweak wording if needed.
4. **Form 13:** tick checkboxes in [`AI_DISCLOSURE_DECEMBER.md`](../work/umar/AI_DISCLOSURE_DECEMBER.md) after that review.
5. **Optional before demo:** click `/app/evaluation`, `/app/search`, `/app/graph` on staging.

---

## Suggested finish order

1. Skim the 30-case sheet + abbreviation §4 decision (30–60 min).  
2. Read report chapter + rehearse 6 defense slides.  
3. Tick Form 13 checklist; optional staging UI check.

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
