---
id: mod-frontend
title: Frontend maintenance UX
status: active
owners: [Shahmeer]
updated: 2026-10-25
---

# Module: Frontend (maintenance)

## Purpose

Maintenance-only technician UX: assets, dated history, diagnostics, review queue, ingest, graph, settings.
The software-domain screens still exist in the repo but are **not reachable** (see
[DEC-20261016-frontend-maintenance-only](../../decisions/DEC-20261016-frontend-maintenance-only.md)).

## Primary paths

| Area | Files |
| --- | --- |
| Router + shell | `frontend/src/App.jsx` (routes, `<ProtectedRoute>` gate on `/app/*`, legacy redirects, review-count badge), `frontend/src/context/AuthContext.jsx` |
| Domain lock | `frontend/src/context/DomainContext.jsx` (fixed to `maintenance`) |
| Navigation | `frontend/src/components/Sidebar.jsx` (maintenance destinations + admin `Team & Access` + user/sign-out footer) |
| API adapter | `frontend/src/api/client.js` (`authAPI`, `adminAPI`, `maintenanceAPI`, single-flight 401 refresh interceptor) |
| Pages | `features/auth/Login.jsx`, `features/auth/AcceptInvite.jsx`, `features/admin/TeamAccess.jsx`, `features/assets/Assets.jsx`, `AssetHistory.jsx`, `ServiceRecords.jsx`, `Diagnostics.jsx`, `ReviewQueue.jsx`, `MaintenanceIngest.jsx`, `Graph.jsx`, `Settings.jsx`, `Landing.jsx`, `features/retrieval/EvidenceSearchPage.jsx`, `features/evaluation/EvaluationLabPage.jsx`, `features/investigation/scenarios.js` |
| Pure helpers | `frontend/src/utils/diagnostics.js` (error mapping, explanation recovery, `[UNVERIFIED]` split), `diagnosticEvidence.js` (exact aircraft provenance, discrepancy labels, deterministic evidence grouping), `diagnosticWorkspace.js` (versioned active-workspace persistence), `format.js` (dates), `loadError.js` |
| Tests | `frontend/src/test/*` (Vitest, API mocked) |
| Runtime target | `frontend/.env.development` (staging) · override with local `.env.local` |
| Hosted routing | root `vercel.json` — **frontend SPA only** (`frontend/dist`); API is staging via `VITE_API_URL` ([DEC-20261202-vercel-frontend-only](../../decisions/DEC-20261202-vercel-frontend-only.md)) |
| Scalable lists / graph | Assets use server `limit/offset/q`; Knowledge Graph loads one `asset_id` subgraph + lazy WebGL ([DEC-20261202-graph-assets-scalable-pagination](../../decisions/DEC-20261202-graph-assets-scalable-pagination.md)) |

## Routes

`/app` → `/app/assets`. Maintenance routes: `assets`, `asset-history/:uuid[#record_id]`, `records[?asset=<uuid>]`,
`diagnostics`, `review-queue`, `maintenance-ingest`, `graph`, `search`, `evaluation`, `settings`. `chat`, `decisions`, `ingest`, `alerts`
and unknown paths redirect to `/app/assets`.

Vercel hosts only the Vite build. SPA routes (`/login`, `/accept-invite`, `/app/*`) rewrite to `index.html`.
The browser calls `VITE_API_URL` (staging `https://dev1.corp.curatech.pk/halite-api/api`); there is no Python Function on Vercel.

## Contracts the UI relies on

- `GET /maintenance/assets/{id}/history` is keyed by the asset **UUID**; a tail number returns 404.
- Diagnose request `{asset_id (UUID), symptom_text}`; fields read: `ranked_checks[]` (`part_name`, `evidence_count`, `sources`,
  `evidence_record_ids`), `evidence[]`, `rare_cases[]`, `explanation`, `context_size`, `citation_validation`
  (`valid_ids`, `invalid_ids`, `all_valid`), `warnings`. Frozen field list: `docs/mid1/12_u4_u5_diagnostics_handoff.md`.
- Copilot turn carries optional asset/session IDs, a bounded message, and the
  current case state. The page defaults to fleet-wide chat and retains the
  one-shot UI under **Quick diagnose**.
