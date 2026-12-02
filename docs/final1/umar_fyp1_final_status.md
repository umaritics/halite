# Umar — FYP-I Final: work done vs remaining

**Owner:** Muhammad Umar (Retrieval & Ranking)  
**Prepared:** 2026-12-01  
**Sources:** `docs/plan/AGENT_GUIDE_UMAR.md`, `docs/plan/BENCHMARK_PROTOCOL.md`, current `main`

---

## Brief verdict

**Offline Suite B + B6 + RQ3 + latency evidence are done.**  
**Product Must gap left for the panel:** Evaluation Lab + Evidence Search UI (**WP-U6**). Staging graph migrate (WP-U5) waits on your Neo4j backup. Human report / ~30 failure labels remain yours.

Rough share: **~70–80% of Must engineering done**; **panel-visible Must** still blocked mainly by WP-U6 pages.

---

## Work packages (AGENT_GUIDE §6)

| ID | Tier | Status | Notes |
| --- | --- | --- | --- |
| **WP-U0** Corpus builder | Must | **Mostly done** | Multi-year fetch, pairs, splits on VM; `dataset_profile.md` may still need a refresh |
| **WP-U1** B0 freeze + B1 | Must | **Done** | B0 module + B1 in product `diagnostic_retrieval`; tests + 2025 numbers |
| **WP-U2** BM25 + harness core | Must | **Done** | Offline evaluation package; B2 on 2025 |
| **WP-U3** Dense + B4 + B5 | Must | **Done** | B3–B5 (+ B4 ablation); 2025 committed under `docs/mid1/logs/` |
| **WP-U4** `retrieval.service` + routes | Must | **Done** | `/summary`, `/search`, `/rank` + latency DEC (`p95≈276ms`) |
| **WP-U5** Part/System/Model graph | Must | **Code ready** | Migration + memory + `?include=parts,systems`; **do not apply on staging Neo4j until you back up** |
| **WP-U6** Evaluation Lab + Evidence Search | Must | **Not started** | **Next / largest panel gap** (`/evaluation/runs` API ready) |
| **WP-U7** B6 + RQ3 + replay + ablation | Should | **Mostly done** | B6 + RQ3 numbers committed; case-replay UI / breakdown still open |
| **WP-U8** B7 LLM baseline | Stretch | Skip unless agreed | |

---

## What you personally still owe (not agent-only)

1. **Error analysis:** hand-classify ~30 failures of the best method.  
2. **Report / defense:** retrieval design, protocol, results tables, FYP-II plan.  
3. **Presentation charts:** once Lab exists, verify every number is file-backed (no hand typing).  
4. Optional: abbreviation list / narrative reading if still open from §7.

---

## Suggested finish order

1. **WP-U6** Evaluation Lab + Evidence Search (needs your visual review).  
2. **WP-U5** apply migration on staging after Neo4j backup.  
3. Your **error analysis** (~30 B5 failures) + report tables.  
4. Case-replay polish in Lab (Should) if time remains.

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
