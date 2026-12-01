"""The risk-bounded policy: which calibrated confidences are trusted to act alone.

Run from backend/:
  python -m integrity.policy --model integrity/bench/results/integrity-logreg-v1.json --bench B24 \
      --predictions P24 --alpha 0.02 --beta 0.05 --out integrity/bench/results/policy_2024_M2.json

Thresholds are chosen on the split the bench file names (the select year); the held-out test year is refused with
no way around it. Serving code (decide) is standard library only.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

from integrity import features as feature_lib
from integrity.bench import metrics
from integrity.bench.build import DEFAULT_SEED
from integrity.bench.run import N_RESAMPLES, TestSplitLockedError, load_bench, make_meta, write_json
from integrity.calibrate import predict
from services.conflict_engine import route

# PROPOSALS: the plan suggests these; Shahmeer decides both. Every function takes them as parameters.
ALPHA_PROPOSAL = 0.02  # most wrong links tolerated among automatically accepted pairs
BETA_PROPOSAL = 0.05   # most true corrections tolerated among dismissed pairs

CONFIDENCE_LEVEL = 0.95
SMALL_N = 30  # below this many accepted pairs the Clopper-Pearson bound is too wide to lean on
HANDWEIGHTED_THRESHOLD = 0.50  # the staging threshold, MAINT_CONFIDENCE_THRESHOLD's default
CURVE_POINTS = 101
_BISECTION_STEPS = 60


# ---- the bound ---------------------------------------------------------------------------------

def _log_binomial_cdf(log_choose: list[float], n: int, p: float) -> float:
    """log P(X <= k) for X ~ Binomial(n, p), k = len(log_choose) - 1, summed in log space so thousands of trials cannot underflow."""
    log_p, log_q = math.log(p), math.log1p(-p)
    terms = [c + i * log_p + (n - i) * log_q for i, c in enumerate(log_choose)]
    peak = max(terms)
    return peak + math.log(sum(math.exp(t - peak) for t in terms))


@lru_cache(maxsize=None)
def clopper_pearson_upper(k: int, n: int, level: float = CONFIDENCE_LEVEL):
    """One-sided upper bound on a binomial proportion: the p at which seeing k or fewer in n has chance 1 - level.

    It is the honest answer to "how bad could the true wrong-link rate be, given only n accepted pairs?".
    None when n is 0; 1.0 when every trial was a success.
    """
    if n == 0:
        return None
    if k >= n:
        return 1.0
    target = math.log(1.0 - level)
    log_choose = [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) for i in range(k + 1)]
    low, high = 0.0, 1.0
    for _ in range(_BISECTION_STEPS):
        middle = (low + high) / 2
        if _log_binomial_cdf(log_choose, n, middle) > target:
            low = middle  # still too likely to see k or fewer: the true bound is higher
        else:
            high = middle
    return high


# ---- the decision ------------------------------------------------------------------------------

def _outcome(p: float, forced_review: bool, t_high, t_low) -> str:
    if forced_review:
        return "needs_review"
    if t_high is not None and p >= t_high:
        return "auto_accepted"
    if t_low is not None and p <= t_low:
        return "no_action"
    return "needs_review"


def decide(p: float, classification: dict, *, t_high, t_low) -> str:
    """auto_accepted, no_action or needs_review. A contradiction or an unreadable answer always goes to a person.

    A threshold of None means that side is switched off (no threshold met its risk limit).
    """
    forced = bool(classification.get("parse_failed")) or classification.get("label") == "contradicts"
    return _outcome(p, forced, t_high, t_low)


# ---- choosing thresholds -----------------------------------------------------------------------

def _running_counts(scored: list[dict], *, descending: bool) -> list[tuple[float, int, int, int]]:
    """(t, n, wrong links, true corrections) over the items not forced to review, cumulative from one end.

    Descending gives the items with p >= t, ascending the items with p <= t, for every distinct p.
    """
    per_p: dict[float, list[int]] = {}
    for item in scored:
        counts = per_p.setdefault(item["p"], [0, 0, 0])
        if not item["forced_review"]:
            counts[0] += 1
            counts[1] += item["label"] == 0
            counts[2] += item["label"] == 1
    running, total = [], [0, 0, 0]
    for t in sorted(per_p, reverse=descending):
        total = [a + b for a, b in zip(total, per_p[t])]
        running.append((t, *total))
    return running


def _accepted_detail(n: int, wrong: int) -> dict:
    detail = {
        "n": n, "wrong_links": wrong, "wrong_link_share": wrong / n,
        "upper_bound_95": clopper_pearson_upper(wrong, n, CONFIDENCE_LEVEL),
    }
    if n < SMALL_N:
        detail["note"] = f"only {n} pairs are accepted, so the upper bound is wide"
    return detail


def choose_thresholds(scored: list[dict], *, alpha: float, beta: float) -> dict:
    """t_high, its conservative alternative and t_low, each chosen from the distinct scores seen.

    scored items are {p, label, new_record_id, forced_review}; forced items never count toward a risk because
    they go to a person whatever their score. Two t_high are reported because the empirical share can look
    safe on a handful of pairs: t_high is the lowest threshold whose observed wrong-link share is at most
    alpha, t_high_by_upper_bound the lowest whose Clopper-Pearson upper bound is. Which one ships is
    Shahmeer's decision, as are alpha and beta.
    """
    above = _running_counts(scored, descending=True)
    t_high = t_high_by_bound = None
    detail = detail_by_bound = None
    for t, n, wrong, _ in reversed(above):
        if not n or wrong / n > alpha:
            continue
        if t_high is None:
            t_high, detail = t, _accepted_detail(n, wrong)
        if t_high_by_bound is None and clopper_pearson_upper(wrong, n) <= alpha:
            t_high_by_bound, detail_by_bound = t, _accepted_detail(n, wrong)
        if t_high_by_bound is not None:
            break

    t_low = dismissed = None
    for t, n, _, correct in reversed(_running_counts(scored, descending=False)):
        if t_high is not None and t >= t_high:
            continue
        if n and correct / n <= beta:
            t_low, dismissed = t, {"n": n, "true_corrections": correct, "true_correction_share": correct / n}
            break

    notes = []
    if t_high is None:
        notes.append("no threshold keeps the wrong-link share within alpha, so nothing is auto-accepted")
    if t_high_by_bound is None:
        notes.append("no threshold keeps the Clopper-Pearson upper bound within alpha")
    if t_low is None:
        notes.append("no threshold keeps the dismissed true-correction share within beta, so nothing is dismissed")
    return {
        "alpha": alpha, "beta": beta, "t_high": t_high, "auto_accepted": detail,
        "t_high_by_upper_bound": t_high_by_bound, "auto_accepted_by_upper_bound": detail_by_bound,
        "t_low": t_low, "dismissed": dismissed, "notes": notes,
    }


# ---- the curve ---------------------------------------------------------------------------------

def _counts(items: list[dict], t_high, t_low) -> dict:
    outcomes = [(_outcome(i["p"], i["forced_review"], t_high, t_low), i["label"]) for i in items]
    accepted = [label for outcome, label in outcomes if outcome == "auto_accepted"]
    wrong = accepted.count(0)
    return {
        "t_high": t_high,
        "below_t_low": t_low is not None and t_high <= t_low,  # such a row would accept and dismiss the same pairs
        "auto_accepted": len(accepted),
        "needs_review": sum(o == "needs_review" for o, _ in outcomes),
        "no_action": sum(o == "no_action" for o, _ in outcomes),
        "coverage": (len(accepted) + sum(o == "no_action" for o, _ in outcomes)) / len(items) if items else None,
        "wrong_link_share": wrong / len(accepted) if accepted else None,
        "wrong_link_upper": clopper_pearson_upper(wrong, len(accepted)),
        "missed_corrections_dismissed": sum(o == "no_action" and label == 1 for o, label in outcomes),
    }


def risk_coverage_curve(scored: list[dict], *, t_low, grid: int = CURVE_POINTS) -> list[dict]:
    """One row per t_high on an even grid from 0 to 1: how much is decided automatically, and at what risk.

    Rows at or below t_low are marked below_t_low and keep their counts as computed.
    """
    return [_counts(scored, step / (grid - 1), t_low) for step in range(grid)]


# ---- the report --------------------------------------------------------------------------------

def _interval(items: list[dict], statistic, seed: int) -> dict:
    low, high = metrics.bootstrap_interval(
        items, statistic, n_resamples=N_RESAMPLES, seed=seed, cluster=lambda item: item["new_record_id"],
    )
    return {"value": statistic(items), "low": low, "high": high}


def _share(numerator, denominator):
    def statistic(sample):
        pool = [i for i in sample if denominator(i)]
        return sum(numerator(i) for i in pool) / len(pool) if pool else None
    return statistic


def _outcome_report(items: list[dict], seed: int) -> dict:
    """Coverage, review load, wrong-link share and false-link rate for items that each carry an outcome."""
    def is_(outcome):
        return lambda i: i["outcome"] == outcome

    wrong_link = lambda i: i["outcome"] == "auto_accepted" and i["label"] == 0
    return {
        "n": len(items),
        "outcome_counts": dict(sorted(Counter(i["outcome"] for i in items).items())),
        "coverage": _interval(items, _share(lambda i: i["outcome"] != "needs_review", lambda i: True), seed),
        "review_load": _interval(items, _share(is_("needs_review"), lambda i: True), seed),
        "wrong_link_share": _interval(items, _share(lambda i: i["label"] == 0, is_("auto_accepted")), seed),
        # A false link hides a valid report: wrong links over ALL negatives, the number alpha bounds indirectly.
        "false_link_rate": _interval(items, _share(wrong_link, lambda i: i["label"] == 0), seed),
    }


def handweighted_outcome(row: dict) -> str:
    """What the old hand-weighted score routes this pair to at the staging threshold, from the row's own fields.

    Simpler than the bench's full baseline (no cascade screen, vote split or top-candidate rule), by design:
    it compares the two confidences on the same pairs, not the two whole systems.
    """
    flags = row["features"]
    label = next((name for name, flag in feature_lib._LABEL_FEATURE.items() if flags[flag]), "no_conflict")
    classification = {"label": label, "parse_failed": bool(flags["llm_parse_failed"])}
    return route(None, row["handweighted_confidence"], HANDWEIGHTED_THRESHOLD, classification)


def policy_report(scored: list[dict], *, alpha: float, beta: float, seed: int) -> dict:
    """Chosen thresholds, the risk-coverage curve and the outcomes at those thresholds with bootstrap intervals.

    Intervals resample whole new reports, since a report's positive and negatives share its text. When items
    carry a handweighted_outcome the same numbers are given for the old routing on the same pairs.

    PROPOSAL: as_staging_scores_them repeats the outcomes at the chosen thresholds for rank-1 pairs alone, the
    only pairs staging scores. The thresholds and the curve still come from all pairs.
    """
    thresholds = choose_thresholds(scored, alpha=alpha, beta=beta)
    t_high, t_low = thresholds["t_high"], thresholds["t_low"]
    chosen = [{**i, "outcome": _outcome(i["p"], i["forced_review"], t_high, t_low)} for i in scored]
    old = [{**i, "outcome": i["handweighted_outcome"]} for i in scored if "handweighted_outcome" in i]
    return {
        "thresholds": thresholds,
        "curve": risk_coverage_curve(scored, t_low=t_low),
        "at_thresholds": _outcome_report(chosen, seed),
        "as_staging_scores_them": _outcome_report([i for i in chosen if i["candidate_rank"] == 1], seed),
        "handweighted": {"threshold": HANDWEIGHTED_THRESHOLD, **_outcome_report(old, seed)} if old else None,
    }


# ---- the command -------------------------------------------------------------------------------

def scored_items(model: dict, rows: list[dict]) -> list[dict]:
    """One scored item per feature row: the calibrated p, and whether the model's own answer forces a review."""
    return [
        {
            "p": predict(model, row["features"]), "label": row["label"], "new_record_id": row["new_record_id"],
            "candidate_rank": row["features"]["candidate_rank"],
            "forced_review": bool(row["features"]["llm_contradicts"] or row["features"]["llm_parse_failed"]),
            "handweighted_outcome": handweighted_outcome(row),
        }
        for row in rows
    ]


