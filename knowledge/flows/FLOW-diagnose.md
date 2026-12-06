---
id: flow-diagnose
title: Diagnostic investigation flow
status: active
owners: [Umar, Shahmeer]
updated: 2026-10-25
---

# FLOW-diagnose — evidence-grounded investigation

## Actors and entry points

- Technician → Diagnostics **Copilot** → `POST /api/maintenance/copilot/turn`
- Technician → **Quick diagnose** → `POST /api/maintenance/diagnose`

The one-shot contract is preserved. Copilot adds a stateless multi-turn path;
the browser sends the structured case state on every request.

## Copilot happy path

1. Technician optionally selects an aircraft; **All fleet** is the default.
2. UI sends `{session_id?, asset_id?, message, case_state}`.
3. The model extracts new facts into strict case-state JSON. Invalid extraction
   retains the raw message instead of discarding it.
4. Retrieval runs again over all accumulated symptoms and observations. An
   aircraft filter adds its bounded history; fleet retrieval remains bounded by
   `FLEET_SCAN_CAP`.
5. The established deterministic heuristic ranks active evidence. Ruled-out
   components and superseded records cannot become recommendations.
6. The backend compares the previous and new deterministic rankings and emits
   moved-up/down/new/dropped components plus newly retrieved record IDs.
7. For report help, explicit IDs or aircraft/date/topic criteria select records
   deterministically before model summarization.
8. The model phrases a reply only from supplied records and asks at most one
   question. Citation validation flags unknown or out-of-context IDs.
9. The UI shows the thread, editable case state, movement badges, evidence,
   citation status, and deep links into aircraft history. Case State is the sole
   structured list of extracted case facts; the inspector does not repeat it.
   Selecting a current ranked component scopes the inspector strictly to that
   check's evidence IDs. It deterministically groups records only when exact
   aircraft identity, component, and condition agree; previews three exact-ID/date
   reports; labels same-aircraft, other-aircraft/fleet, or unavailable provenance;
   and expands each original narrative independently. Turn evidence is shown
   immediately and read-only asset-history/record-list APIs can resolve the
   original record without invoking the record conflict endpoint.
10. The current unsaved workspace is versioned and persisted separately from
    named saved sessions. Route remounts and refreshes hydrate it directly—without
    inference or ranking animation—and source-aware Asset History links return to
    `/app/diagnostics`. **New investigation** explicitly clears the active snapshot.
11. Named local sessions are saved/resumed/deleted with guarded `localStorage` calls.

## Quick-diagnose path

1. User selects an aircraft and enters one symptom.
2. Backend retrieves bounded asset and fleet context and ranks checks.
3. A live model phrases the explanation; citation validation verifies IDs.
4. Empty model content or an empty parsed explanation is an explicit 503, never
   a blank successful response.

## Failure modes

| Case | Expected |
| --- | --- |
| Unknown copilot aircraft | 404 before model work |
| Blank or >4000-character message | 422 |
| Copilot model unavailable/rate-limited/empty | 200, `llm_status:"unavailable"`, `reply:null`; ranking/evidence retained |
| No relevant records | Explicit no-relevant-history response; no invented records |
| Invalid or out-of-context citation | ID marked unverified and omitted from `valid_ids` |
| Superseded record | Visible as superseded evidence, absent from recommendation inputs |
| Browser storage denied/corrupt | Chat remains usable; session persistence warning |
| Quick diagnose empty model output | 503 with explicit detail |

## Dependency graph

```mermaid
flowchart TB
  subgraph frontend
    D[Diagnostics.jsx]
    EI[DiagnosticEvidenceInspector + provenance/grouping helper]
    S[(guarded localStorage sessions)]
    C[api/client.js]
    H[AssetHistory deep link]
  end
  subgraph backend
    R[api/routes/diagnostics.py]
    RET[services/diagnostic_retrieval.py]
    V[services/citation_validation.py]
    G[services/groq_service.py]
    CACHE[data/diag_cache/cache.json]
    QR[graph/queries.py facade to graph/repo]
  end
  subgraph data
    N[(Neo4j Asset/ServiceRecord)]
  end
  D -->|copilotTurn / diagnose| C --> R
  D --> EI
  D <--> S
  R -->|accumulated case| RET --> QR --> N
  R --> G
  R --> V --> QR
  R -->|one-shot only| CACHE
  D -. evidence record .-> H
```

## File dependencies

