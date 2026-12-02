---
id: DEC-20261202-graph-assets-scalable-pagination
title: Property projections, paginated assets, and aircraft-scoped graph overview
status: accepted
owners: [Umar, Shahmeer]
updated: 2026-12-02
---

# DEC-20261202 — Scalable assets list + Knowledge Graph loads

## Context

`GET /api/maintenance/assets` returned every Asset with full node maps. `GET /api/graph/overview` was called with `limit=3000`, `RETURN n` (including heavy ServiceRecord analysis fields), then the UI scoped to one aircraft and loaded the WebGL bundle eagerly. That does not scale past the ~2.2k-node POC.

## Decision

1. **Assets page API:** `GET /api/maintenance/assets` returns `{ items, total, limit, offset }` with `limit` (1–200, default 50), `offset`, `q` (tail search), `sort=tail|count`. Rows use projected Asset fields + `record_count`. Tail uniqueness uses `get_asset_by_tail`, not a full scan.
2. **Graph overview:** default `view=cluster` (Asset hubs only). Preferred product path is `asset_id=<uuid>` for one aircraft subgraph with projected properties and truncated free text. `view=fleet` remains an explicit opt-in slice (`limit` max 1000). Response includes `meta` (`view`, `truncated`, counts).
3. **Frontend:** Assets page uses server pagination; pickers request `limit=200`. Graph loads the aircraft list from the assets API, fetches only the selected aircraft subgraph, and lazy-loads the WebGL `GraphViewer`.

## Consequences

- Clients that assumed a bare JSON array for `/maintenance/assets` must read `.items` (verify scripts and UI updated; `unwrapAssetsPage` tolerates legacy arrays in tests).
- Whole-fleet 3D dumps of every ServiceRecord are no longer the default.
- Cross-owner: `maintenance.py` / `features/assets` (Shahmeer) plus `graph` / `features/graph` (Umar).