- Review queue rows carry `classification_label`, `classification_rationale`, `confidence`, `candidates_considered`, `history_size`; coverage comes from `/maintenance/analysis/status`.
- Service Records consumes paginated `/maintenance/records`; Corrections consumes `/maintenance/corrections`.
- `GET /maintenance/records/{id}` still re-runs the conflict engine in dry-run mode (a model call) each time it is called, but the review screen no longer uses it: it reads `GET /maintenance/review-queue/{id}/proposal`, which returns the stored proposal.

## Behaviour rules (do not weaken)

| Rule | Where |
| --- | --- |
| Never substitute a made-up answer: 503 / 5xx / network / 404 / 422 / empty evidence each have their own message | `Diagnostics.jsx`, `utils/diagnostics.js` |
| "Citations verified" only when `all_valid` and no invalid IDs; wording says IDs exist, not that statements are supported | `Diagnostics.jsx` |
| Ranking is labelled as historical frequency, never a probability; decision-support notice on every result | `Diagnostics.jsx` |
| Missing model output is stated ("No written explanation returned"), not silently omitted | `Diagnostics.jsx` |
| Copilot `reply:null` is a visible model-unavailable state while deterministic ranking/evidence remain visible | `Diagnostics.jsx` |
| Copilot sessions use guarded `localStorage`; storage failure does not disable the page | `Diagnostics.jsx` |
| The unsaved active Copilot workspace uses a separate, versioned local-storage key with a seven-day maximum age. Route remount/refresh hydrates messages, case state, latest responses, aircraft, draft, selected evidence component, up to 50 recently inspected source records, and scroll intent without sending a Copilot turn. **New investigation** clears only this active snapshot; named saved sessions remain | `Diagnostics.jsx`, `utils/diagnosticWorkspace.js (removed 2026-11-24)` |
| Evidence links from Diagnostics carry explicit router state. Asset History shows **Back to investigation** only for that source and always routes explicitly to `/app/diagnostics`; direct/Assets entry retains **Back to Assets** without claiming an investigation exists | `Diagnostics.jsx`, `AssetHistory.jsx` |
| Live-ranking motion is driven only by successful-turn `ranked_checks` + `ranking_delta`; initial/session-restored/unchanged/error states do not animate, and reduced-motion disables movement | `Diagnostics.jsx` |
| A live-ranked component's inspector is keyed only by that check's `evidence_record_ids`; it shows the turn's grounded evidence immediately, may enrich it from the read-only asset-history endpoint, and resolves ID-only entries through the read-only paginated records list. It never uses `GET /maintenance/records/{id}` because that endpoint can invoke the conflict model. Dropped/ruled-out selections never retain stale evidence | `Diagnostics.jsx`, `components/DiagnosticEvidenceInspector.jsx (removed 2026-11-24)` |
| Case State is the sole structured presentation of model-extracted symptoms, observations, completed checks, and ruled-out components. The inspector shows only an observation count/reference; it does not repeat the facts. Original technician wording stays in the conversation. Symptoms and observations remain separate backend fields | `Diagnostics.jsx`, `components/DiagnosticEvidenceInspector.jsx (removed 2026-11-24)` |
| Live Ranking owns rank, heuristic score, and the single score disclaimer. The inspector uses a contextual `Evidence for …` heading without repeating rank or score | `Diagnostics.jsx`, `components/DiagnosticEvidenceInspector.jsx (removed 2026-11-24)` |
| Inspector evidence is grouped only when exact grounded aircraft identity, component, and condition agree. It previews three exact-ID/date reports, preserves every cited ID, distinguishes cited versus retrieved counts, and expands each original narrative individually. Same-aircraft, other-aircraft/fleet, and unavailable/unverified provenance use exact known identifiers—never substring matching | `components/DiagnosticEvidenceInspector.jsx (removed 2026-11-24)`, `utils/diagnosticEvidence.js (removed 2026-11-24)`, [DEC-20261025-evidence-provenance](../../decisions/DEC-20261025-evidence-provenance.md) |
| **Reflect, never hide or alter, what Umar/Usman's backends return.** Shown as sent: rank `score` (labelled "rank score", not a probability), `context_size.wall_clock_s`, every `evidence_record_ids` entry (expandable), the model's text even when no evidence exists (labelled unsupported), `confidence` / `jasc_code` / `source` on history, JASC on the records list, and the `/api/health` runtime flags + `git_sha` on Settings. A field the backend did not send is omitted, never shown as `false`/`No` | [DEC-20261016-frontend-reflects-backend-outputs](../../decisions/DEC-20261016-frontend-reflects-backend-outputs.md) |
| Review Accept/Reject change real data: the screen changes only after the server confirms; no bare-key shortcuts | [DEC-20261016-review-actions-server-confirmed](../../decisions/DEC-20261016-review-actions-server-confirmed.md) |
| Load failures are shown as failures, never as "empty" | `AssetHistory.jsx`, `ReviewQueue.jsx`, `ServiceRecords.jsx` |
| Unscored and API-flagged legacy placeholders never show a number; no-conflict shows comparison count; relation scores are labelled heuristic/not probability; superseded shows backend `corrected_by` only | `ConfidenceBar.jsx`, `AssetHistory.jsx`, `ServiceRecords.jsx` |
| Only backend-supplied values are displayed (no invented supersession reason, no "Invalid Date") | `AssetHistory.jsx`, `utils/format.js` |
| No UI control may wipe the graph (Settings reset removed) | `Settings.jsx` |
| Every account change in Team Access (role change, deactivate, reactivate, revoke invitation) asks first through `ConfirmDialog`; nothing is sent on cancel | `features/admin/TeamAccess.jsx`, `test/TeamAccessConfirm.test.jsx` |
| Review workbench (`/app/integrity/review`): j/k and arrows move only while focus is in the list and not in a field. Accept and reject are Alt+A (with a confirmation) and Alt+R (focuses the note), never bare keys. An item leaves only after the server confirms | `features/integrity/ReviewWorkbench.jsx`, [DEC-20261016-review-actions-server-confirmed](../../decisions/DEC-20261016-review-actions-server-confirmed.md) |
| Integrity dashboard numbers come only from `/api/integrity/*`. Benchmark counts are labelled as benchmark-year data and never mixed with live counts. The old score is called "hand-weighted score" | `features/integrity/IntegrityDashboard.jsx`, `features/integrity/dashboard/` |
| A nav badge's spoken label comes from its feature manifest (`badgeLabel(count)`); the shell's default is `<count> pending in <label>` | `components/Sidebar.jsx`, `src/app/README.md` |
| Ingest writes only after an explicit confirm; counts are the backend's own numbers; failures are inline, never `alert()` | `MaintenanceIngest.jsx`, `CsvUploader.jsx`, `IngestResult.jsx`, [DEC-20261017-ingest-csv-upload-ui](../../decisions/DEC-20261017-ingest-csv-upload-ui.md) |
| Graph shows only stored edges for one aircraft; counts are what is drawn; `SUPERSEDES` is styled apart; no invented edges | `Graph.jsx`, `features/graph/graphScope.js`, [DEC-20261017-graph-aircraft-focus](../../decisions/DEC-20261017-graph-aircraft-focus.md) |
| Header dark/light theme toggle appears across all screen headers (`PageHeader`, `Navbar`, `Login`, `AcceptInvite`, `QuickDiagnose`, `AssetHistory`); safely no-ops outside `ThemeProvider` | `components/ThemeToggle.jsx`, `components/ui/PageHeader.jsx`, `features/investigation/feedback.jsx` |
| Multi-item lists paginate via shared `<Pagination />` (`Assets`, `AssetHistory`, `EvidenceSearchPage`, `TeamAccess`, `EvaluationLabPage`) or server cursors/offsets (`ServiceRecords`, `ReviewWorkbench`, `InvestigationsPage`, `CorrectionsTab`) | `components/ui/Pagination.jsx` |
| Review sidebar badge uses `GET /api/maintenance/review-queue/count` when available and skips hidden-tab polling | `features/integrity/useReviewBadge.js`, `api/routes/maintenance.py` |

