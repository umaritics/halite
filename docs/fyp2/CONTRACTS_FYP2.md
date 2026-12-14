# Halite shared contracts, FYP-II additions

| Version | Date | Author | Status |
| --- | --- | --- | --- |
| 1.0 | 14 Dec 2026 | Team Halite (drafted with agent assistance) | Proposed |

Read this file at the start of every coding session, after `docs/plan/CONTRACTS.md`. That file still holds: the six
rules (additive only, own names, register once, keep response fields, staging changes only by deploy, 2025 is the
test year), the evaluation discipline and the language-model rules. This file adds what FYP-II needs. Where the two
disagree, this file wins; where this file and the running code disagree, stop and tell your human.

---

## 1. Ownership of new areas

An agent edits only files owned by its human. Anything else needs a pull request reviewed by the owner.

| Path (new or newly owned) | Owner | Note |
| --- | --- | --- |
| `backend/tenancy/`, `backend/db/models/identity.py`, `api/security.py`, `services/auth_service.py`, `api/routes/auth.py`, `api/routes/admin.py` | Shahmeer | Identity passes from Umar to Shahmeer on 1 January 2027, as `docs/plan/CONTRACTS.md` section 2 planned. Umar keeps bug-fix rights until then |
| `backend/analytics/`, `api/routes/analytics.py`, `frontend/src/features/reliability/` | Shahmeer | M08 reliability analytics |
| `frontend/src/features/admin/` (audit log, org settings, data export) | Shahmeer | M09 governance pages |
| `backend/graph/migrations/002_tenancy_org_scope.py` | Shahmeer writes, Umar runs on staging | Run only after a backup, with `--dry-run` counts first |
| `backend/academy/`, `api/routes/academy.py`, `backend/db/models/academy.py`, `frontend/src/features/academy/` | Usman | M07 Technician Academy |
| `backend/alembic/`, `backend/alembic.ini` | Usman | PostgreSQL migrations (section 7) |
| `tests/security/`, `.github/workflows/security.yml` | Usman | Security tests in CI. Shahmeer reviews every tenancy test |
| `docs/fyp2/HUMAN_STUDIES.md`, `docs/fyp2/studies/` | Usman | Protocols, instruments, anonymised results. Raw participant data never enters git |
| `backend/api/routes/ops.py`, `frontend/src/features/status/` | Umar | System status, versions, load and isolation results |
| `deploy/` (profiles, sovereign bundle), `scripts/load/`, `scripts/vm/`, `docs/compute/` | Umar | Deployment profiles, load tests, the compute queue and receipts |
| `frontend/src/features/replay/` or the time machine inside `features/evaluation/` | Umar | His choice; record it in the work package |
| `docs/fyp2/02-mid/report/`, `docs/fyp2/03-final/report/` (LaTeX) | Shahmeer collates; each owner writes their chapters | Same FAST template as `docs/fyp1-final/latex/` |

Everything owned in FYP-I stays with its FYP-I owner.

## 2. The preparation window (winter break, before Week 1)

Only these pull requests touch shared files. Until they merge, everyone else works in new files only.

| Pull request | Owner | Contents | Done when |
| --- | --- | --- | --- |
| Backend preparation II (`US-E1`) | Usman | Alembic baseline of the current schema; empty, registered route files `academy.py`, `analytics.py`, `admin.py` in `api/router.py`, each with `GET /<prefix>/summary`; config blocks `# --- ACADEMY_ ---`, `# --- ANALYTICS_ ---`, `# --- TENANCY_ ---`, `# --- DEPLOY_ ---` in `config.py` and `.env.example`; security CI job skeleton | CI green; `alembic upgrade head` on an empty database creates exactly the current tables; no route changes behaviour |
| Tenancy plumbing (`SH-E2`, part 1) | Shahmeer | `OrgContext` dependency, `org_memberships` table, `GraphRepository.for_org()` with the flag off, the migration script with `--dry-run` | Every existing test passes with `TENANCY_ENFORCED=false` |
| Design system v2 (`SH-E1`) | Shahmeer | Tokens, type, kit additions, gallery, visual baseline (see `FRONTEND_STANDARDS.md`) | Gallery screenshots in both themes at four widths; existing tests green |
| Data and compute foundation (`UM-E1`, `UM-E5`) | Umar | Compute queue and receipts live, Aura capacity measured, backup automation | First receipt committed; capacity numbers in `UM-E5` |

