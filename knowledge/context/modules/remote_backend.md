---
id: mod-remote-backend
title: Shared remote staging backend
status: active
owners: [Umar, Usman]
updated: 2026-11-16
---

# Shared remote staging backend

## Goal

One **centralized** API for the whole team. Partners do **not** need VM SSH. They develop frontend (and optionally local backend for unit tests) against:

`https://dev1.corp.curatech.pk/halite-api`

## Public & authenticated URLs

Full security architecture and runbook: [`docs/security-public-deployment.md`](../../../docs/security-public-deployment.md) and [`DEC-20261114-public-api-security-hardening`](../../decisions/DEC-20261114-public-api-security-hardening.md).

| URL | Auth | Purpose |
| --- | --- | --- |
| `https://dev1.corp.curatech.pk/halite-api/api/health` | Public | Runtime honesty (`graph_mode`, `llm_mode`, `llm_provider`, `auth_enabled`, `git_sha`, …) |
| `https://dev1.corp.curatech.pk/halite-api/api/ops/version` | Public | Which SHA is live + security flags (`auth_enabled`, `openapi_enabled`) |
| `https://dev1.corp.curatech.pk/halite-api/api/ops/logs` | `X-Ops-Token` | Recent redacted app logs (**privileged operator secret**) |
| `https://dev1.corp.curatech.pk/halite-api/api/maintenance/*` | `Authorization: Bearer <HALITE_API_KEY>` | Protected maintenance & diagnostic APIs (`401` without key) |
| `https://dev1.corp.curatech.pk/halite-api/docs` | Disabled (`404`) | OpenAPI / Swagger hidden on public VM (`EXPOSE_OPENAPI=false`) |
| `https://dev1.corp.curatech.pk/halite-api/api/webhook/gitea` | Retired (`404`) | Decommissioned Gitea webhook surface |

## Frontend: point at the shared API

**Versioned default:** `frontend/.env.development` sets  
`VITE_API_URL=https://dev1.corp.curatech.pk/halite-api/api`  
so `npm run dev` hits staging after pull + restart (see `docs/mid1/09_frontend_shared_api.md`).

Each developer sets `VITE_HALITE_API_KEY=<shared-client-key>` inside gitignored `frontend/.env.local` (and in Vercel Environment Variables for hosted builds). Never commit real keys.

Override `VITE_API_URL=/api` in gitignored `frontend/.env.local` if you need a local backend.

## How backend updates reach the VM (CD)

Workflow: `.github/workflows/deploy-staging.yml`

Triggers:

- Successful full `CI` completion for the current `main` tip. A newer `main`
  tip invalidates an older automatic deployment.
- Manual **Actions → Deploy staging backend → Run workflow** with a full
  40-character SHA reachable from `main`, an operation (`deploy` or
  `rollback`), and the matching uppercase confirmation.

Both paths require a successful full CI run for the exact SHA and use the
existing `staging` environment. Repository administrators must configure that
environment with required reviewers; without that GitHub setting, YAML alone
cannot enforce human approval. The known Shahmeer frontend failure therefore
blocks deployment and is not bypassed.

What it does: validate the SHA and CI result → record the currently deployed
SHA from `/api/ops/version` → SSH into the VM → rebuild → require public
health/version to report the exact approved SHA.

### Approved rollback

1. Read the previous deployed SHA from the prior deployment log's **Record
   currently deployed revision for rollback** step (or verify the currently
   live SHA through `/api/ops/version` before a release).
2. Confirm that SHA is reachable from `main` and has a successful full CI run.
3. Manually dispatch with that full SHA, choose `rollback`, type `ROLLBACK`,
   and approve the protected `staging` environment review.
4. The same post-deploy health, exact-version, and assets checks must pass.

Never use a branch name or arbitrary ref for rollback.

### Current VM facts (already provisioned)

| Item | Value |
| --- | --- |
| Host | `dev1.corp.curatech.pk` |
| SSH user | `umar` |
| Deploy path | `/home/umar/halite` |
| Container | `halite-api` on `127.0.0.1:8002` (Caddy public `/halite-api`) |
| API writable data | Docker volume `halite_api_data` → `/app/data` (replaces 64 MB tmpfs; diag cache + uploads survive deploy) |
| Offline eval & compute queue (Umar) | Isolated `/home/umar/halite-compute/` workspace (`scripts/vm/run_job.py` + `docs/compute/QUEUE.md` + `docs/compute/receipts/`); runs capped throw-away containers (`--cpus 1.5 --memory 2560m`) with read-only `/src` and `/data` mounts and conditional `halite_halite_app` network for Ollama; **never** mutates `/home/umar/halite` or restarts `halite-api` |
| Dedicated CD key (local) | `%USERPROFILE%\.ssh\halite_github_deploy` (**not** your personal key) |
| Ops token (local copy) | `%USERPROFILE%\.ssh\halite_ops_token.txt` (share via password manager only) |

### Safe credential model (best practice)

**Do not put your personal SSH private key in GitHub.**

