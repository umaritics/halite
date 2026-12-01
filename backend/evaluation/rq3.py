"""RQ3 — correction-aware demotion: does SUPERSEDES awareness improve ranking?"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evaluation.corpus import _normalise_part, load_sdr_raw
from evaluation.graph_builder import visible_before
from evaluation.metrics import bootstrap_top1_ci
from evaluation.suite_b import _load_pairs, _split_years
from services.diagnostic_retrieval import RANK_SUPERSEDED_PENALTY


def _rank_parts_with_penalty(
    visible: pd.DataFrame,
    *,
    superseded_ids: set[str],
    lambda_penalty: float,
) -> list[str]:
    """Recency-ordered part list with optional demotion of superseded originals."""
    scores: dict[str, float] = {}
    visible = visible.sort_values("_submitted_dt", ascending=False)
    for i, (_, row) in enumerate(visible.iterrows()):
        part = _normalise_part(row.get("PartName", ""))
        if not part:
            continue
        rid = str(row["OperatorControlNumber"])
        weight = 1.0 / (i + 1)
        if rid in superseded_ids:
            weight *= lambda_penalty
        scores[part] = scores.get(part, 0.0) + weight
    ranked = sorted(scores.items(), key=lambda x: (-x[1], x[0]))
    return [p for p, _ in ranked]


def run_rq3(
    *,
    raw_dir: Path,
    pairs_path: Path,
    splits_path: Path | None,
    split: str,
    max_pairs: int | None = None,
) -> dict:
    corpus = load_sdr_raw(raw_dir)
    corpus = (
        corpus[corpus["_submitted_dt"].notna()]
        .sort_values("_submitted_dt")
        .reset_index(drop=True)
    )
    corpus_index = corpus.set_index("OperatorControlNumber")
    pairs = _load_pairs(pairs_path)
    years = _split_years(splits_path if splits_path and splits_path.is_file() else None, split)
    if years:
        pairs = pairs[pairs["source_year"].isin(years)]
    if "superseded_part" in pairs.columns:
        pairs = pairs.copy()
        pairs["_part_old"] = pairs["superseded_part"].map(_normalise_part)
        pairs["_part_new"] = pairs["superseding_part"].map(_normalise_part)
        pairs = pairs[
            pairs["_part_old"].astype(bool)
            & pairs["_part_new"].astype(bool)
            & (pairs["_part_old"] != pairs["_part_new"])
        ]
    elif "part_change" in pairs.columns:
        pairs = pairs[pairs["part_change"] == "named_to_named"]

    if max_pairs is not None:
        pairs = pairs.head(max_pairs)

    unaware_top1: list[bool] = []
    aware_top1: list[bool] = []
    y_above_x_unaware: list[bool] = []
    y_above_x_aware: list[bool] = []
    skipped = 0

    for _, pair in pairs.iterrows():
        old_id = pair["superseded_record_id"]
        new_id = pair["superseding_record_id"]
        if old_id not in corpus_index.index or new_id not in corpus_index.index:
            skipped += 1
            continue
        old_row = corpus_index.loc[old_id]
        new_row = corpus_index.loc[new_id]
        part_x = _normalise_part(old_row.get("PartName", ""))
        part_y = _normalise_part(new_row.get("PartName", "") or pair.get("superseding_part", ""))
        if not part_x or not part_y or part_x == part_y:
            skipped += 1
            continue
        # Make both original and correction visible: query after correction submission
        query_time = new_row["_submitted_dt"]
        if query_time is None or pd.isna(query_time):
            skipped += 1
            continue
        if isinstance(query_time, pd.Timestamp):
            query_time = query_time.to_pydatetime()
        if query_time.tzinfo is None:
            query_time = query_time.replace(tzinfo=timezone.utc)
        # Include both reports: visible_before is strict < so nudge by 1s after new
        from datetime import timedelta

        visible = visible_before(
            corpus, query_time + timedelta(seconds=1), exclude_record_ids=None, fleet_cap=2500
        )
        # Ensure both IDs present if in corpus slice
        ids = set(visible["OperatorControlNumber"].astype(str))
        if old_id not in ids or new_id not in ids:
            # force-include the two rows
            extra = corpus_index.loc[[old_id, new_id]].reset_index()
            visible = pd.concat([visible, extra], ignore_index=True).drop_duplicates(
                subset=["OperatorControlNumber"], keep="first"
            )

        ranked_off = _rank_parts_with_penalty(
            visible, superseded_ids=set(), lambda_penalty=1.0
        )
        ranked_on = _rank_parts_with_penalty(
            visible, superseded_ids={old_id}, lambda_penalty=RANK_SUPERSEDED_PENALTY
        )

        def _y_above(parts: list[str]) -> bool:
            try:
                return parts.index(part_y) < parts.index(part_x)
            except ValueError:
                return part_y in parts and part_x not in parts

        unaware_top1.append(bool(ranked_off) and ranked_off[0] == part_y)
        aware_top1.append(bool(ranked_on) and ranked_on[0] == part_y)
        y_above_x_unaware.append(_y_above(ranked_off))
        y_above_x_aware.append(_y_above(ranked_on))

    n = len(unaware_top1)
    return {
        "suite": "RQ3",
        "split": split,
        "pairs_evaluated": n,
        "pairs_skipped": skipped,
        "lambda_aware": RANK_SUPERSEDED_PENALTY,
        "unaware": {
            "y_top1": round(sum(unaware_top1) / n, 4) if n else 0.0,
            "y_above_x": round(sum(y_above_x_unaware) / n, 4) if n else 0.0,
            "y_top1_ci_95": list(bootstrap_top1_ci(unaware_top1)) if unaware_top1 else [0.0, 0.0],
        },
        "aware": {
            "y_top1": round(sum(aware_top1) / n, 4) if n else 0.0,
            "y_above_x": round(sum(y_above_x_aware) / n, 4) if n else 0.0,
            "y_top1_ci_95": list(bootstrap_top1_ci(aware_top1)) if aware_top1 else [0.0, 0.0],
        },
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="RQ3 correction-awareness ablation")
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--pairs", type=Path, default=Path("data/processed/correction_pairs.csv"))
    parser.add_argument("--splits", type=Path, default=Path("data/evaluation/splits.json"))
    parser.add_argument("--split", choices=("train", "tune", "test", "all"), default="test")
    parser.add_argument("--max-pairs", type=int, default=None)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    result = run_rq3(
        raw_dir=args.raw_dir,
        pairs_path=args.pairs,
        splits_path=args.splits,
        split=args.split,
        max_pairs=args.max_pairs,
    )
    payload = json.dumps(result, indent=2)
    print(payload)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload, encoding="utf-8")


if __name__ == "__main__":
    main()
