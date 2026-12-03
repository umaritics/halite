---
id: dec-20261203-investigation-performance-caching
title: Investigation frontend code splitting, SWR memory caching, and backend payload/query optimizations
status: accepted
owners: [Usman]
date: 2026-12-03
---

# Decision: Investigation performance and bounded caching strategy

## Context

With `home/` and `investigation/` dashboards upgraded to display interactive charts and telemetry, loading full 1.25 MB experiment artifacts on every dashboard visit, calling unpooled HTTP clients or repeated graph lookups per diagnostic turn, and loading all routes inside one eager main JS bundle unnecessarily slowed initial paint and increased Vercel static bandwidth. At the same time, privacy rules forbid storing user-owned session data in `localStorage`, and experiment rules forbid bypassing SHA-256 verification.

## Decision

Adopt explicit, bounded caching and lazy-loading rules across Vertical V3 without modifying any SHA-256-frozen research files:

1. **Lazy route chunks (`home/manifest.jsx`, `investigation/manifest.jsx`):**
   - Load `HomePage`, `InvestigationsPage`, `InvestigationWorkspace`, `QuickDiagnose`, and `ResearchPage` via `React.lazy` + `<Suspense>` so initial bundle weight shrinks and Recharts/markdown chunks load on demand.
2. **In-memory user-scoped SWR cache & request deduplication (`investigation/queryCache.js`):**
   - Scope every cache entry by `${user.id}:${user.organization_id}:${user.role}` in a bounded (`<= 64`) in-memory `Map` (never Web Storage).
   - **Cached with background revalidation:** `/sessions/experiments?view=summary`, `/sessions/experiments` (`ResearchPage`), `/maintenance/assets?limit=200` (shared across `InvestigationsPage` & `QuickDiagnose`), Home vertical summaries, and `/sessions/summary`. Revalidation failures clear the failed entry immediately so offline states never display stale metrics.
   - **Never cached on client:** Active investigation turns/replay (`POST /sessions/{id}/turns`, `GET /sessions/{id}`) or mutation responses (`create`, `close`, `diagnose`). Successful mutations invalidate `home:` and `sessions:summary` keys immediately.
   - **Logout cleanup:** Signing out clears the entire in-memory cache (`clearQueryCache()`).
3. **Render isolation & memoization:**
   - Extract `ObservationComposer` inside `InvestigationWorkspace.jsx` so textarea keystrokes do not re-render conversation history, Recharts donuts, or evidence panels.
   - Wrap heavy chart/evidence cards (`DashboardWidgets`, `BeliefBars`, `GroundedReply`, `SavedEvidencePanel`, `TurnDeltaStrip`) in `React.memo` and memoize `ResearchPage` chart series.
4. **Backend optimizations (`research_results.py`, `sessions.py`, `diagnostics.py`, `grounding.py`, `groq_service.py`):**
   - Add `GET /api/sessions/experiments?view=summary` (~1.5 KB summary projection for HomePage vs ~1.25 MB full publication) and cache checksum-verified compact JSON bytes (`load_results_json_bytes`) after recomputing artifact SHA-256 fingerprints on every request (tamper resistance preserved).
   - Remove the unused `previous_context = build_copilot_context(...)` graph scan in `_run_copilot_turn`; batch/context-reuse cited record lookups in `diagnose()`; cap `_save_cache` at 256 compact entries with `mtime`/`size`-guarded in-memory mirror.
   - Cache pre-tokenized frozen 2023 part vocabulary via `fitted_part_tokens()`, aggregate `SessionService.summary()` in one SQL `SELECT` instead of three, and reuse pooled `httpx.Client` connections in `GroqService._chat_openai_compatible`.

## Consequences

- Zero change to API contracts, frozen policy checksums, auth/RBAC isolation, or offline honesty guarantees.
- Faster SPA tab switching, reduced Vercel bandwidth, lower staging CPU/DB/HTTP overhead, and smoother typing inside multi-turn investigations.
