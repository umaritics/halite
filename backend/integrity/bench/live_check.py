"""What the engine's two safety rules cost the tested policy, on a select-year bench (never the test year).

Under INTEGRITY_POLICY=calibrated the engine adds two rules to the policy tested on 2025
(`integrity.live_policy`):
1. a pair the cascade screen keeps from the model is no action, without a score;
2. a pair whose model votes split is sent to a person (staging's existing rule).

Both only move pairs away from an automatic link. An earlier draft also refused to link against the model's
own label; this check showed it cost 29 correct links on 2024 and blocked none, so it was dropped. This reports, on the top-candidate pairs (the only pairs
staging scores), the protocol's primary operating point as tested and as the engine runs it, and how many
pairs each rule moved.

Run from backend/:
  python -m integrity.bench.live_check --bench BENCH.jsonl --predictions PRED.jsonl --out OUT.json
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from integrity import features as feature_lib, live_policy
from integrity.bench.build import DEFAULT_SEED
from integrity.bench.run import TestSplitLockedError, load_bench, make_meta, write_json
from integrity.policy import _outcome, _outcome_report, scored_items
from services.conflict_engine import CASCADE_SCREEN_THRESHOLD


def _model_label(features: dict) -> str:
    return next((name for name, flag in feature_lib._LABEL_FEATURE.items() if features[flag]), "no_conflict")


def compare(rows: list[dict], screen_scores: dict, vote_splits: dict, policy: dict, seed: int) -> dict:
    """Outcomes as tested and as the engine runs them, on rank-1 rows, with the moves each rule made."""
    items, rank1_rows = [], []
    for row, item in zip(rows, scored_items(policy["model"], rows)):
        if item["candidate_rank"] != 1:
            continue
        rank1_rows.append(row)
        tested = _outcome(item["p"], item["forced_review"], policy["t_high"], policy["t_low"])
        if screen_scores[row["pair_id"]] < CASCADE_SCREEN_THRESHOLD:
            live, rule = "no_action", "screened"
        elif vote_splits[row["pair_id"]]:
            live, rule = "needs_review", "vote_split"
        else:
            live, rule = tested, None
        items.append({**item, "tested": tested, "live": live, "rule": rule if live != tested else None})

    def report(key):
        chosen = [{**i, "outcome": i[key]} for i in items]
        positives = [i for i in chosen if i["label"] == 1]
        dismissed = sum(i["outcome"] == "no_action" for i in positives)
        return {**_outcome_report(chosen, seed), "true_corrections": len(positives), "true_corrections_dismissed": dismissed}

    def kind(i):
        return "true correction" if i["label"] else "negative"

    moves = Counter(f"{i['rule']}: {i['tested']} -> {i['live']} ({kind(i)})" for i in items if i["rule"])
    # The rejected draft rule, reported so the reason for dropping it stays in a committed file: tested
    # auto-accepts whose model label is not a supersession, which that rule would have sent to review.
    rejected = Counter(
        f"would move auto_accepted -> needs_review ({kind(i)})"
        for i, row in zip(items, rank1_rows)
        if i["tested"] == "auto_accepted" and _model_label(row["features"]) not in ("supersedes", "partial_supersedes")
    )
    return {
        "as_tested": report("tested"),
        "as_engine_runs_it": report("live"),
        "moved": dict(sorted(moves.items())),
        "rejected_rule_no_link_against_model_label": dict(sorted(rejected.items())),
    }


def run(bench, predictions, out, *, seed=DEFAULT_SEED) -> dict:
    pairs, manifest, manifest_path = load_bench(bench)
    if manifest["split"] == "test":
        raise TestSplitLockedError(f"{Path(bench).name} is the held-out test split; this check never reads it")
    policy = live_policy.load()
    if policy["model"]["masking"] != manifest["masking"]:
        raise ValueError(f"the model was fitted on {policy['model']['masking']} text but the bench is {manifest['masking']}")
    rows, skipped = feature_lib.bench_feature_rows(bench, predictions)
    screen_scores = {pair["pair_id"]: pair["screen"]["screen_score"] for pair in pairs}
    meta = make_meta(bench, manifest_path, manifest, seed=seed)
    meta.update({
        "policy_version": policy["version"], "t_high": policy["t_high"], "t_low": policy["t_low"],
        "screen_threshold": CASCADE_SCREEN_THRESHOLD, "predictions_file": Path(predictions).name,
        "pairs_without_prediction": skipped, "scope": "top-candidate pairs only (candidate_rank 1), as staging scores them",
    })
    vote_splits = {
        p["pair_id"]: bool(p.get("vote_split"))
        for p in map(json.loads, Path(predictions).read_text(encoding="utf-8").splitlines()) if p
    }
    result = {"meta": meta, **compare(rows, screen_scores, vote_splits, policy, seed)}
    write_json(out, result)
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for flag in ("bench", "predictions", "out"):
        parser.add_argument(f"--{flag}", required=True)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args(argv)
    try:
        run(args.bench, args.predictions, args.out, seed=args.seed)
    except (TestSplitLockedError, ValueError) as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
