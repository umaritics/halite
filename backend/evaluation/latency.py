"""Offline retrieval latency probe (no LLM). Writes p50/p95 for decision record."""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evaluation.corpus import load_sdr_raw
from evaluation.graph_builder import build_eval_repository
from evaluation.suite_b import _load_pairs, _split_years
from services.diagnostic_retrieval import build_diagnostic_context, rank_diagnostic_checks


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round((p / 100.0) * (len(ordered) - 1)))))
    return ordered[idx]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--pairs", type=Path, default=Path("data/processed/correction_pairs.csv"))
    parser.add_argument("--splits", type=Path, default=Path("data/evaluation/splits.json"))
    parser.add_argument("--split", default="test")
    parser.add_argument("--n", type=int, default=200)
    parser.add_argument("--out", type=Path, default=Path("data/evaluation/latency_mid_heuristic.json"))
    args = parser.parse_args()

    corpus = load_sdr_raw(args.raw_dir)
    corpus = corpus[corpus["_submitted_dt"].notna()].sort_values("_submitted_dt").reset_index(drop=True)
    index = corpus.set_index("OperatorControlNumber")
    pairs = _load_pairs(args.pairs)
    years = _split_years(args.splits if args.splits.is_file() else None, args.split)
    if years:
        pairs = pairs[pairs["source_year"].isin(years)]
    pairs = pairs.head(args.n)

    times_ms: list[float] = []
    for _, pair in pairs.iterrows():
        old_id = pair["superseded_record_id"]
        if old_id not in index.index:
            continue
        old = index.loc[old_id]
        qt = old["_submitted_dt"]
        if hasattr(qt, "to_pydatetime"):
            qt = qt.to_pydatetime()
        tail = str(old["RegistryNNumber"]).strip()
        symptom = str(old["Discrepancy"]).strip()
        repo, asset_id = build_eval_repository(
            corpus, tail, qt, exclude_record_ids={pair["superseding_record_id"]}
        )
        t0 = time.perf_counter()
        ctx = build_diagnostic_context(repo, asset_id, symptom)
        rank_diagnostic_checks(ctx)
        times_ms.append((time.perf_counter() - t0) * 1000.0)

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mode": "mid_heuristic",
        "n": len(times_ms),
        "p50_ms": round(percentile(times_ms, 50), 2),
        "p95_ms": round(percentile(times_ms, 95), 2),
        "mean_ms": round(statistics.fmean(times_ms), 2) if times_ms else 0.0,
        "target_p95_ms": 500,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