- `Diagnostics.jsx` → `client.js` → `diagnostics.py`
- `Diagnostics.jsx` → `DiagnosticEvidenceInspector.jsx` → `utils/diagnosticEvidence.js (removed 2026-11-24)`
- `diagnostics.py` → additive copilot helpers in `diagnostic_retrieval.py`
- `diagnostic_retrieval.py` → `queries.py` → Neo4j/memory store
- `diagnostics.py` → `groq_service.py` + `citation_validation.py`
- One-shot `/diagnose` retains its diagnostic cache path; the key now fingerprints count, mode, prompt version and retrieved context
- Evidence click → `/app/asset-history/<asset uuid>#<record_id>`

## Model format boundary

`GroqService.chat` uses prose mode by default. JSON extraction methods, Copilot fact extraction and quick-diagnose explanation
calls request JSON explicitly, including usage-aware calls. Both providers preserve the format
through retries. The repository facade delegates to vertical mixins; ranking,
diagnostic response fields and failure semantics remain unchanged by this split.

## Persisted session wrapper and opt-in outage handling

`POST /api/sessions/{id}/turns` loads server-owned case state and delegates the
stateless Copilot workflow, then atomically stores its response/evidence/snapshot.
Unlike the compatibility endpoint, it supplies template text on outages. See
[FLOW-sessions.md](FLOW-sessions.md). Quick diagnosis retains 503 by default;
`allow_degraded=true` adds ranking/evidence, a null explanation and
`fallback_explanation` on outages. Diagnose citations are restricted to IDs in the
bounded prompt, including the bounded ranked-evidence IDs. Empty cache explanations
are ignored. Model wording failures never create a blank successful explanation.

## Decision-core extension

Copilot ranking imports now pass through `investigation/ranker_port.py`; the
compatibility aliases preserve the existing scores/context. Additive uncalibrated
beliefs, version metadata and unconfigured policy inputs are returned. A session
snapshot stores those beliefs/entropy. See [FLOW-decision-selection.md](FLOW-decision-selection.md).

## Additive sentence audit

After ordinary/cached/degraded explanation selection, attach the saved-context
L2/L3 audit without rewriting explanation, ranking or metadata-only evidence.
Configuration is frozen before inference. See [FLOW-grounding.md](FLOW-grounding.md)
for sentence scoring, source narratives and independent human calibration.

```mermaid
flowchart LR
  Diagnose[Existing diagnose output] --> Audit[Sentence audit against exact prompt sources]
  Audit --> UI[Original prose plus badges and saved source text]
```

## Bounded runtime phrasing

```mermaid
flowchart LR
  Context[Full deterministic ranking / saved evidence] --> Prose[investigation/prose.py]
  Prose --> Budget[2048 UTF8 bytes / 192 output tokens / three excerpts]
  Budget --> Model[Existing provider and resource limits]
  Model --> Check[Reject provider-marked truncated prose]
  Check --> IDs[Validate actual model-supplied IDs]
  IDs --> Audit[Sentence audit with same source boundary]
  Context --> Preserve[Complete ranking / case state / saved evidence unchanged]
  Check --> Fallback[Explicit fallback on provider failure]
```

Quick diagnosis keeps its source/JSON contract but requests at most60words and
512tokens; malformed structured fragments are withheld. Complete legacy plain
prose remains compatible. Runtime prompt/cache versions change; published frozen
question/abstention/model-comparison methods and generation budgets do not.

## Retrieval v2 (`hybrid_v2` / `B7`) ranking pipeline

When `RETRIEVAL_MODE` (or `mode` override) resolves to `hybrid_v2` (`b7`),
`investigation/ranker_port.py` delegates to `retrieval/service.py`:

```mermaid
flowchart LR
  Q[Symptom + Observations] --> EXP[Append-Mode Abbreviation Expansion]
  EXP --> BM25[PrefixBM25 over live or visible prefix]
  EXP --> ASSOC[SymptomPartAssociation prior]
  Q --> GRAPH[Graph Scope: same_aircraft / same_model]
  BM25 --> RRF[weighted_rrf fusion]
  ASSOC --> CITE[Live Citation Filter: drop 0-record assoc parts]
  CITE --> RRF
  GRAPH --> RRF
  RRF --> RO[Canonical ruled_out + breakdown incl. assoc]
  RO --> PORT[ranker_port.rank -> Copilot / Sessions / Search]
```
