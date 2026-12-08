---
id: mod-diagnostics
title: Diagnostics module
status: active
owners: [Umar]
updated: 2026-11-20
depends_on: [ctx-data-graph]
---

# Module: Diagnostics

## Purpose

Given `asset_id` + `symptom_text`, retrieve graph-backed historical context, produce a **deterministic initial ranking** of investigative checks, validate citations, and optionally ask the LLM to explain structured evidence (not invent procedures).

## Primary files

| File | Role |
| --- | --- |
| `backend/api/routes/diagnostics.py` | One-shot diagnose, legacy chat, stateless copilot turn; cache; citation validation; LLM gate |
| `backend/services/diagnostic_retrieval.py` | History context, similar-symptom search, `build_diagnostic_context` |
| `backend/tests/test_diagnostic_retrieval.py` | Unit/integration tests Umar extends |
| `frontend/src/pages/Diagnostics.jsx (removed 2026-11-24)` | Shahmeer UI consumer |

## Key functions (`diagnostic_retrieval.py`)

| Function | Behavior (label honestly) |
| --- | --- |
| `asset_history_context` | Recent records for an asset from graph |
| `similar_symptom_records` | Lexical / field overlap style similarity (not proven embedding index) |
| `resolution_outcomes` | Follow-on outcomes for candidate IDs |
| `build_diagnostic_context` | Assembles context for diagnose |
| `rank_diagnostic_checks` | Deterministic part ranking + stable tie-break (U3) |
| `build_copilot_context` | Accumulated symptoms + observations, optional aircraft scope, bounded fleet scan |
| `rank_copilot_checks` | Active evidence only; excludes explicitly ruled-out components |
| `ranking_delta` | Stable moved-up/down/new/dropped + newly retrieved evidence delta |

## Copilot contract

`POST /api/maintenance/copilot/turn` accepts
`{session_id?, asset_id?, message, case_state?}`. `asset_id` is optional; absent
means fleet-wide retrieval. The client carries state because the server is
stateless. The response includes `reply`, merged `case_state`, deterministic
`ranked_checks`, `ranking_delta`, evidence, citation validation, `llm_status`,
and warnings.

Case state has `symptoms`, `observations`, `checks_done`, `ruled_out`, and
`open_questions`. LLM extraction is strict JSON; invalid extraction retains the
raw message. Model failure returns HTTP 200 with `reply:null`, an unavailable
status, and deterministic evidence/ranking. Unknown aircraft is 404; blank or
oversized messages are 422.

`symptoms` and `observations` are intentionally distinct extraction fields. A
reported crack may therefore appear only as an observation while Symptoms is
empty; the frontend must not promote it automatically. Changing that taxonomy
belongs to the extraction contract, not presentation normalization.

Explicit record IDs and aircraft/date/topic report requests are selected
deterministically before the model summarizes them. Superseded records remain
visible evidence but are excluded from copilot recommendations; `diagnostics.py`
queries `integrity.validity.superseded_by` via `SUPERSEDES` links so overwritten
`status` fields cannot hide active supersessions (while retaining fallback for
legacy unit-test fixtures), and `investigation/prose.py` honours an explicit
`is_superseded` boolean over stale `status`.

When an aircraft is selected, fleet retrieval deliberately excludes that asset
and can return other-aircraft matches. Those records are ranking context, not a
claim about the selected aircraft; the frontend preserves them and labels their
provenance rather than filtering or reranking them.

## Ranking honesty (Mid-I)

- Current approach is **case-based / heuristic exploratory ranking**, not a trained predictive fault model.
- Conflict-detection F1 must **not** be reported as diagnostic accuracy.
- Scores are ranking aids, **not** calibrated probabilities.
- Weights: `RANK_WEIGHT_ASSET_HISTORY=0.4`, `RANK_WEIGHT_FLEET_MATCH=0.6`, `RANK_SUPERSEDED_PENALTY=0.3`.
- **B1 (FYP-I Final):** fleet exclude resolves Asset UUID → tail; asset-history weight × symptom Jaccard (min 0.05); superseded if `status` or incoming `SUPERSEDES` (`corrected_by` on history rows).
- Frozen **B0** for benchmarks: `backend/evaluation/baseline_b0.py`; protocol `docs/plan/BENCHMARK_PROTOCOL.md`.
- Tie-break: score DESC → evidence_count DESC → part_name ASC. Evidence IDs and sources sorted.