def run_policy(model_path, bench, predictions, *, alpha, beta, out, seed=DEFAULT_SEED) -> dict:
    _, manifest, manifest_path = load_bench(bench)
    if manifest["split"] == "test":
        raise TestSplitLockedError(f"{Path(bench).name} is the held-out test split; the policy never reads it")
    model = json.loads(Path(model_path).read_text(encoding="utf-8"))
    if model["masking"] != manifest["masking"]:
        raise ValueError(f"the model was fitted on {model['masking']} text but the bench is {manifest['masking']}")
    rows, skipped = feature_lib.bench_feature_rows(bench, predictions)
    report = policy_report(scored_items(model, rows), alpha=alpha, beta=beta, seed=seed)
    meta = make_meta(bench, manifest_path, manifest, seed=seed)
    meta.update({
        "model_file": Path(model_path).name, "model_version": model["version"],
        "alpha": {"value": alpha, "status": "proposal"}, "beta": {"value": beta, "status": "proposal"},
        "predictions_file": Path(predictions).name, "pairs_without_prediction": skipped, "n_rows": len(rows),
    })
    result = {"meta": meta, **report}
    write_json(out, result)
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for flag in ("model", "bench", "predictions", "out"):
        parser.add_argument(f"--{flag}", required=True)
    parser.add_argument("--alpha", type=float, required=True, help=f"proposal {ALPHA_PROPOSAL}; Shahmeer decides")
    parser.add_argument("--beta", type=float, required=True, help=f"proposal {BETA_PROPOSAL}; Shahmeer decides")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        run_policy(
            args.model, args.bench, args.predictions, alpha=args.alpha, beta=args.beta, out=args.out, seed=args.seed,
        )
    except (TestSplitLockedError, ValueError) as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2
    print(f"wrote the policy report to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
