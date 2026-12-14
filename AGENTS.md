# AGENTS.md — Halite (all coding agents)

This file is the **universal entrypoint** for any AI coding agent or human contributor (Cursor, Claude Code, Copilot, Codex, chat agents, etc.). Cursor rules under `.cursor/rules/` reinforce the same protocol; **this file is the portable contract**.

## Before you change anything

1. Read [`knowledge/README.md`](knowledge/README.md) (router).
2. Open the linked **context** + **flow** for the area you will touch.
3. Check [`knowledge/decisions/INDEX.md`](knowledge/decisions/INDEX.md) for constraints.
4. Read [`docs/plan/CONTRACTS.md`](docs/plan/CONTRACTS.md), then your owner's guide `docs/plan/AGENT_GUIDE_<NAME>.md`.
   During FYP-II, also read [`docs/fyp2/README.md`](docs/fyp2/README.md), `docs/fyp2/CONTRACTS_FYP2.md`,
   `docs/fyp2/ENGINEERING_STANDARDS.md` (and `FRONTEND_STANDARDS.md` for UI work), then your stage file
   `docs/fyp2/<stage>/<NAME>.md` (plan proposed in [DEC-20261214](knowledge/decisions/DEC-20261214-fyp2-master-plan.md)).
5. Respect vertical ownership (do not edit another owner’s files without their review). Each owner holds one
   sub-problem end to end: database, backend, pages, tests and experiment
   ([DEC-20261120](knowledge/decisions/DEC-20261120-vertical-ownership.md)):
   - **Umar** — Retrieval and Ranking: `backend/retrieval/`, `backend/evaluation/`, graph page, corpus builder, staging
   - **Shahmeer** — Record Integrity: `backend/integrity/`, conflict engine, review/ingest/asset routes and pages, app shell and design system
   - **Usman** — Investigation Sessions: `backend/investigation/`, diagnose and Copilot routes, model adapter, investigation pages, CI

## After you change behavior or contracts

You **must** update the knowledge bank in the same change set:

| What changed | Update |
| --- | --- |
| Module behavior / design | matching `knowledge/context/**` note |
| End-to-end path or file deps | matching `knowledge/flows/FLOW-*.md` (keep Mermaid graph accurate) |
| Non-obvious choice | new `knowledge/decisions/DEC-YYYYMMDD-slug.md` + index row |
| Primary files / owners | `knowledge/REGISTRY.md` and/or `knowledge/INDEX.md` |
| Deferred / out-of-scope | `knowledge/context/01_domain_scope_deferred.md` |

Do not leave the bank stale. Code + knowledge bank ship together.

## Source-of-truth order

1. Working code + executed tests  
2. University rubric (FYP Handbook 2026)  
3. `docs/plan/CONTRACTS.md` and the owner guides in `docs/plan/` (ownership, interfaces, evaluation rules); for FYP-II, `docs/fyp2/` adds to them  
3a. `docs/Halite_FYP_Report.pdf`, `docs/halite_timeline.pdf`; `docs/halite_work_division_mid1.pdf` is historical  
4. `knowledge/**` (durable engineering memory)  
5. `docs/mid1/**` (dated audit evidence)  
6. `docs/obsolete/**` — **historical only; never current requirements**

## Knowledge bank layout

```text
knowledge/
  README.md       # router — start here for task routing
  INDEX.md        # keyword / path lookup
  REGISTRY.md     # modules ↔ code ↔ owners
  context/        # semantic + human rationale
  decisions/      # short ADRs (DEC-*)
  flows/          # intended flows + dependency graphs
```

## Official Mid-I PDFs

- `docs/halite_work_division_mid1.pdf`
- `docs/Halite_FYP_Report.pdf`
- `docs/halite_timeline.pdf`

## Runtime honesty

Never claim live Neo4j or live LLM without `/api/health` agreeing (`graph_mode`, `llm_mode`, `maintenance_corpus_loaded`). Prefer failing loudly over inventing records or citations.

## Shared staging backend (team default)

- Public API: `https://dev1.corp.curatech.pk/halite-api`
- Partner guide: [`knowledge/context/modules/remote_backend.md`](knowledge/context/modules/remote_backend.md)
- Frontend should use `VITE_API_URL=https://dev1.corp.curatech.pk/halite-api/api` in `.env.local`
- Backend deploys via GitHub Actions (`deploy-staging.yml`); do not assume local `:8000` is staging
- Logs without SSH: `GET /api/ops/logs` + `X-Ops-Token`, or Actions workflow **Fetch staging backend logs**

## Gotchas (build, test, run)

- The final report PDF (`docs/fyp1-final/FYP1-FinalReport-F26-131-Halite.pdf`) is compiled from the official FAST-NUCES LaTeX project under `docs/fyp1-final/latex/` (`main.tex`, `fast-nuces-bs.cls`, `chapters/*.tex`, `references/references.bib`, sharing figures/signatures from `docs/fyp1-final/report/assets/`). Compile with `tectonic -X compile docs/fyp1-final/latex/main.tex` (or `xelatex` + `bibtex` / Overleaf) and copy `main.pdf` to `docs/fyp1-final/FYP1-FinalReport-F26-131-Halite.pdf`. Never hand-edit the PDF or leave TODO/TBD text in it.
- Run backend modules and tests from `backend/` (`cd backend && python -m pytest`, `python -m integrity.bench.run ...`); from the repo root the imports fail.
- 2025 is the held-out test year. The integrity bench refuses it without `--unlock-test "<reason>"` and logs every unlock in `backend/integrity/bench/results/test_split_log.jsonl`. Tune on 2023/2024 only.
- Merging to `main` deploys the backend to staging. The image is built from `./backend` only, so nothing under `docs/` reaches the server; files the API reads must live under `backend/data/`.
- CI fails below 80% backend coverage and rejects imports of packages not in `backend/requirements.txt`, lazy imports included (Usman owns that file). Auto-merge is off on this repo; merge by hand after CI passes.