## Performance

- Assets: one `GET /maintenance/assets` (staging 0.99 s for 118 aircraft after the backend aggregation fix).
- Service Records: defaults to **All aircraft** and makes two page-initiated
  calls (asset options + first paginated record page), with no per-aircraft
  fan-out ([DEC-20261017-fleet-service-records](../../decisions/DEC-20261017-fleet-service-records.md)).
  The app shell adds one `review-queue` call for the sidebar badge on every page, then polls every 30 s.
- Diagnostics: fresh diagnoses and copilot turns call the model and can be slow;
  the UI sets no request timeout. Copilot state is bounded by backend list and
  message limits.

## Environment

`npm run dev` reads `frontend/.env.development` (shared staging). Put `VITE_HALITE_API_KEY=<team-key>` in gitignored
`frontend/.env.local` (and Vercel env vars for hosted builds) so `client.js` sends `Authorization: Bearer <key>` on `/api/*`.
For a local backend create `frontend/.env.local` with `VITE_API_URL=/api`, `VITE_PROXY_TARGET=http://localhost:8000`, and
(if running `docker compose up`, which sets `DEMO_MODE=false`) `VITE_HALITE_API_KEY=halite-local-dev-api-key`. `frontend/.env.local`
and `frontend/.env.*.local` are gitignored. Asset UUIDs differ between local Neo4j and staging, so
deep links containing a UUID are environment-specific.

