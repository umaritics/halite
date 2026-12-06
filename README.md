<div align="center">
  <img src="frontend/public/halite-logo.png" alt="Halite emblem" width="150" />

  # HALITE

  ### AI-Powered Maintenance Diagnostics and Asset Intelligence

  **Turning fragmented maintenance history into traceable, correction-aware diagnostic evidence.**

  [![CI](https://github.com/umaritics/halite/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/umaritics/halite/actions/workflows/ci.yml?query=branch%3Amain)
  ![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
  ![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?logo=fastapi&logoColor=white)
  ![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=111827)
  ![Neo4j](https://img.shields.io/badge/Neo4j-5.20-4581C3?logo=neo4j&logoColor=white)
  ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?logo=postgresql&logoColor=white)
  ![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

  [Quick start](#quick-start) · [Three verticals](#three-vertical-architecture) · [API](#api-surface) · [Verification](#verification-and-current-status) · [Documentation](#documentation)
</div>

---

## What is Halite?

Halite is a maintenance diagnostic decision-support platform for aviation Service Difficulty Reports (FAA SDRs). It anchors maintenance records around physical aircraft, enforces submission-time causal ordering, detects announced and unannounced record corrections with calibrated risk bounds, and runs multi-turn diagnostic investigations that answer, ask clarifying questions by expected information gain (EIG), or abstain when evidence is insufficient.

Halite is **decision support**, not an airworthiness authority. It does not approve repairs, certify aircraft, authorize maintenance release, or replace licensed inspectors. Approved maintenance documentation and qualified personnel remain authoritative.

## Three-Vertical Architecture

Halite is organized around three interdependent verticals on a shared Neo4j + PostgreSQL platform (`FYP-I Final`, December 2026):

1. **V1 — Retrieval & Ranking (`backend/retrieval/`, `backend/evaluation/`) · Muhammad Umar (`23I-0782`):**
   - Temporal leakage-free corpus builder across 2023–2025 FAA SDR files (~196k reports, 981 correction pairs).
   - Hybrid Reciprocal Rank Fusion (`B5`: BM25 + `BAAI/bge-small-en-v1.5` FastEmbed ONNX) with Neo4j `Part` / `System` / `AircraftModel` taxonomy nodes (`20.6%` Top-1 / `40.4%` Top-5 on held-out 2025 Suite B, `n=141`; `p95 = 276.17 ms`).
   - Evidence Search (`/app/search`), Knowledge Graph (`/app/graph`), and Evaluation Lab (`/app/evaluation`) with Case Replay.
2. **V2 — Record Integrity (`backend/integrity/`, `frontend/src/features/{integrity,intake,assets}/`) · Shahmeer Atif (`23I-0711`):**
   - Exact citation parser (**Rule R1**) for announced `SUPPLEMENTAL REPORT FOR` links, plus immutable `SUPERSEDES` / `NOT_SUPERSEDES` human review decisions.
   - Citation-masked (**M2**) evaluation on held-out 2025 (`n=520`): zero-LLM deterministic text rule (`96.6%` P / `91.7%` R / `1.4%` false-link rate) vs. `phi4-mini` 3.8B (`62.9%` P / `80.9%` R); L2 logistic calibration (`4.6%` ECE vs. `33.5%` legacy hand-weighted score) behind `INTEGRITY_POLICY=calibrated|handweighted`.
   - Integrity Dashboard (`/app/integrity`), Paginated Review Workbench (`/app/integrity/review`), Fleet Insights (`/app/integrity/insights`), Open Cases (`/app/integrity/cases`), Free-Text/`.txt` Intake (`/app/maintenance-ingest`), and Aircraft Registration (`/app/assets`).
3. **V3 — Investigation Sessions (`backend/investigation/`, `frontend/src/features/{investigation,home}/`) · Muhammad Usman Al Haq (`23I-0585`):**
   - Server-persisted PostgreSQL investigations (`/app/investigations`), temperature-scaled softmax beliefs with an explicit `other` bucket, and Answer/Ask/Abstain policy (`tau_answer=0.80`, `g_min=0.50` bits) cutting Top-3 misses from `74.52%` to `1.27%` on held-out 2025 (`n=157`).
   - Expected Information Gain (EIG) clarifying questions (`+8.92 pp` over random at budget 2), sentence-level citation grounding with UTF-16 source-word hover spans, printable escaped A4 HTML/PDF reports, and deterministic degraded fallback (`allow_degraded=True`) when local inference is unavailable.
   - Local Ollama inference runtime (`phi4-mini` 3.8B on staging CPU; Apple M4 7B comparison verified in `m4_comparison_v1` across `qwen2.5:7b-instruct` and `mistral:7b-instruct`).

## Live Staging & Deployment

| Component | Endpoint |
| --- | --- |
| Hosted Web App (Vercel SPA) | <https://halite-mu.vercel.app> |
| Staging Backend Health & State | <https://dev1.corp.curatech.pk/halite-api/api/health> |

`/api/health` exposes `demo_mode`, `graph_mode`, `using_memory_graph`, `neo4j_configured`, `maintenance_corpus_loaded`, `maintenance_record_count`, `retrieval_mode`, `llm_mode`, `model`, `auth_enabled`, `auth_db_mode`, `git_sha`, and `deployed_at`.

## API Surface

All `/api/*` application routes (except `/api/health`, `/api/ops/version`, and `/api/auth/{login,refresh,logout,invites/*}`) enforce `require_halite_api_key` (User JWT, API key, or `X-Ops-Token`):

| Group | Prefix | Key Endpoints |
| --- | --- | --- |
| Auth & Admin | `/api/auth`, `/api/admin` | Login, refresh, logout, invite onboarding, user/role RBAC |
| Maintenance & Assets | `/api/maintenance` | `/assets`, `/assets/{id}/history`, `/records`, `/ingest`, `/ingest/upload`, `/intake/extract`, `/review-queue`, `/corrections`, `/analysis/run` |
| Integrity | `/api/integrity` | `/summary`, `/insights`, `/calibration`, `/queue`, `/cases` |
| Retrieval & Evaluation | `/api/retrieval`, `/api/evaluation` | `/search`, `/rank`, `/summary`, `/runs`, `/overview`, `/pairs`, `/replay/{pair_id}` |
| Investigation Sessions | `/api/sessions`, `/api/maintenance` | `/sessions`, `/sessions/{id}/turns`, `/sessions/{id}/close`, `/sessions/{id}/report`, `/sessions/experiments`, `/diagnose` |
| Graph & Ops | `/api/graph`, `/api/ops` | `/overview`, `/export/context`, `/health`, `/ops/version`, `/ops/logs` |

## Quick Start

### Prerequisites

- Git & Docker Desktop (Compose v2)
- Host development: Python 3.11+ and Node.js 20+
- Optional local LLM inference: Ollama (`http://127.0.0.1:11434`) with `phi4-mini`, `qwen2.5:7b-instruct`, or `mistral:7b-instruct`

### 1. Clone and configure

```bash
git clone https://github.com/umaritics/halite.git
cd halite
cp backend/.env.example backend/.env
```

Set a local Neo4j / PostgreSQL / JWT secret in `backend/.env` for non-default environments (never reuse development defaults in staging).

### 2. Start the local stack (Docker Compose)

```bash
docker compose config --quiet
docker compose up --build -d
docker compose ps
```

| Service | URL |
| --- | --- |
| Web application | <http://localhost:5173> |
| API health | <http://localhost:8000/api/health> |
| Neo4j Browser | <http://localhost:7474> |

### 3. Host-based backend & frontend development

```bash
# Backend (always run Python modules and tests from backend/)
cd backend
python -m pip install -r requirements-dev.txt
python -m uvicorn main:app --reload --port 8000

# Frontend
cd ../frontend
npm ci
npm run dev
```

Vite proxies `/api` and `/health` to `VITE_PROXY_TARGET` (default `http://localhost:8000`).

### 4. Key environment flags

| Variable | Values | Purpose |
| --- | --- | --- |
| `DEMO_MODE` | `false` / `true` | Real Neo4j+PostgreSQL vs. in-memory test/demo mode |
| `RETRIEVAL_MODE` | `mid_heuristic` / `hybrid_rrf` / `bm25` / `dense` / `graph` | Active diagnostic ranker |
| `INTEGRITY_POLICY` | `handweighted` (default) / `calibrated` | Legacy score vs. pre-registered L2 logistic routing |
| `SESSION_GROUNDING_FILE` | `""` (default) or JSON path | Sentence grounding thresholds |
| `LLM_PROVIDER` / `LLM_MODEL` | `openai_compatible` / `phi4-mini` (or `qwen2.5:7b-instruct`) | Local Ollama or OpenAI-compatible inference |

## Verification and Current Status

Run the automated CI checks locally:

```bash
cd backend
ruff check .
python -m pytest -q

cd ../frontend
npm test -- --run
npm run build
```

All PRs and pushes to `main` are gated by GitHub Actions (`.github/workflows/ci.yml`):
- **Backend CI:** Ruff lint + Pytest across all 9 packages (`> 80%` coverage floor; no undeclared lazy imports outside `backend/requirements.txt`).
- **Frontend CI:** Vitest suite + production Vite bundle.
- **Docker Compose Integration & E2E:** Real Neo4j + PostgreSQL startup and Playwright browser checks.

## Repository Layout

```text
halite/
├── .github/workflows/             # CI, staging CD, held-out & verification workflows
├── backend/
│   ├── api/routes/                # Centralized router + vertical/auth/maintenance endpoints
│   ├── common/                    # Shared FAA narrative parser & utilities
│   ├── db/models/                 # Split PostgreSQL ORM models (identity, integrity, sessions, evaluation)
│   ├── evaluation/                # Suite A / Suite B / RQ3 / latency evaluation harness
│   ├── graph/                     # Neo4j & in-memory repositories split by vertical
│   ├── integrity/                 # V2 Record Integrity engine, calibration, policy, benchmark
│   ├── investigation/             # V3 Sessions, beliefs, EIG questions, grounding, experiments
│   ├── retrieval/                 # V1 Hybrid RRF serving & service layer
│   ├── services/                  # Conflict engine/screen & model adapter boundary
│   └── tests/                     # Unit, API, security, graph, and artifact verification suites
├── frontend/src/
│   ├── app/                       # Feature manifest registry & shell layout
│   ├── components/                # Shared UI kit & charts
│   └── features/                  # Vertical feature modules (assets, evaluation, graph, home, intake, integrity, investigation, retrieval, admin, auth)
├── docs/
│   ├── fyp1-final/                # Unified F26-131 Final Report PDF, ReportLab builder, Form 10/13
│   ├── plan/                      # Vertical contracts & owner guides
│   └── work/                      # Vertical evidence logs & verification artifacts
└── knowledge/                     # Context bank, architecture decision records (DEC-*), flows
```

## Documentation

- **FYP-1 Final Report (F26-131):** [FYP1-FinalReport-F26-131-Halite.pdf](docs/fyp1-final/FYP1-FinalReport-F26-131-Halite.pdf)
- **Live Three-Act Demo Script:** [DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md)
- **Vertical Contracts:** [CONTRACTS.md](docs/plan/CONTRACTS.md)
- **Dataset Profile & Licence:** [dataset_profile.md](docs/dataset_profile.md) · [DATA_LICENCE.md](docs/DATA_LICENCE.md)
- **Public Deployment & Security:** [security-public-deployment.md](docs/security-public-deployment.md)
- **Decision Records:** [knowledge/decisions/INDEX.md](knowledge/decisions/INDEX.md)

## Team and Ownership

| Team member | Student ID | Vertical Ownership |
| --- | --- | --- |
| Shahmeer Atif | `23I-0711` | V2 Record Integrity, frontend shell/UI kit, asset/intake pages, report collation |
| Muhammad Umar | `23I-0782` | V1 Retrieval & Ranking, Neo4j taxonomy/corpus builder, Evaluation Lab, staging VM ops |
| Muhammad Usman Al Haq | `23I-0585` | V3 Investigation Sessions, model adapter, EIG/grounding, Home dashboard, CI/CD |

Supervised by **Syed Muhammad Saad Salman** at the FAST School of Computing, National University of Computer and Emerging Sciences (NUCES), Islamabad Campus.

## Responsible-Use Statement

Halite surfaces historical evidence and investigation options. Its outputs may be incomplete, uncertain, or dependent on external services. Users must verify every action against approved manuals, organizational procedures, applicable regulations, and qualified human judgment. No interface message, score, graph edge, or language-model response constitutes maintenance authorization or airworthiness certification.

---

<div align="center">
  <strong>HALITE</strong><br/>
  Evidence-aware maintenance intelligence—designed to remember not only what was reported, but what history later corrected.
</div>
