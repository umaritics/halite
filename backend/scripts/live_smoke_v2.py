"""Local 40-query live-graph smoke benchmark comparing mid_heuristic vs hybrid_v2."""
from __future__ import annotations

import argparse
import json
import random
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd

from graph.memory_store import MemoryGraphStore
from graph.queries import GraphRepository
from retrieval import service as retrieval_service
from scripts.fetch_sdr_data import extract_ground_truth_pairs, load_csv, select_poc_corpus

DEFAULT_RAW_2025 = Path("data/raw/SDR-2025.csv")
DEFAULT_OUT = Path("../docs/work/umar/retrieval_v2/live_smoke.json")


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    return round(float(np.percentile(np.asarray(values, dtype=np.float64), pct)), 2)


def run_smoke(
    *,
    raw_2025_path: Path = DEFAULT_RAW_2025,
    n_queries: int = 40,
    seed: int = 42,
) -> dict:
    df_2025 = load_csv(raw_2025_path)
    pairs_2025, _ = extract_ground_truth_pairs(df_2025)
    poc_df = select_poc_corpus(df_2025, pairs_2025)
    poc_ids = set(poc_df["OperatorControlNumber"].astype(str))

    store = MemoryGraphStore()
    repo = GraphRepository(store)
    for _, row in poc_df.iterrows():
        tail = str(row.get("RegistryNNumber") or "").strip()
        if tail:
            repo.find_or_create_asset(
                tail,
                {
                    "make": str(row.get("AircraftMake") or "").strip(),
                    "model": str(row.get("AircraftModel") or "").strip(),
                },
            )
        rec = {
            "record_id": str(row.get("OperatorControlNumber") or ""),
            "asset_key": tail,
            "occurred_at": str(row.get("DifficultyDate") or "").strip(),
            "submitted_at": str(row.get("SubmissionDate") or "").strip(),
            "part_name": str(row.get("PartName") or "").strip(),
            "jasc_code": str(row.get("JASCCode") or "").strip(),
            "text": str(row.get("Discrepancy") or "").strip(),
            "status": "auto_accepted",
        }
        repo.create_service_record(rec)
        if tail:
            asset = repo.find_asset_by_tail(tail) if hasattr(repo, "find_asset_by_tail") else repo.find_or_create_asset(tail, {})
            repo.link_record_about_asset(rec["record_id"], asset["id"])

    # Sample 40 random 2025 records NOT in the POC corpus
    pool = df_2025[
        (~df_2025["OperatorControlNumber"].astype(str).isin(poc_ids))
        & (df_2025["Discrepancy"].astype(str).str.strip().str.len() >= 20)
    ]
    rng = random.Random(seed)
    sampled_indices = rng.sample(list(pool.index), min(n_queries, len(pool)))
    sampled = pool.loc[sampled_indices]
    query_items = [
        (str(row["OperatorControlNumber"]), str(row["Discrepancy"]).strip())
        for _, row in sampled.iterrows()
    ]

    orig_resolve = retrieval_service._resolve_raw_dir
    results: dict[str, dict] = {}
    with tempfile.TemporaryDirectory():
        retrieval_service._resolve_raw_dir = lambda: None
        try:
            for mode in ("mid_heuristic", "hybrid_v2"):
                empty_count = 0
                hyp_counts: list[int] = []
                latencies_ms: list[float] = []
                per_query_ids: list[dict] = []
                for rid, text in query_items:
                    t0 = time.perf_counter()
                    res = retrieval_service.rank(
                        repo,
                        symptoms=[text],
                        mode=mode,
                        k=10,
                    )
                    took_ms = (time.perf_counter() - t0) * 1000.0
                    latencies_ms.append(took_ms)
                    nhyps = len(res.get("hypotheses") or [])
                    hyp_counts.append(nhyps)
                    if nhyps == 0:
                        empty_count += 1
                    per_query_ids.append(
                        {
                            "record_id": rid,
                            "hypothesis_count": nhyps,
                            "latency_ms": round(took_ms, 2),
                        }
                    )
                results[mode] = {
                    "n_queries": len(query_items),
                    "empty_hypotheses_count": empty_count,
                    "empty_hypotheses_rate": round(empty_count / len(query_items), 4) if query_items else 0.0,
                    "mean_hypotheses": round(sum(hyp_counts) / len(hyp_counts), 2) if hyp_counts else 0.0,
                    "p50_ms": _percentile(latencies_ms, 50),
                    "p95_ms": _percentile(latencies_ms, 95),
                    "queries": per_query_ids,
                }
        finally:
            retrieval_service._resolve_raw_dir = orig_resolve

    return {
        "poc_corpus_records": int(len(poc_df)),
        "poc_corpus_tails": int(poc_df["RegistryNNumber"].nunique()),
        "seed": seed,
        "query_record_ids": [rid for rid, _ in query_items],
        "modes": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run 40-query local live smoke comparison")
    parser.add_argument("--raw-2025", type=Path, default=DEFAULT_RAW_2025)
    parser.add_argument("--n-queries", type=int, default=40)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    payload = run_smoke(raw_2025_path=args.raw_2025, n_queries=args.n_queries, seed=args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    summary = {
        mode: {k: v for k, v in stats.items() if k != "queries"}
        for mode, stats in payload["modes"].items()
    }
    print(json.dumps({"poc_records": payload["poc_corpus_records"], "modes": summary}, indent=2))


if __name__ == "__main__":
    main()
