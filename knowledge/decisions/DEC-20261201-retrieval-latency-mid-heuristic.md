---
id: DEC-20261201-retrieval-latency-mid-heuristic
title: Offline mid_heuristic ranking p95 under 500 ms NFR target
status: accepted
owners: [Umar]
updated: 2026-12-02
---

# DEC-20261201 — Retrieval latency (mid_heuristic)

## Context

WP-U4 asks for p50/p95 ranking latency (no LLM) against NFR-02 (p95 ≤ 500 ms).

## Measurement

Offline Suite B 2025 pairs on the VM (`evaluation/latency.py`), n=141:

| Metric | Value |
| --- | ---: |
| p50 | 182.68 ms |
| p95 | 276.17 ms |
| mean | 191.95 ms |

Evidence: `docs/mid1/logs/latency_mid_heuristic.json`.

## Decision

Record that **mid_heuristic** ranking meets the p95 target offline. Product default remains `RETRIEVAL_MODE=mid_heuristic`. Hybrid modes were not re-measured here.