## LLM boundary

- `GroqService` rejects `None`/blank content. GPT-OSS uses low reasoning effort,
  excludes reasoning output, and has a larger completion budget. The default is
  consistently `openai/gpt-oss-20b` in config, wrapper, and `.env.example`.

- Live Groq required for fresh diagnose unless a valid diag cache hit exists.
- Missing live model → controlled **503** (or clear cache path), never silent fake diagnosis.
- Citations: `services/citation_validation.py` — FAA-shaped tokens verified against graph; fabricated IDs → `[UNVERIFIED:…]` and `citation_validation.invalid_ids`.
- Tests: `test_citation_validation.py`, `test_api_diagnostics.py`. Handoff: [docs/mid1/12_u4_u5_diagnostics_handoff.md](../../../docs/mid1/12_u4_u5_diagnostics_handoff.md).

## Contract freeze (diagnose)

Request: `{ "asset_id": "...", "symptom_text": "..." }`  
Response fields expected by UI (verify in code before renaming): `ranked_checks`, explanation, evidence/citations, citation validation status, warnings. Coordinate renames with Shahmeer.

## U2 retrieval bounds (real Neo4j corpus)

- Asset window: `list_asset_history_recent` (DESC + LIMIT), default 30 for diagnose context.
- Fleet scan: `list_service_records(limit=FLEET_SCAN_CAP)` with `FLEET_SCAN_CAP=2500` in `diagnostic_retrieval.py`.
- Outcomes: batched `get_service_records_by_ids`.
- Controlled failures: unknown asset history → 404; diagnose with empty history → 404.
- Staging evidence: [docs/mid1/11_u2_real_data_retrieval.md](../../../docs/mid1/11_u2_real_data_retrieval.md).

## Related

- Flow: [FLOW-diagnose.md](../../flows/FLOW-diagnose.md)
- U1 audit (executed inventory): [diagnostics_u1_audit.md](diagnostics_u1_audit.md)
- WP-U6 UI & evaluation APIs: [DEC-20261202-wp-u6-evaluation-search-ui](../../decisions/DEC-20261202-wp-u6-evaluation-search-ui.md) — `frontend/src/features/retrieval/EvidenceSearchPage.jsx` (`/app/search`) and `frontend/src/features/evaluation/EvaluationLabPage.jsx` (`/app/evaluation`) backed by `/api/retrieval/*` and `/api/evaluation/*` (`docs/mid1/logs/` artifacts + `evaluation_runs` model).
- V1 completion (WP-U0..U7): [DEC-20261205-umar-v1-completion](../../decisions/DEC-20261205-umar-v1-completion.md) — `backend/common/faa_text.py`, `backend/evaluation/{protocol,suite_a,error_analysis_export}.py`, live-graph BM25/Graph/RRF + per-hypothesis `breakdown`, `EvaluationRun` sync, and multi-method Case Replay.
- Retrieval v2 (`hybrid_v2` / `B7`): [DEC-20261207-retrieval-v2-symptom-part](../../decisions/DEC-20261207-retrieval-v2-symptom-part.md) — `backend/common/{faa_abbreviations,part_canon}.py`, `backend/evaluation/{bm25_prefix,assoc,rerank,rank_b7,tune_b7}.py`, `backend/retrieval/resources/assoc_v1.json.gz`, and `_rank_live_graph_v2` in `backend/retrieval/service.py`.

## Retrieval v2 (`hybrid_v2` / `B7`) design

- **Channels (`rank_b7.py` / `V2Config`):**
  1. `lexical`: append-mode abbreviation expansion (`165` verified shorthands, `tokenize_expanded`) + `PrefixBM25` (`np.searchsorted` prefix IDF/avgdl, removing the `fleet_cap=2500` bottleneck).
  2. `dense` *(optional offline)*: FastEmbed ONNX `bge-small-en-v1.5` over the same visible prefix when cached.
  3. `assoc`: pruned Multinomial NB (`SymptomPartAssociation`) fit on expanded `Discrepancy` text (never `PartName`) and shipped in Python package resources (`retrieval/resources/assoc_v1.json.gz`, avoiding `/app/data` Docker volume shadowing).
  4. `graph`: `same_aircraft` / `same_model` scope weighting.
  5. `rerank` *(optional offline)*: `Xenova/ms-marco-MiniLM-L-6-v2` cross-encoder over top-50 candidate records.
