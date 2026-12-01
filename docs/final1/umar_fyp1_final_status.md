# Umar — FYP-I Final: work done vs remaining

**Owner:** Muhammad Umar (Retrieval & Ranking)  
**Prepared:** 2026-12-01  
**Sources:** `docs/plan/AGENT_GUIDE_UMAR.md`, `docs/plan/BENCHMARK_PROTOCOL.md`, current `main`

---

## Brief verdict

**Offline Suite B research lane is largely done (B0–B5 measured; B6 fitting in progress).**  
**Product Must gaps left:** Evaluation Lab + Evidence Search UI (WP-U6), fuller retrieval API surface + latency DEC (WP-U4 remainder), Parts/Systems graph migration (WP-U5), and your **human-only** report / error analysis.

Rough share: **~55–65% of Must engineering done**; **~30–40% of panel-visible Must** still open because the Lab/search pages are required for the 15‑minute presentation.

---

## Work packages (AGENT_GUIDE §6)

| ID | Tier | Status | Notes |
| --- | --- | --- | --- |
| **WP-U0** Corpus builder | Must | **Mostly done** | Multi-year fetch, pairs, splits on VM; `dataset_profile.md` may still need a refresh |
| **WP-U1** B0 freeze + B1 | Must | **Done** | B0 module + B1 in product `diagnostic_retrieval`; tests + 2025 numbers |
| **WP-U2** BM25 + harness core | Must | **Done** | Offline evaluation package; B2 on 2025 |
| **WP-U3** Dense + B4 + B5 | Must | **Done** | B3–B5 (+ B4 ablation); 2025 committed under `docs/mid1/logs/` |
| **WP-U4** `retrieval.service` + routes | Must | **Partial** | `RETRIEVAL_MODE`, `/summary`, rank via port; still missing full `/search` + `/rank` contract routes, health fields, latency DEC |
| **WP-U5** Part/System/Model graph | Must | **Not started** | Idempotent migration + memory equivalents + additive overview |
| **WP-U6** Evaluation Lab + Evidence Search | Must | **Not started** | **Largest remaining product gap for the panel** |
| **WP-U7** B6 + RQ3 + replay + ablation | Should | **Partial** | B6 fit+2025 done (collapsed to BM25; no win vs B5). RQ3 / case replay / UI breakdown still open |
| **WP-U8** B7 LLM baseline | Stretch | Skip unless agreed | |

---

## What you personally still owe (not agent-only)

1. **Error analysis:** hand-classify ~30 failures of the best method.  
2. **Report / defense:** retrieval design, protocol, results tables, FYP-II plan.  
3. **Presentation charts:** once Lab exists, verify every number is file-backed (no hand typing).  
4. Optional: abbreviation list / narrative reading if still open from §7.

---

## Suggested finish order

1. Finish **B6** fit on 2024 + one 2025 eval (Should, but cheap after harness).  
2. Close **WP-U4** API contract (`POST /retrieval/search`, `/rank`) without UI.  
3. **WP-U5** graph layer (backend only).  
4. **WP-U6** Evaluation Lab + Evidence Search (needs your visual review).  
5. RQ3 + case replay (Should) if time remains.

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