New frontend features need no shared edit: `src/app/registry.js` collects every `features/*/manifest.jsx`.

## 3. Tenancy (owner: Shahmeer)

### 3.1 Model

- **PostgreSQL.** `organizations` exists. Add `org_memberships(user_id, org_id, role, created_at)`, unique on
  `(user_id, org_id)`. `users.organization_id` stays as the home organisation (FR-02 asks for "one or more").
- **Graph.** `Asset`, `ServiceRecord` and `FaultCase` carry `org_id`. `Part`, `System` and `AircraftModel` are shared
  reference taxonomy without `org_id`; counts over them are always computed through scoped records.
- **Retrieval indexes** held in memory carry an `org_id` array beside `record_id`, so a scope mask applies before top-k.
- **Sessions, academy and integrity tables** carry `org_id` and filter by it.

### 3.2 How code reads it

```python
# api/deps.py (shared, added in the tenancy plumbing PR)
@dataclass(frozen=True)
class OrgContext:
    org_id: str
    role: str                    # technician | supervisor | instructor | admin | viewer
    is_platform_admin: bool = False

def current_org(...) -> OrgContext: ...
```

```python
repo = graph_repo.for_org(ctx.org_id)       # every Asset / ServiceRecord read goes through this
repo.list_asset_history_recent(asset_id)    # same method names as today, now scoped
```

- With `TENANCY_ENFORCED=true`, an unscoped read of `Asset` or `ServiceRecord` raises `TenancyError`. Offline
  evaluation and corpus scripts pass `research_mode=True` explicitly; the API never does.
- A multi-organisation user chooses the active organisation with the header `X-Halite-Org`. The server validates
  it against `org_memberships` on every request. A platform admin may switch to any organisation; every switch is
  written to `audit_events`.
- **A cross-tenant request returns 404, never 403**, so the existence of another operator's record does not leak.
- Every Cypher query that matches `Asset` or `ServiceRecord` includes `org_id = $org_id` as a parameter. String
  concatenation into Cypher is forbidden everywhere.

### 3.3 Seeding operator workspaces

The first letters of `OperatorControlNumber` identify the operator. Staging seeds one organisation per operator
prefix, displayed as "Operator A", "Operator B" and so on. The mapping lives in
`backend/data/tenancy/operator_orgs.json` (code to display name only, no FAA text). The UI notes that the data is
public FAA Service Difficulty Report data and implies no affiliation with any airline.

### 3.4 The isolation contract

`tests/security/test_tenant_isolation.py` walks every route registered on the FastAPI app, creates two
organisations with data, and asserts that a user of one cannot read, list, search, export or modify the other's
data through any route. Public routes are listed in an explicit allowlist with a reason each. **A new route is
covered automatically; adding it to the allowlist needs Shahmeer's review.** NFR-05 is met when this suite reports
zero cross-tenant reads and its route count equals the app's route count minus the allowlist.

## 4. Technician Academy (owner: Usman)

### 4.1 Case

A training case is built from evidence that already exists. Sources, in order of preference: closed investigation
sessions with a recorded outcome (V3), FAA correction pairs where the correction names a part (V1 corpus files), and
fault cases with a closing report (V2). A case holds:

```json
{
  "case_id": "ac_2025_AALA2025...",
  "source": "correction_pair",
  "org_id": "…",
  "asset": {"tail": "813SK", "model": "…"},
  "presenting_text": "the original narrative with the finding removed",
  "coded_fields": {"stage_of_operation": "…", "how_discovered": "…"},
  "evidence_pool_as_of": "2025-03-02T10:24:57-05:00",
  "answer": {"part_canonical": "ELEC CONNECTOR", "jasc_code": "3397"},
  "difficulty": "guided | assessment",
  "split": "practice | heldout"
}
```

