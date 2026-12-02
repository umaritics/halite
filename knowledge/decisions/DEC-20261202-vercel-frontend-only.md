---
id: DEC-20261202-vercel-frontend-only
title: Host only the Vite SPA on Vercel; API stays on staging VM
status: accepted
owners: [Umar, Shahmeer]
updated: 2026-12-02
---

# DEC-20261202 — Vercel frontend-only (cut Functions Storage)

## Context

`vercel.json` previously declared a dual-service deploy: Vite frontend **and** a Python `backend` service (`main:app`). Each production/preview deploy installed `backend/requirements.txt`, compiled bytecode, and stored a large Function bundle. Vercel Functions Storage counts those bundles × retained deployments × regions, which blew past Hobby/Pro quotas even though the live API already runs on `dev1.corp.curatech.pk` and `VITE_API_URL` already points there.

## Decision

1. Deploy **only** the frontend SPA from Vercel (`framework: vite`, `outputDirectory: frontend/dist`).
2. Do **not** package or host the FastAPI backend as a Vercel Function.
3. Browser traffic uses `VITE_API_URL=https://dev1.corp.curatech.pk/halite-api/api` (already set in Vercel project env).
4. Delete stale Halite deployments and shorten retention in the Vercel project UI so old Function bundles stop counting toward storage.

## Consequences

- New deploys should show near-zero Functions Storage (static assets only).
- `/api/*` is no longer rewritten on `*.vercel.app`; the SPA must keep calling the staging origin (CORS already allows Halite Vercel hosts).
- `frontend/src/test/VercelRouting.test.js` asserts the frontend-only contract.
- Cross-owner note: `vercel.json` sits under Shahmeer’s frontend shell ownership; this change is an ops/storage fix agreed for shared hosting.