## Tests

`npm test` (123 tests at 2026-10-17) and `npm run build`. Tests mock the API: they prove UI behaviour per response
shape, not live integration. There is no linter. Evidence and live checks: `docs/mid1/02_frontend_evidence.md`.

## Open / known

- D3B.2 audit: copilot fleet retrieval intentionally calls `similar_symptom_records(..., exclude_asset_id=asset_id)`, so other-aircraft evidence is expected ranking context rather than a frontend filter defect. The inspector labels it and does not filter or rerank it.
- D3B.2 audit: a crack can exist under `case_state.observations` while `case_state.symptoms` is empty because the model extraction contract keeps the arrays separate. The frontend renders both as returned and does not promote every observation to a symptom. Extraction-taxonomy changes, if wanted, are a backend follow-up.

- `npm audit --omit=dev`: 2 moderate react-router 6.x advisories remain; the fix is react-router 7 (breaking). See
  deferred scope.
- 2026-10-16 observation: on shared staging, fresh diagnose calls returned an empty `explanation`, empty `evidence` and
  empty citation lists (3 of 3 symptoms) while the ranking was present; the same merged code run locally returned a full
  explanation for 1 of 2. **Settings now shows staging's pinned model as `openai/gpt-oss-20b`; the local stack uses
  `openai/gpt-oss-120b`**, a likely (unconfirmed) cause. Needs staging logs / `GROQ_MODEL` on the VM. The UI shows the notice above.

## Prepared investigation/home feature packages

Usman's server-backed feature packages and manifests now exist under
`src/features/investigation/` and `src/features/home/`. The independent preview and
feature tests verify their behavior. The existing App still mounts the old
Diagnostics page until the separately authorized registration handoff is applied.
See [investigation_frontend.md](investigation_frontend.md) and
`docs/work/usman/FRONTEND_INTEGRATION.md`; no completed production migration is
claimed by the feature-package evidence alone.

### Authorized integration review branch

`codex/usman-ui-integration` applies the minimal feature registry, App/Sidebar
registration, home defaults and AuthContext legacy-key clearing, following the
user's explicit preparation authorization. Shahmeer review remains pending.
256 tests and a real BrowserRouter/API/PostgreSQL/Neo4j browser flow passed,
including global logout/deep-link/account isolation. See
`256` tests -> updated to `359` Vitest tests (`44` files) after Light Mode & full-app QA fixes (`DEC-20261208`).

## Light Mode & Showcase QA Extension (2026-12-08)

- **Theme architecture (`frontend/src/index.css`, `frontend/tailwind.config.js`):** Theme color tokens use space-separated RGB CSS variables (`rgb(var(--...) / <alpha-value>)`) so Tailwind opacity modifiers (`bg-surface/60`, `bg-page/40`) work in both themes. Dark Mode (`html.dark`) retains its OLED palette; Light Mode uses an Aviation Blueprint & Warm Alabaster palette with `.halite-tint-{orange,sky,emerald,violet}` cards and high-contrast slate/burnt-orange inks.
- **Showcase presets (`frontend/src/features/investigation/scenarios.js`):** Curated real FAA SDR presets (`813SK`, `508AE`, `860NW`) launch Instant Graph Mode (`skip_llm: true`) investigations, Quick Diagnose checks, Evidence Search queries, Evaluation Lab Case Replay presets, and 3D Graph guided views without fabricating mock data.
- **UI/UX fixes:** `Sidebar.jsx` passes `exact={hasChildNav}` so `/app/integrity/insights` / `review` / `open-cases` do not double-highlight `Integrity`; `DashboardWidgets.jsx` starts `.halite-dash-rise` at `0.92` opacity over `180 ms` and adds `B7-lite` / `B7 (v2)` benchmark bars + ATA table details; scroll locks removed across `IntegrityDashboard`, `FleetInsights`, `OpenCases`, `Assets`, `ServiceRecords`, and `ReviewWorkbench`.
