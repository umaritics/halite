---
id: ctx-scope
title: Domain scope, non-goals, deferred work
status: active
owners: [all]
updated: 2026-10-16
---

# Domain scope and deferred work

## In scope now (product)

- **Maintenance domain only** for Mid-I demos and claims.
- Neo4j-backed `Asset` / `ServiceRecord` graph.
- Diagnostic retrieve → rank → cite → (optional) LLM explanation.
- Existing conflict detection + review queue (preserve; do not rebuild).
- CI (backend tests, frontend tests/build, Docker real-graph smoke).

## Explicitly out of Mid-I product claims

- Software-engineering “decision vault” UX as the product story (legacy code may remain but must not be presented as Halite’s Mid-I feature set).
- MCP product work.
- New PostgreSQL multi-tenant SaaS migration (unless already present and proven).
- Technician Academy, predictive maintenance training, inventory forecasting.
- Full UI redesign that breaks API contracts.
- Silent demo/memory mode while claiming live Neo4j + live LLM.

## Deferred after Mid-I (Umar / team)

| Item | Why deferred |
| --- | --- |
| New trained diagnostic model | Stabilize graph + deterministic ranker first |
| Full vector-index hybrid retrieval (if not already working) | Current POC uses lexical/heuristic similarity; do not over-claim |
| Calibrated fault probabilities | Ranking scores ≠ probabilities |
| Broad component dependency graphs | Causal edges not justified by current data |
| Advanced multi-turn diagnostic session persistence | Vertical slice first |
| Production CD / multi-tenant SaaS hardening | Ops authority + green CI required |
| react-router 7 upgrade | `npm audit` leaves 2 moderate advisories on 6.x whose fix is a breaking major; client-only SPA with fixed `/app/...` link prefixes. Do after Mid-I with full test run |
| vitest 5 upgrade | Dev-only advisories; breaking major |
| Materialize `RESOLVED_BY` edges in Neo4j Aura | Requires VM Neo4j backup + schema migration; Retrieval v2 ships the offline-learned symptom→part `assoc_v1.json.gz` prior instead ([DEC-20261207](../decisions/DEC-20261207-retrieval-v2-symptom-part.md)) |
| Expand Aura corpus beyond 2,079 records | Staging Aura holds 2,079 POC records; broader historical coverage uses offline FAA CSVs or `assoc_v1.json.gz` filtered through live citations |
| Re-fit V3 belief temperature / policy for `hybrid_v2-v1` | `investigation/beliefs.py` checks `ranker_version`; `SESSION_QUESTIONS_ENABLED` stays `false` until new calibration parameters are fit and verified for `hybrid_v2-v1` |
| Build 196k `bge-small` dense `.npy` cache on workstation/VM | Skipped on constrained Windows CPU (~70 min / 1.55 GB ONNX batch buffer); `use_dense` remains wired in `rank_b7.py`, `suite_b.py`, and `scripts/build_embedding_cache.py` |

## FYP-II plan (proposed 2026-12-14)

The FYP-II plan in [`docs/fyp2/`](../../docs/fyp2/README.md) schedules most items above: Technician Academy (M07),
graph tenancy, reliability analytics, PDF intake, the full-corpus dense cache, and the belief re-fit for
`hybrid_v2-v1`. See [DEC-20261214](../decisions/DEC-20261214-fyp2-master-plan.md).

| Item | Status in FYP-II |
| --- | --- |
| On-site training of airline staff on the Academy | **Not planned.** Replaced by a logged outreach campaign and a learner study with declared proxy participants; RQ5 claim limited to novice learners on held-out FAA cases (proposed; needs the supervisor's agreement in Form 10) |
| UAT with airline technicians | Planned with the closest declared participants available (licensed engineers if any agree, otherwise aerospace faculty, maintenance instructors, senior aerospace students) |
| Parts-demand forecasting | Still excluded (SDR data is not a parts-consumption record) |
| OCR of scanned or photographed reports | Measured and reported, or stated plainly as unsupported; never claimed without measurement |

## Legacy software domain

The user-authorized retirement branch removes software routers, agents, domain
adapter and software regression suite. Production startup injects no software
demo data. Existing data and graph compatibility methods remain for the existing
graph endpoints and ops-protected manual reset; these are frozen infrastructure,
not product features. Owner review/merge remains pending. Historical docs live
in `docs/obsolete/`. See DEC-20261121-legacy-retirement.
