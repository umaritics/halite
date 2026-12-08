---
id: dec-20261208-light-mode-scenarios-qa
title: Rich Aviation-Blueprint Light Mode, Instant Graph Mode (`skip_llm`), Real Showcase Presets, and Full-App Browser QA
status: accepted
date: 2026-12-08
owners: [Umar, Shahmeer, Usman]
---

# DEC-20261208 — Rich Light Mode, Instant Graph Mode, Showcase Presets & Full-App QA

## Context

1. Live interactive QA across all verticals surfaced UX and latency bottlenecks for demos and evaluations:
   - Staging CPU Ollama (`phi4-mini`) required ~45 s + ~206 s per fresh diagnosis/session turn, frequently hitting the 120 s timeout (`LLM_REQUEST_TIMEOUT_S`).
   - Persisted session turns (`turns.py`) skipped forwarding `settings` to `_run_copilot_turn`, causing `hybrid_v2` to be bypassed on saved sessions, while `diagnose()` bypassed `retrieval.service.rank`.
   - Light Mode relied on washed-out near-white surfaces and lacked Tailwind opacity-modifier support on hex CSS variables, lowering contrast and visual hierarchy compared with Dark Mode (`html.dark`).
   - `evaluation/artifacts/` files were not packaged inside `./backend` for Docker/staging builds to serve `B7` (`B7-lite` / `B7 (v2)`) and `live_smoke` in `EvaluationLabPage` and `HomePage`.

## Decision

1. **Opt-in Instant Graph Mode (`skip_llm=True`) & Enriched Templated Explanations:**
   - Added `skip_llm: bool = False` on `POST /api/maintenance/diagnose`, `POST /api/maintenance/copilot/turn`, and `POST /api/sessions/{id}/turns` (`default: False` to preserve existing contracts).
   - Forwarded `settings` when `question_controller is None` so persisted sessions use `RETRIEVAL_MODE="hybrid_v2"` while preserving frozen `mid_heuristic-v1` when `SESSION_QUESTIONS_ENABLED=True`.
   - Wired `diagnose()` to `retrieval.service.rank` and upgraded `templated_explanation()` to summarize the top 3 candidates, signal breakdown, and verbatim FAA record excerpts with pre-punctuation citations (`not written by a model`).
2. **Evaluation Artifacts in Docker Build (`backend/evaluation/artifacts/`):**
   - Packaged Suite B, RQ3, `b6_weights`, `latency_mid_heuristic`, `b7_test_2025.json`, `b7_tune_2024.json`, and `live_smoke.json` under `backend/evaluation/artifacts/`, surfaced `B7-lite`/`B7 (v2)` and `live_smoke` via `/api/evaluation/overview`, and added `b7` replay using `PrefixBM25(..., expand=True)`.
3. **Rich Aviation-Blueprint Light Mode (`html.dark` untouched):**
   - Switched CSS custom properties in `frontend/src/index.css` + `frontend/tailwind.config.js` to space-separated RGB channels (`rgb(var(--...) / <alpha-value>)`) fixing broken opacity utilities across light & dark themes.
   - Added cool aviation-blueprint slate backdrops, `.halite-tint-{orange,sky,emerald,violet}` accented KPI cards, gradient CTA buttons, and WCAG AA contrast fixes across V1/V2/V3 views without modifying `html.dark`.
4. **Real FAA SDR Showcase Presets & Full-App QA:**
   - Added `frontend/src/features/investigation/scenarios.js` with curated real-aircraft scenarios (`813SK`, `508AE`, `860NW`), launcher strips on `InvestigationsPage`, `QuickDiagnose`, `EvidenceSearchPage`, `EvaluationLabPage`, and `Graph`, and full-app scroll/a11y/interaction fixes verified in Vitest (`359/359`) and live headless Chromium (`0` page errors, `0` horizontal overflow across desktop & mobile).