- **Live vs Offline routing (`retrieval/service.py`):** Offline `hybrid_v2` runs `B7` (`b7_config_v1.json`) and falls back explicitly to `B7-lite` with a warning when `fastembed` is absent; live `_rank_live_graph_v2` uses `b7_lite_config_v1.json`, applies conservative part canonicalization (`canonical_part`), enforces the **live citation rule** (drops `assoc`-only parts with zero live graph records), includes `"assoc"` alongside the 4 standard `breakdown` keys, and warns `"assoc model unavailable"` if the artifact is missing.

## Investigation session extension

Usman now owns diagnostic routes and the model adapter under the vertical plan.
Persisted session routes delegate the existing Copilot without changing its
stateless response fields. Quick diagnosis adds opt-in degraded mode and content-
aware cache invalidation; its citations are constrained to the IDs shown in the
prompt. See [investigation_sessions.md](investigation_sessions.md). Policy and
sentence-grounding fields remain explicitly unconfigured until their packages land.

Copilot adds uncalibrated beliefs, explicit policy inputs and actual Mid-I ranker
metadata without changing frozen fields. Ranking imports go through the investigation
port. See [investigation_decisions.md](investigation_decisions.md). No operating
point or probability wording is enabled.

## Sentence-audit extension

Managed sessions and quick diagnosis now supply additive sentence audits and exact
source narratives. The UI preserves original Markdown, displays pending or explicit
experimental status, exposes sentence reasons and opens saved citation text.
No accepted support threshold or safety whitelist is fabricated. See
[investigation_grounding.md](investigation_grounding.md) and
[FLOW-grounding.md](../../flows/FLOW-grounding.md) for calibration and replay rules.

## Instant Graph Mode (`skip_llm`) & `hybrid_v2` Routing (2026-12-08)

- **Opt-in bypass (`skip_llm: bool = False`):** `POST /api/maintenance/diagnose`, `POST /api/maintenance/copilot/turn`, and `POST /api/sessions/{id}/turns` accept `skip_llm=True` (omitted/false by default) to return live Neo4j + `hybrid_v2` ranking, beliefs, UTF-16 grounding, and templated explanations without blocking on CPU Ollama calls.
- **Unified v2 routing:** `turns.py` forwards `settings` into `_run_copilot_turn` when `question_controller is None` (preserving `mid_heuristic-v1` when `SESSION_QUESTIONS_ENABLED=True`), and `diagnose()` delegates to `retrieval.service.rank` when `RETRIEVAL_MODE` is `hybrid_v2`, `hybrid_rrf`, `bm25`, or `graph`.
- **Enriched deterministic fallback:** `investigation/explain.py::templated_explanation()` summarizes up to 3 top candidates, score signal hints, and verbatim FAA record excerpts with pre-punctuation citations (`not written by a model`).
- **Dedicated fast interactive LLM (`GEMINI_API_KEY` / `GEMINI_MODEL`):** When `GEMINI_API_KEY` is set in `.env`, `main.py` initializes `app.state.chat_llm_service` (`is_rich_chat=True`) targeting Google's OpenAI-compatible Gemini endpoint (`gemini-2.5-flash`), routed via `api.deps.get_chat_llm_service` for `/sessions/{id}/turns`, `/maintenance/diagnose`, `/maintenance/copilot/turn`, and `/maintenance/chat` while keeping background conflict analysis on the primary LLM (Ollama `phi4-mini`). Rich chat sessions use `investigation/prose.py::build_rich_reply_prompt()` (up to 8 active + superseded records, `MAX_RICH_REPLY_TOKENS=1024`, structured senior-engineer output with explicit superseded false-lead warnings and citation validation).
- **Evaluation artifacts (`backend/evaluation/artifacts/`):** Docker builds include committed Suite B (`b7_test_2025.json`, `b7_tune_2024.json`, `live_smoke.json`, `rq3`, `b6_weights`), enabling `B7-lite`/`B7 (v2)` charts and `b7` `PrefixBM25(..., expand=True)` Case Replay in staging.
