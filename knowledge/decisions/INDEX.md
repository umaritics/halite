---
id: decisions-index
title: Architecture / process decisions
status: active
owners: [all]
updated: 2026-11-20
---

# Decisions index

Newest first. Status: `accepted` | `proposed` | `superseded`.

| ID | Title | Status | Owners |
| --- | --- | --- | --- |
| [DEC-20261214-fyp2-master-plan](DEC-20261214-fyp2-master-plan.md) | FYP-II master plan in three stage folders, VM compute steward, declared participants for human studies, recorded extensions | proposed | Umar, Usman, Shahmeer |
| [DEC-20261208-light-mode-scenarios-qa](DEC-20261208-light-mode-scenarios-qa.md) | Rich Aviation-Blueprint Light Mode, Instant Graph Mode (`skip_llm`), Real Showcase Presets, and Full-App Browser QA | accepted | Umar, Shahmeer, Usman |
| [DEC-20261207-retrieval-v2-symptom-part](DEC-20261207-retrieval-v2-symptom-part.md) | Retrieval v2 (`hybrid_v2` / `B7`): full-prefix BM25, abbreviation expansion, part canon, cross-encoder rerank, and association prior | proposed | Umar |
| [DEC-20261205-usman-v3-completion](DEC-20261205-usman-v3-completion.md) | Finalize V3 (Usman) grounding calibration audit, validity links, expanded CI coverage, and Form 10/13 docs | accepted | Usman |
| [DEC-20261205-umar-v1-completion](DEC-20261205-umar-v1-completion.md) | Complete remaining V1 (Umar) FYP-I Final retrieval, evaluation, and replay items | accepted | Umar |
| [DEC-20261203-investigation-performance-caching](DEC-20261203-investigation-performance-caching.md) | Investigation frontend code splitting, SWR memory caching, and backend payload/query optimizations | accepted | Usman |
| [DEC-20261202-graph-assets-scalable-pagination](DEC-20261202-graph-assets-scalable-pagination.md) | Property projections, paginated assets, and aircraft-scoped graph overview | accepted | Umar, Shahmeer |
| [DEC-20261202-role-home-pagination-perf](DEC-20261202-role-home-pagination-perf.md) | Role-based home dashboard, multi-item pagination, unified form/dropdown styling, and graph summary/badge speedup | accepted | Umar, Shahmeer, Usman |
| [DEC-20261202-vercel-frontend-only](DEC-20261202-vercel-frontend-only.md) | Host only the Vite SPA on Vercel; API stays on staging VM (cuts Functions Storage) | accepted | Umar, Shahmeer |
| [DEC-20261202-wp-u6-evaluation-search-ui](DEC-20261202-wp-u6-evaluation-search-ui.md) | WP-U6 Evaluation Lab, Evidence Search, Graph taxonomy toggle, and global header theme toggle | accepted | Umar |
| [DEC-20261202-integrity-calibration](DEC-20261202-integrity-calibration.md) | Fitted confidence, risk-bounded policy, dry-run re-triage (code; not wired to the engine; candidate_rank left out as a proposal) | proposed | Shahmeer |
| [DEC-20261203-integrity-protocol-2025](DEC-20261203-integrity-protocol-2025.md) | Pre-registered 2025 held-out test: frozen masking, prompt, confidence and operating points; blind label audit; enforced by integrity.heldout | accepted | Shahmeer |
| [DEC-20261204-integrity-december-decisions](DEC-20261204-integrity-december-decisions.md) | Calibrated policy in the engine behind INTEGRITY_POLICY (off by default); tested model kept; screen and vote-split rules kept, label rule dropped on 2024 evidence; staging re-triage by Umar; no human reviewer study | accepted | Shahmeer |
| [DEC-20261201-retrieval-latency-mid-heuristic](DEC-20261201-retrieval-latency-mid-heuristic.md) | Offline mid_heuristic p95 276 ms (≤500 ms NFR) | accepted | Umar |
| [DEC-20261201-b6-fit-collapses-to-bm25](DEC-20261201-b6-fit-collapses-to-bm25.md) | B6 2024 fit → pure BM25; keep B5 RRF as best hybrid on 2025 | accepted | Umar |
| [DEC-20261124-integrity-masked-benchmark](DEC-20261124-integrity-masked-benchmark.md) | Citation-masked benchmark (M1 and M2 built, 2025 locked); stage 1 on 2023 and 2024; stage 2 on 2024 (phi4-mini, v1): the no-model rule beats the model | partly accepted / proposals pending | Shahmeer |
| [DEC-20261124-integrity-foundation](DEC-20261124-integrity-foundation.md) | Record Integrity foundation: rule-linked citations, link-based validity, one writer | accepted | Shahmeer |
| [DEC-20261124-frontend-shell](DEC-20261124-frontend-shell.md) | Frontend shell renders from feature manifests on a shared UI kit | accepted | Shahmeer |
| [DEC-20261122-bounded-runtime-prose](DEC-20261122-bounded-runtime-prose.md) | Bound CPU explanation requests while preserving complete saved evidence | prepared / hosted and live acceptance pending | Usman |
| [DEC-20261122-public-site-acceptance](DEC-20261122-public-site-acceptance.md) | Hosted public reads plus separately labelled own-session lifecycle | public reads and API lifecycle verified / live prose timed out | Usman |
| [DEC-20261122-private-staging-reference](DEC-20261122-private-staging-reference.md) | Private hosted phi4-mini reference and no-evidence measurement | six deadline failures retained / separate longer run prepared | Usman |
| [DEC-20261122-offline-grounding-judge](DEC-20261122-offline-grounding-judge.md) | Exact-source offline L4 instrument and independent human comparison | implemented / hosted verified; measurements pending | Usman |
| [DEC-20261121-final-research-publication](DEC-20261121-final-research-publication.md) | Frozen test display and exact accepted joint-selection marker | implemented / verified; owner review pending | Usman, Shahmeer |
| [DEC-20261121-held-out-procedure](DEC-20261121-held-out-procedure.md) | Receipt-backed fixed 2025 evaluation and exact-head access gate | implemented / evaluation verified | Usman |
| [DEC-20261121-frozen-research-point](DEC-20261121-frozen-research-point.md) | User-selected .80/.50 point and pre-test chronology/provenance gate | accepted / verified | Usman |
| [DEC-20261121-question-conditioned-selection](DEC-20261121-question-conditioned-selection.md) | Combined stopping rule on frozen 2024 question prefixes | implemented / verified; choice accepted | Usman |
| [DEC-20261121-research-tool-verification](DEC-20261121-research-tool-verification.md) | Verify provenance/isolation tooling and enforce exact 80% coverage | implemented / verified | Usman |
| [DEC-20261121-legacy-retirement](DEC-20261121-legacy-retirement.md) | Retire software APIs and startup seeds; preserve maintenance and graph safety | implemented / verified; owner review pending | Usman, Shahmeer |
| [DEC-20261121-dependency-cleanup](DEC-20261121-dependency-cleanup.md) | Remove unused roots; preserve the verified CSV dependency stack | implemented / verified | Usman |
| [DEC-20261121-saved-source-word-spans](DEC-20261121-saved-source-word-spans.md) | Frozen UTF-16 source-word locations without new support judgments | implemented / verified | Usman |
| [DEC-20261120-research-publication](DEC-20261120-research-publication.md) | Checksum-pinned read-only selection publication | implemented / charts verified | Usman |
| [DEC-20261120-portable-model-comparison](DEC-20261120-portable-model-comparison.md) | Fixed real prompts, portable measured comparison and explicit M4 provenance | implemented / measurements pending | Usman |
| [DEC-20261120-grounding-human-calibration](DEC-20261120-grounding-human-calibration.md) | Saved audits, explicit calibration and blinded independent human review | implemented / calibration pending | Usman |
| [DEC-20261120-responsive-shell-review](DEC-20261120-responsive-shell-review.md) | User-authorized responsive App/Sidebar preparation with measured phone usability | proposed / review pending | Usman, Shahmeer |
| [DEC-20261120-managed-question-snapshots](DEC-20261120-managed-question-snapshots.md) | Saved question IDs, graph/model-independent answers and explicit activation | implemented / selection pending | Usman |
| [DEC-20261120-decision-core-protocol](DEC-20261120-decision-core-protocol.md) | Uncalibrated runtime beliefs and temporally isolated selection | accepted | Usman |
| [DEC-20261120-investigation-ui-handoff](DEC-20261120-investigation-ui-handoff.md) | Independent investigation UI and separately reviewed shared registration | proposed | Usman, Shahmeer |
| [DEC-20261120-durable-investigations](DEC-20261120-durable-investigations.md) | User-owned atomic session turns, replay and opt-in degraded diagnosis | accepted | Usman |
| [DEC-20261120-backend-foundation](DEC-20261120-backend-foundation.md) | Compatible vertical backend packages and explicit model JSON mode | accepted | Usman |
| [DEC-20261120-vertical-ownership](DEC-20261120-vertical-ownership.md) | Ownership moves from layers to three full-stack verticals | accepted | Umar, Usman, Shahmeer |
| [DEC-20261120-retrieval-b0-and-benchmark-protocol](DEC-20261120-retrieval-b0-and-benchmark-protocol.md) | Freeze retrieval B0 + adopt benchmark protocol (B1 bug fixes) | accepted | Umar |
| [DEC-20261116-staging-corpus-analysis-complete](DEC-20261116-staging-corpus-analysis-complete.md) | Staging full-corpus conflict analysis complete (0 unscored) | accepted | Umar, Usman |
| [DEC-20261115-local-ollama-staging](DEC-20261115-local-ollama-staging.md) | Private Ollama on staging for unbounded conflict classification | accepted | Umar, Usman |
| [DEC-20261114-workspace-auth-rbac-postgresql](DEC-20261114-workspace-auth-rbac-postgresql.md) | M01 Workspace Authentication, Invite-Only Onboarding, RBAC, and PostgreSQL Audit Trail | accepted | Umar, Usman, Shahmeer |
| [DEC-20261114-public-api-security-hardening](DEC-20261114-public-api-security-hardening.md) | Global API key authentication, fail-closed startup, Gitea retirement, and container sandboxing | accepted | Umar, Usman, Shahmeer |
| [DEC-20261025-evidence-provenance](DEC-20261025-evidence-provenance.md) | Consolidate diagnostic evidence without altering retrieval semantics | accepted | Umar, Shahmeer |
| [DEC-20261017-analysis-cost-cascade](DEC-20261017-analysis-cost-cascade.md) | Pre-register the opt-in conflict-analysis cost cascade | accepted | Umar, Usman, Shahmeer |
| [DEC-20261017-conflict-analysis-state](DEC-20261017-conflict-analysis-state.md) | Persist honest conflict-analysis state separately from confidence | accepted | Umar, Usman, Shahmeer |
| [DEC-20261017-fleet-service-records](DEC-20261017-fleet-service-records.md) | Fleet-wide paginated Service Records and corrections | accepted | Umar, Usman, Shahmeer |
| [DEC-20261017-graph-aircraft-focus](DEC-20261017-graph-aircraft-focus.md) | Knowledge Graph shows one aircraft's stored subgraph with truthful counts | accepted | Shahmeer |
| [DEC-20261018-protect-graph-reset](DEC-20261018-protect-graph-reset.md) | Graph reset needs the operations token (and a typed confirmation for Neo4j) | accepted | Usman, Umar, Shahmeer |
| [DEC-20261017-ingest-csv-upload-ui](DEC-20261017-ingest-csv-upload-ui.md) | Ingest page uploads a CSV via the existing upload route; honest counts, inline errors | accepted | Shahmeer |
| [DEC-20261017-diagnostic-copilot-scope](DEC-20261017-diagnostic-copilot-scope.md) | Diagnostic copilot cross-owner scope waiver | accepted | Umar, Shahmeer, Usman |
| [DEC-20261016-main-only-staging-release](DEC-20261016-main-only-staging-release.md) | Main-only, CI-gated staging releases | accepted | Umar, Usman |
| [DEC-20261016-frontend-reflects-backend-outputs](DEC-20261016-frontend-reflects-backend-outputs.md) | Frontend only adds to, never hides or alters, backend outputs | accepted | Shahmeer |
| [DEC-20261016-service-records-per-aircraft](DEC-20261016-service-records-per-aircraft.md) | Service Records loads one aircraft at a time | superseded | Shahmeer |
| [DEC-20261016-review-actions-server-confirmed](DEC-20261016-review-actions-server-confirmed.md) | Review Accept/Reject wait for the server; no bare-key shortcuts | accepted | Shahmeer |
| [DEC-20261016-frontend-maintenance-only](DEC-20261016-frontend-maintenance-only.md) | Frontend is maintenance-only; legacy software UI unreachable | accepted | Shahmeer |
| [DEC-20261016-shared-staging-cd](DEC-20261016-shared-staging-cd.md) | Centralized staging API + Actions CD | accepted | Umar, Usman |
| [DEC-20261016-knowledge-rename](DEC-20261016-knowledge-rename.md) | Move bank to top-level `knowledge/` | accepted | Umar |
| [DEC-20261016-context-bank](DEC-20261016-context-bank.md) | Adopt knowledge bank + agent protocol | accepted | all |
| [DEC-20261016-branch-from-usman](DEC-20261016-branch-from-usman.md) | Umar Mid-I branch from `usman` | accepted | Umar |
| [DEC-20261016-usman-baseline](DEC-20261016-usman-baseline.md) | Accept Usman Mid-I baseline with open blockers | accepted | Umar (audit) |
| [DEC-20261016-docs-obsolete](DEC-20261016-docs-obsolete.md) | Move software/pitch docs to `docs/obsolete/` | accepted | Umar |
| [DEC-20261016-ci-branch-trigger](DEC-20261016-ci-branch-trigger.md) | CI push includes graph-diagnostics branch | accepted | Umar, Usman |
| [DEC-20261120-question-selection-protocol](DEC-20261120-question-selection-protocol.md) | Official codes, temporal likelihoods, three controls and authorized shared-field review preparation | offline implemented / integration review pending | Usman, Shahmeer |

## Template for new decisions

Create `DEC-YYYYMMDD-short-slug.md` with: Status, Context, Decision, Consequences, Owners, Date. Add a row here.
