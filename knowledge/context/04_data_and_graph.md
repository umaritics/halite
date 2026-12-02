---
id: ctx-data-graph
title: Data model and graph
status: active
owners: [Umar, Usman]
updated: 2026-12-02
---

# Data and graph

## Corpus

- Source: public FAA Service Difficulty Reports (SDR).
- Processed POC path (ignored by git): `backend/data/processed/sdr_poc_corpus.csv`.
- Typical POC scale (file evidence): ~2,079 records, ~118 assets; dense demo asset `813SK`.
- Staging reconciliation found 2,079 nodes but 2,078 `ABOUT` links: record
  `AALA202506230216` (`991AU`) is the single orphan. The source has 2,079
  unique IDs and no blank asset keys. Do not mutate staging without a backup
  and approved repair; retrying ingest now idempotently repairs missing links.
- Licence notes: `docs/DATA_LICENCE.md`.
- **WP-U5 (2026-12-02):** Aura logical backup at VM `backups/wp_u5_neo4j/neo4j-aura-pre-wp-u5/`; Part/System/AircraftModel layer applied on staging Aura (300/159/13 nodes).

## Node types (maintenance)

| Label | Key ideas |
| --- | --- |
| `Asset` | Aircraft; `tail_number` / Registry N-number |
| `ServiceRecord` | One SDR filing; `record_id`, `occurred_at`, part/JASC/text, `status`, `analysis_state`, nullable confidence, classification/rationale/candidate/model metadata |
| `Part` | Normalised part name; `id = part:<NAME>` |
| `System` | JASC/ATA system; `jasc_code`, `ata_chapter` |
| `AircraftModel` | Fleet model key from Asset make/model |

## Relationship types

| Type | Meaning | Provenance |
| --- | --- | --- |
| `ABOUT` | Record → Asset | From ingest |
| `PRECEDED_BY` | Chronological prior on same asset | From ingest ordering |
| `SUPERSEDES` | Newer record supersedes older; properties `scope`, `confidence`, `rationale`, `created_at`, `method`, `model_version`, `decided_by`, `decided_at`; one per ordered pair | Written only by `integrity/apply.py` (rule R1, model, or a reviewer's accept) |
| `NOT_SUPERSEDES` | A reviewer rejected this pair; properties `decided_by`, `decided_at` | Written by reject; the pair is not proposed again |
| `INVOLVES` | ServiceRecord → Part | WP-U5 migration (`001_retrieval_part_system_model`) |
| `CONCERNS` | ServiceRecord → System | WP-U5 migration |
| `OF_MODEL` | Asset → AircraftModel | WP-U5 migration |

Do **not** invent causal “causes/fixes” edges without data justification (Mid-I deferred).

## Status values (service records)

Workflow status includes `unscored`, `no_action`, `auto_accepted`,
`needs_review`, `accepted`, `rejected`, and `superseded`. Analysis coverage is
separate: `unscored`, `scored`, `needs_review`, `reviewed`. Review queue remains
`status == needs_review`.

## Access patterns

- List fleet records/history/corrections: maintenance routes use store-level
  filtering and deterministic pagination; corrected-by data is derived from
  incoming `SUPERSEDES` edges.
- Assets list: `GET /api/maintenance/assets?limit&offset&q&sort` returns projected
  rows + `total` (not a bare array).
- Graph overview: default cluster hubs; product UI scopes with `asset_id` and
  projected properties (`graph/projections.py`). Avoid `RETURN n` for lists.
- Diagnostic context: Umar `asset_history_context`, `similar_symptom_records`, `build_diagnostic_context`.
- Always bound limits on dense assets (e.g. history `limit`).

## Modes

| Mode | When | Product claim |
| --- | --- | --- |
| Neo4j live | `DEMO_MODE=false` + Neo4j configured | Required for Mid-I “real data” demo |
| Memory | `DEMO_MODE=true` or Neo4j missing | Tests / degraded only — label honestly |
