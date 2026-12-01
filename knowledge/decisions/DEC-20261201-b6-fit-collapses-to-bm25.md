---
id: DEC-20261201-b6-fit-collapses-to-bm25
title: B6 2024 fit selects pure BM25; keep B5 RRF as best hybrid
status: accepted
owners: [Umar]
updated: 2026-12-01
---

# DEC-20261201 — B6 fit collapses to BM25

## Context

WP-U7 fits hybrid weights `a·BM25 + b·dense + c·scope + e·recency` by coordinate ascent on Suite B **2024 tune** only, then evaluates once on **2025**.

## Decision

Ship the fit artifact as measured. On 345 tune pairs the maximiser chose **`a_bm25=1`, all other mixture weights 0** (MRR≈0.341). One 2025 run: top-1 **0.192**, below prior **B5 RRF B2+B3** top-1 **0.206**.

## Consequences

- Do **not** promote `RETRIEVAL_MODE=hybrid_fitted` as the product default.
- Keep reporting B5 (B2+B3 RRF) as the best measured hybrid on 2025.
- Treat B6 as a published negative/neutral ablation, not a failure of the harness.

## Evidence

- `docs/mid1/logs/b6_weights_2024.json`
- `docs/mid1/logs/suite_b_test_2025_b6.json`