- `presenting_text` comes from `common/faa_text.split_symptom_and_finding`. The finding never appears in it.
- The evidence pool obeys the evaluation leakage rule: only records submitted before the case's original report,
  and never the case's own correction chain.
- `split = heldout` cases are reserved for the RQ5 pre- and post-tests and are never shown in practice mode.
- Generated wording that the source record does not support is labelled synthetic (proposal 5.8.4).

### 4.2 Routes and tables

Routes under `/api/academy/`: `cases`, `attempts`, `attempts/{id}/steps`, `attempts/{id}/submit`, `me/history`,
`cohort` (instructor only, aggregated), `summary`. Tables: `academy_cases`, `training_attempts`, `training_steps`.
Learner results are visible to the learner and to instructors of the same organisation, in aggregate for cohorts.
There is no leaderboard and no per-person ranking (proposal 3.9.1: training analytics are not surveillance).

## 5. Interfaces other verticals read

| Interface | Owner | Read by | Contract |
| --- | --- | --- | --- |
| Validity of a report | Shahmeer | All | Unchanged (`docs/plan/CONTRACTS.md` 4.1), now scoped by organisation |
| `rank(..., as_of, mode)` | Umar | Usman (sessions, Academy) | Unchanged shape; adds `org_id` scoping and keeps `ranker_version` |
| Ranking dumps for belief re-fit | Umar | Usman | Files under `backend/data/processed/rankings/<ranker_version>/<split>.jsonl.gz` with `pair_id`, ranked parts, scores, evidence IDs; produced on the VM (`UM-E4`) |
| Replay snapshots | Umar | Lab, Academy case review | `GET /api/retrieval/replay?pair_id=&as_of=` returns the ranking at that knowledge time with `ranker_version` |
| Reliability series | Shahmeer | Home, status | `GET /api/analytics/reliability/*` returns `{series, n, window, basis, descriptive: true}` |
| Closed sessions with outcome | Usman | Shahmeer (cases), Academy | Unchanged (`GET /api/sessions?status=closed&has_outcome=true`), scoped |
| Status and versions | Umar | All, admin only | `GET /api/ops/status`: git SHA, release tag, deployment profile, external calls, ranker, integrity model, belief parameters and prompt versions, corpus fingerprint, last load test, last isolation run, last backup |
| Summary widgets | Each | Home | `/api/academy/summary` and `/api/analytics/summary` join the three FYP-I summary endpoints with the same shape |

`/api/health` keeps every existing field and adds `deployment_profile` and `external_calls` (`none` or the list of
providers configured).

## 6. Deployment profiles (owners: Umar for compose and status, Usman for the model adapter)

`DEPLOY_PROFILE` is one of `staging`, `production`, `sovereign`, `guest`.

| Profile | Rules enforced in code |
| --- | --- |
| `staging` | Today's behaviour |
| `production` | Same as staging with pinned versions; served only from a release tag; nightly backup on |
| `sovereign` | At startup the adapter refuses any model base URL that is not local, and Gemini and Groq stay unconfigured even if keys exist. `external_calls` reports `none`. A CI test starts the API in this profile on a network with no egress and checks that ranking, evidence, questions and a local-model or templated explanation still return |
| `guest` | Only the `viewer` role exists; every write route returns 403; requests are rate-limited per client; model calls are quota-guarded and fall back to the templated explanation; the guest workspace resets nightly from a fixed seed |

## 7. PostgreSQL migrations

FYP-I had no migration tool, so existing tables could not change. In FYP-II, Usman adopts Alembic in `US-E1`, after
approving the dependency. Rules after the baseline:

1. Every schema change is an Alembic revision with a working downgrade.
2. Additive only: new tables, new nullable columns, new indexes. Renames and drops need all three owners.
3. A revision is tested on a copy of staging's database before deploy, and Umar takes a `pg_dump` first.
4. `create_all` stays only for the test database fixtures.

## 8. Dependencies