1. Use a **dedicated ed25519 key** only for Actions (`halite_github_deploy`).
2. Only that key’s **public** half lives in the VM `authorized_keys`.
3. Only that key’s **private** half lives in GitHub secret `VM_SSH_KEY`.
4. If leaked: delete the line from `authorized_keys` + rotate the GitHub secret — your personal laptop login key stays safe.
5. `OPS_TOKEN` is a separate shared team secret for `/api/ops/logs` — not an SSH credential.

### Add GitHub secrets (you run this)

**Option A — recommended (script, no paste into chat):**

```powershell
# requires: gh auth login
cd U:\Development\NexiumApps\Halite
.\scripts\vm\set_github_secrets.ps1
```

**Option B — GitHub UI:**

1. Open https://github.com/umaritics/halite/settings/secrets/actions  
2. Create repository secrets:

| Name | Value |
| --- | --- |
| `VM_SSH_HOST` | `dev1.corp.curatech.pk` |
| `VM_SSH_USER` | `umar` |
| `VM_DEPLOY_PATH` | `/home/umar/halite` |
| `VM_SSH_KEY` | entire contents of `%USERPROFILE%\.ssh\halite_github_deploy` (including `BEGIN`/`END` lines) |

3. Settings → Environments → create **`staging`**, add required reviewers,
   and prevent administrators from bypassing the protection rule.
4. Merge a reviewed change to `main`, or manually dispatch a validated,
   CI-green `main` SHA for an approved release/rollback.

Verify:

```bash
curl -s https://dev1.corp.curatech.pk/halite-api/api/health
curl -s https://dev1.corp.curatech.pk/halite-api/api/ops/version
# Anonymous must be 401; authenticated with Bearer key must be 200:
curl -s -o /dev/null -w "%{http_code}\n" https://dev1.corp.curatech.pk/halite-api/api/maintenance/assets
curl -s -H "Authorization: Bearer <HALITE_API_KEY>" https://dev1.corp.curatech.pk/halite-api/api/maintenance/assets
```

Authenticated `maintenance/assets` must be **200** (and **401** without Bearer key). `git_sha` should update after CD runs.

## Logs without VM access

### Option A — API (preferred)

```bash
curl -s "https://dev1.corp.curatech.pk/halite-api/api/ops/logs?lines=200" \
  -H "X-Ops-Token: <OPS_TOKEN shared by admin>"
```

Share `OPS_TOKEN` with teammates via a password manager — **never commit it**.

### Option B — GitHub Actions artifact

Actions → **Fetch staging backend logs** → Run workflow → download artifact `staging-backend-logs`.

The optional `model-progress` target runs `scripts/vm/model_progress.py` over SSH
without installing it on the VM. It reads only bounded Docker logs, selected
container state and a one-shot resource snapshot. Only strict completed-chat
timestamp/status/duration fields are emitted; environment, prompt, raw log, IP
and unknown fields are excluded. Missing matches do not prove a stopped job,
and activity cannot identify an individual research case. The default `api`
target preserves the existing API-log operation. Neither mode performs inference,
restarts services, deploys, changes settings or writes database records.

## What partners should / should not do

| Do | Don’t |
| --- | --- |
| Merge reviewed changes to `main`; approve CI-green releases | SSH into the VM “just to restart” |
| Check `/api/ops/version` after deploy | Claim live Neo4j/LLM without reading `/api/health` |
| Local conflict LLM on VM | [`docs/local-llm-staging.md`](../../../docs/local-llm-staging.md) — Ollama is Docker-internal only |
| Staging analysis coverage | Full corpus analysed 2026-11-16 (`0` unscored); evidence [`docs/mid1/25_local_llm_staging_evidence.md`](../../../docs/mid1/25_local_llm_staging_evidence.md) |
| Use shared API from frontend `.env.local` | Commit `.env` / `OPS_TOKEN` / SSH keys |
| Run backend unit tests locally (`DEMO_MODE=true`) | Point local Vite at localhost and assume that is staging |

## Agent rules

- Before diagnosing “staging is broken”, call `/api/health` and `/api/ops/version`.
- After changing deploy/ops behavior, update this note + `knowledge/flows/FLOW-deploy.md`.
- Ownership: deploy secrets/VM admin primarily Usman/infra; ops API + CD wiring may be touched by Umar for Mid-I unblocking — record DECs.

## Related

- Flow: [FLOW-deploy.md](../../flows/FLOW-deploy.md)
- Compose: `docker-compose.vm.yml`
- Script: `scripts/vm/remote_deploy.sh`

After full legacy retirement, `/api/webhook/gitea` is unregistered and returns
404. Both VM-local and public release probes require404; they no longer expect
the earlier disabled-handler410. A cross-layer test compares both release
expectations with the actual router response. Authenticated/anonymous asset,
closed docs, PostgreSQL and exact-version checks remain unchanged.


A separate manual `staging-model-reference.yml` workflow can measure the existing
phi4-mini against the frozen20-prompt comparison packet after exact-main CI and
live-version checks. It uses a temporary private loopback SSH tunnel and existing
4GiB/two-CPU model limits, without publishing11434, deploying, pulling models or
writing graph/auth data. Output provenance distinguishes GitHub runner hardware
from staging inference and M4 measurements. The code checks deployment/corpus/
container stability afterwards and retains raw failed attempts. See the
investigation model-comparison context/flow and STAGING_REFERENCE_PROTOCOL.md.
