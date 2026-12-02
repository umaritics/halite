---
id: DEC-20261202-role-home-pagination-perf
title: Role-based home dashboard, multi-item pagination, unified form/dropdown styling, and graph summary/badge speedup
status: accepted
owners: [Umar, Shahmeer, Usman]
updated: 2026-12-02
---

# DEC-20261202 — Role-based Home, Pagination, Forms & Load Speedup

## Context

1. `/app/home` rendered identical generic summary cards regardless of whether the signed-in user was a technician, supervisor, or administrator.
2. Several multi-item pages (`Assets`, `AssetHistory`, `EvidenceSearchPage`, `TeamAccess`, `EvaluationLabPage` artifact list) rendered full arrays without page controls, and native `<select>` dropdowns/forms lacked consistent dark/light `color-scheme`, custom chevrons, and field labels.
3. Page loads were slow because:
   - `integrity.dashboard.summary` and `queue_page` called `_all_records(graph_repo)`, executing 42+ sequential Neo4j round-trips across ~2,079 records on every home/integrity load.
   - `Sidebar` (`useReviewBadge.js`) polled `GET /api/maintenance/review-queue` (full `needs_review` node payloads) every 30s on every route just to read `.length`.

## Decision

1. **Role-based Home (`frontend/src/features/home/HomePage.jsx`):**
   - Renders role-specific hero, quick-workflow cards, prioritized summary widget ordering, and activity panels for `technician`, `supervisor`, and `admin`, while preserving the three independent `/retrieval/summary`, `/integrity/summary`, and `/sessions/summary` fetches and honest failure handling.
2. **Pagination (`frontend/src/components/ui/Pagination.jsx`):**
   - Added shared `<Pagination />` primitive and paginated `Assets` (18/page), `AssetHistory` (20/page, auto-jumping to `#<record_id>`), `EvidenceSearchPage` (10/page), `TeamAccess` members/audit tables (10/page), and `EvaluationLabPage` artifact list (12/page).
3. **Forms & Dropdowns (`frontend/src/index.css`):**
   - Added `color-scheme: dark/light`, unified `.halite-input` / `.halite-label` / `.halite-checkbox`, and custom theme-aware SVG chevrons + dark/light `<option>` contrast on `select.halite-input`.
4. **Backend & Badge Speedups:**
   - Added `integrity_summary_groups()`, `list_awaiting_review_records()`, and `count_needs_review()` on `IntegrityMixin` / `MemoryIntegrityMixin` so `/api/integrity/summary` runs 1 grouped Cypher query instead of 42 round-trips and `/api/integrity/queue` runs 1 filtered query.
   - Added `GET /api/maintenance/review-queue/count` and updated `useReviewBadge.js` to use it when available (skipping hidden-tab polls).

## Consequences

- Home and Review Queue badge overhead drops from dozens of full-node Cypher queries to single lightweight count/group queries.
- All edited shared/other-vertical files are flagged for partner review per `CONTRACTS.md`.