No agent adds a dependency without its owner's written approval in the pull request. Usman owns
`backend/requirements.txt`; Shahmeer owns `frontend/package.json`. CI rejects backend imports not in the
requirements file, lazy imports included.

Candidates expected in FYP-II (each still needs the owner's yes):

| Candidate | Where | Why | Notes |
| --- | --- | --- | --- |
| `alembic` | Backend | PostgreSQL migrations | Section 7 |
| `pypdf`, `python-docx` | Backend | PDF and DOCX intake (FR-09) | Both were removed as unused in FYP-I; re-add only with the intake code |
| `pip-audit`, `gitleaks` | CI only | Dependency and secret scanning | Not in the API image |
| `k6` | Umar's load client, outside the repo's dependency files | Load testing | A binary; scripts live in `scripts/load/` |
| `axe-core` (or `@axe-core/playwright`) | Frontend dev only | Accessibility checks in tests | |
| Self-hosted font files (OFL) | `frontend/public/fonts/` | The type system in `FRONTEND_STANDARDS.md` | No font CDN: the sovereign profile has no internet |

Never approved: `torch` in the API image, a second chart library, a component framework (MUI, Ant, Chakra and the
like), a global state library, or any package that phones home.

## 9. Flags and cutovers

A flag changes on staging only through a deploy from `main`, with a decision file and a health or status field that
shows its value. Rolling back means flipping it back through the same path.

| Flag | Default today | Target | Who flips | Precondition | Work package |
| --- | --- | --- | --- | --- | --- |
| `INTEGRITY_POLICY` | `handweighted` | `calibrated` | Shahmeer (Umar runs the re-triage) | Fresh dry-run receipt; queue numbers before and after recorded | `SH-E3` |
| `SESSION_QUESTIONS_ENABLED` | `false` | `true` | Usman | Beliefs re-fitted for `hybrid_v2-v1` and tested on 2025 once | `US-E3` |
| `SESSION_GROUNDING_FILE` | empty | the signed calibration file | Usman | Human spot-check (`OPEN-003`) complete | `US-E2` |
| `TENANCY_ENFORCED` | not present | `true` | Shahmeer (Umar runs the migration) | Migration dry-run counts match; isolation suite green; every vertical's contract tests green with the flag on | `SH-E2` |
| `ACADEMY_ENABLED` | not present | `true` | Usman | Case bank built and leakage test green | `US-E4` |
| `DEPLOY_PROFILE` | not present | `staging` on the VM | Umar | Profiles implemented with their tests | `UM-M3` |
| `RETRIEVAL_MODE` | `hybrid_v2` | unchanged unless `UM-E3` wins on 2025 | Umar | Pre-registered comparison | `UM-E3` |

## 10. Evaluation discipline, additions

- **New method versions this semester:** B7 with the full-corpus dense signal (V1), integrity with top-3 candidates
  and the location guard (V2), beliefs re-fitted for `hybrid_v2-v1` (V3). Each is pre-registered on 2024 in a
  decision file before its single 2025 run, and the earlier version's numbers stay published beside it.
- **Human-study data** follows `HUMAN_STUDIES.md`: consent first, pseudonymous IDs, raw recordings and forms outside
  git, only aggregate or anonymised tables committed.
- **Compute receipts** (`COMPUTE_RUNBOOK.md` section 4) accompany every number produced on the VM.

## 11. Names

| Thing | Umar | Shahmeer | Usman |
| --- | --- | --- | --- |
| Route prefixes added | `/api/ops/status`, `/api/retrieval/replay` | `/api/analytics/`, `/api/admin/` | `/api/academy/` |
| Settings prefixes added | `DEPLOY_` | `TENANCY_`, `ANALYTICS_` | `ACADEMY_` |
| PostgreSQL tables added | none (receipts are files) | `org_memberships` | `academy_cases`, `training_attempts`, `training_steps` |
| Graph properties added | none | `org_id` on `Asset`, `ServiceRecord`, `FaultCase` | none |
| Frontend folders added | `features/status/`, optional `features/replay/` | `features/reliability/` | `features/academy/` |
| Roles added | none | `viewer` (guest), platform admin flag | `instructor` |
