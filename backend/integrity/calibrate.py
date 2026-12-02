"""Fit the calibrated confidence: a logistic regression on the pair features, scored against the hand-weighted one.

Run from backend/:
  python -m integrity.calibrate --fit-bench B23 --fit-predictions P23 --select-bench B24 --select-predictions P24 \
      --version integrity-logreg-v1 --out-dir integrity/bench/results

The fit split trains, the select split picks the regularisation and reports every number; the held-out test
year is refused with no way around it. Serving (predict) is standard library only; the fitter is offline.
"""
from __future__ import annotations

import argparse
import bisect
import json
import math
import sys
from pathlib import Path

from integrity.bench import run as bench_run
from integrity import features as feature_lib
from integrity.bench import metrics
from integrity.bench.build import DEFAULT_SEED
from integrity.bench.run import (
    N_RESAMPLES, TestSplitLockedError, _interval, _new_report, git_state, load_bench, make_meta, write_json,
)

CONTINUOUS = (
    "containment", "jaccard", "shared_tokens_log", "submission_gap_log", "candidate_rank", "n_candidates_log",
    "llm_vote_agreement",
)
L2_GRID = (0.001, 0.01, 0.1, 1.0, 10.0, 100.0)
# name -> (use, include_rank). PROPOSAL: the primary fit is "both" without candidate_rank (see feature_names);
# "both_with_rank" is the guide's full list, kept as a row so the leak's size is on record.
ABLATION_FITS = {
    "features": ("features", False), "model": ("model", False), "both": ("both", False), "both_with_rank": ("both", True),
}
N_BINS = 10
_P_CLIP = 1e-12
_MAX_ITERATIONS = 100
_TOLERANCE = 1e-9


class CalibrationRefusedError(ValueError):
    """The two benches or their predictions cannot be fitted and scored together."""


# ---- fitting ---------------------------------------------------------------------------------

def sigmoid(z: float) -> float:
    """Logistic function that cannot overflow for large |z|."""
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


def standardisation(rows: list[dict], names: list[str]) -> tuple[list[float], list[float]]:
    """(mean, scale) per feature from the FIT rows only; binary features keep 0 and 1 so serving has one formula.

    Scale is the population standard deviation, or 1.0 when the feature does not vary.
    """
    mean, scale = [], []
    for name in names:
        if name not in CONTINUOUS:
            mean.append(0.0)
            scale.append(1.0)
            continue
        values = [row["features"][name] for row in rows]
        mu = sum(values) / len(values)
        std = math.sqrt(sum((v - mu) ** 2 for v in values) / len(values))
        mean.append(mu)
        scale.append(std if std > 0 else 1.0)
    return mean, scale


def _solve(matrix: list[list[float]], rhs: list[float]) -> list[float]:
    """Gaussian elimination with partial pivoting; the Newton system is small (about 23 unknowns)."""
    n = len(rhs)
    a = [row[:] + [rhs[i]] for i, row in enumerate(matrix)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(a[r][col]))
        if abs(a[pivot][col]) < 1e-300:
            raise ArithmeticError("singular system in the logistic fit")
        a[col], a[pivot] = a[pivot], a[col]
        for r in range(col + 1, n):
            factor = a[r][col] / a[col][col]
            for c in range(col, n + 1):
                a[r][c] -= factor * a[col][c]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (a[r][n] - sum(a[r][c] * x[c] for c in range(r + 1, n))) / a[r][r]
    return x


def fit_logistic(X: list[list[float]], y: list[int], *, l2: float) -> tuple[list[float], float, bool, int]:
    """L2-regularised logistic regression by Newton's method (IRLS); returns (coef, intercept, converged, iterations).

    Minimises  (1/n) * sum_i logloss_i  +  (l2 / (2n)) * sum_j coef_j^2,  which is the sum of log losses plus
    (l2 / 2) * ||coef||^2 divided by n. The intercept is not penalised. Stops when the largest Newton step is
    below a tolerance (converged) or after 100 iterations. Deterministic: no randomness, rows used in the order given.
    """
    n, k = len(X), len(X[0])
    if len(set(y)) < 2:
        raise ValueError("a logistic fit needs both classes in the fit split")
    w = [0.0] * (k + 1)  # w[0] is the intercept
    converged = False
    for iterations in range(1, _MAX_ITERATIONS + 1):
        grad = [0.0] * (k + 1)
        hess = [[0.0] * (k + 1) for _ in range(k + 1)]
        for xi, yi in zip(X, y):
            p = sigmoid(w[0] + sum(wj * xj for wj, xj in zip(w[1:], xi)))
            err, weight = p - yi, p * (1.0 - p)
            z = [1.0, *xi]
            for a in range(k + 1):
                grad[a] += err * z[a]
                if weight:
                    za = weight * z[a]
                    for b in range(a + 1):
                        hess[a][b] += za * z[b]
        for a in range(1, k + 1):
            grad[a] += l2 * w[a]
            hess[a][a] += l2
        for a in range(k + 1):
            for b in range(a):
                hess[b][a] = hess[a][b]
        step = _solve(hess, grad)
        w = [wj - sj for wj, sj in zip(w, step)]
        if max(abs(s) for s in step) < _TOLERANCE:
            converged = True
            break
    return w[1:], w[0], converged, iterations


def _standardised(rows: list[dict], names: list[str], mean: list[float], scale: list[float]) -> list[list[float]]:
    return [
        [(v - m) / s for v, m, s in zip(feature_lib.vector(row["features"], names), mean, scale)] for row in rows
    ]


def fit_model(fit_rows: list[dict], names: list[str], *, l2: float) -> dict:
    """The serving dict for one fit; every statistic comes from the fit rows."""
    mean, scale = standardisation(fit_rows, names)
    coef, intercept, converged, iterations = fit_logistic(
        _standardised(fit_rows, names, mean, scale), [r["label"] for r in fit_rows], l2=l2,
    )
    return {
        "feature_names": list(names), "mean": mean, "scale": scale, "coef": coef, "intercept": intercept,
        "l2": l2, "isotonic": None, "converged": converged, "iterations": iterations,
    }


# ---- serving ---------------------------------------------------------------------------------

def predict(model: dict, features: dict) -> float:
    """Calibrated probability that this pair is a real supersession: sigmoid of the standardised linear score.

    One formula for every feature, since binary features were stored with mean 0 and scale 1. An isotonic block,
    when present, maps that probability onto its observed rate.
    """
    z = model["intercept"] + sum(
        c * (features[name] - m) / s
        for name, c, m, s in zip(model["feature_names"], model["coef"], model["mean"], model["scale"])
    )
    p = sigmoid(z)
    return apply_isotonic(model["isotonic"], p) if model.get("isotonic") else p


def fit_isotonic(scores: list[float], labels: list[int]) -> dict:
    """Pool-adjacent-violators on (score, label): the best non-decreasing step function of the score.

    Equal scores are pooled first, so one score never gets two values. Breakpoint x is the lowest score of
    a block; y is the block's observed positive rate. It is fitted on the same rows as the logistic model, so it is
    an in-sample correction, not a held-out one.
    """
    by_score: dict[float, list[int]] = {}
    for score, label in zip(scores, labels):
        by_score.setdefault(score, []).append(label)
    blocks = []  # [lowest score, positives, count]
    for score in sorted(by_score):
        blocks.append([score, sum(by_score[score]), len(by_score[score])])
        while len(blocks) > 1 and blocks[-2][1] / blocks[-2][2] > blocks[-1][1] / blocks[-1][2]:
            low, pos, count = blocks.pop()
            blocks[-1][1] += pos
            blocks[-1][2] += count
    return {"x": [b[0] for b in blocks], "y": [b[1] / b[2] for b in blocks]}


def apply_isotonic(block: dict, score: float) -> float:
    """The value of the last breakpoint at or below the score; a score below every breakpoint takes the first value."""
    index = bisect.bisect_right(block["x"], score) - 1
    return block["y"][max(index, 0)]


# ---- metrics ---------------------------------------------------------------------------------

def reliability_bins(p: list[float], y: list[int]) -> list[dict]:
    """Ten equal-width bins on [0, 1] (1.0 falls in the last); empty bins keep their edges and report None."""
    cells: list[list[tuple[float, int]]] = [[] for _ in range(N_BINS)]
    for pi, yi in zip(p, y):
        cells[min(int(pi * N_BINS), N_BINS - 1)].append((pi, yi))
    return [
        {
            "bin_low": b / N_BINS, "bin_high": (b + 1) / N_BINS, "n": len(cell),
            "mean_p": sum(c[0] for c in cell) / len(cell) if cell else None,
            "observed_rate": sum(c[1] for c in cell) / len(cell) if cell else None,
        }
        for b, cell in enumerate(cells)
    ]


def expected_calibration_error(p: list[float], y: list[int]):
    """Bin-count-weighted mean gap between predicted and observed rate over ten equal-width bins."""
    if not p:
        return None
    return sum(b["n"] * abs(b["mean_p"] - b["observed_rate"]) for b in reliability_bins(p, y) if b["n"]) / len(p)


def brier_score(p: list[float], y: list[int]):
    return sum((pi - yi) ** 2 for pi, yi in zip(p, y)) / len(p) if p else None


def log_loss(p: list[float], y: list[int]):
    """Mean negative log likelihood, with p clipped away from 0 and 1 so a confident miss is large but finite."""
    if not p:
        return None
    clipped = [min(max(pi, _P_CLIP), 1 - _P_CLIP) for pi in p]
    return -sum(math.log(c if yi else 1 - c) for c, yi in zip(clipped, y)) / len(p)


def average_precision(p: list[float], y: list[int]):
    """Area under the precision-recall curve as the sum over distinct scores of (recall gain) x (precision there).

    Pairs with equal scores enter together, so the value does not depend on their order. None without positives.
    """
    positives = sum(y)
    if not positives:
        return None
    order = sorted(set(p), reverse=True)
    tp = seen = 0
    total = 0.0
    for score in order:
        group = [yi for pi, yi in zip(p, y) if pi == score]
        gain = sum(group)
        tp += gain
        seen += len(group)
        total += (gain / positives) * (tp / seen)
    return total


_METRICS = {
    "ece": expected_calibration_error, "brier": brier_score, "log_loss": log_loss,
    "average_precision": average_precision,
}


def _on_items(metric, key="p"):
    return lambda items: metric([i[key] for i in items], [i["label"] for i in items])


def _metric_block(items: list[dict], seed: int) -> dict:
    block = {name: _interval(items, _on_items(metric), seed) for name, metric in _METRICS.items()}
    block["reliability"] = reliability_bins([i["p"] for i in items], [i["label"] for i in items])
    block["n"] = len(items)
    # Intervals resample new reports, so a chart must say how many there were, not only how many pairs.
    block["n_reports"] = len({_new_report(i) for i in items})
    block["resamples"] = bench_run.N_RESAMPLES  # read at call time: the count _interval actually used
    return block


def evaluate(rows: list[dict], score_fn, seed: int) -> dict:
    """Every metric with a cluster-bootstrap interval, for one scoring function on one set of rows.

    PROPOSAL: a second block, as_staging_scores_them, repeats it on the rank-1 pairs alone, because staging
    scores only the top candidate; the benchmark's other pairs are never seen there.
    """
    items = [
        {"pair_id": r["pair_id"], "label": r["label"], "p": score_fn(r), "candidate_rank": r["features"]["candidate_rank"]}
        for r in rows
    ]
    result = _metric_block(items, seed)
    result["as_staging_scores_them"] = _metric_block([i for i in items if i["candidate_rank"] == 1], seed)
    return result


# ---- choosing and comparing ------------------------------------------------------------------

def select_l2(fit_rows: list[dict], select_rows: list[dict], names: list[str]) -> tuple[dict, list[dict]]:
    """Fit once per L2_GRID value on the fit split; keep the lowest select-split log loss (ties go to the larger l2)."""
    y = [r["label"] for r in select_rows]
    grid, best, best_loss = [], None, None
    for l2 in L2_GRID:
        model = fit_model(fit_rows, names, l2=l2)
        loss = log_loss([predict(model, r["features"]) for r in select_rows], y)
        grid.append({"l2": l2, "select_log_loss": loss, "converged": model["converged"], "iterations": model["iterations"]})
        if best_loss is None or loss <= best_loss:
            best, best_loss = model, loss
    return best, grid


def _paired_difference(items: list[dict], metric, seed: int) -> dict:
    """metric(p_b) - metric(p_a) on one shared bootstrap resample, so the difference interval is paired."""
    def statistic(sample):
        a = metric([i["p_a"] for i in sample], [i["label"] for i in sample])
        b = metric([i["p_b"] for i in sample], [i["label"] for i in sample])
        return b - a
    low, high = metrics.bootstrap_interval(items, statistic, n_resamples=N_RESAMPLES, seed=seed, cluster=_new_report)
    return {"value": statistic(items), "low": low, "high": high}


def _paired(select_rows: list[dict], scores: dict, a: str, b: str) -> list[dict]:
    return [
        {"pair_id": r["pair_id"], "label": r["label"], "p_a": pa, "p_b": pb}
        for r, pa, pb in zip(select_rows, scores[a], scores[b])
    ]


def ablation(fit_rows: list[dict], select_rows: list[dict], masking: str, seed: int) -> dict:
    """Does the model's label add anything to the features alone? Numbers only; whether it stays is Shahmeer's call.

    Also does the rank feature add anything, which would show how much of the fit is the benchmark's construction.
    """
    fitted, scores = {}, {}
    for name, (use, include_rank) in ABLATION_FITS.items():
        model, grid = select_l2(fit_rows, select_rows, feature_lib.feature_names(masking, use, include_rank=include_rank))
        scores[name] = [predict(model, r["features"]) for r in select_rows]
        items = [{"pair_id": r["pair_id"], "label": r["label"], "p": p} for r, p in zip(select_rows, scores[name])]
        fitted[name] = {
            "l2": model["l2"], "n_features": len(model["feature_names"]),
            "log_loss": _interval(items, _on_items(log_loss), seed),
            "brier": _interval(items, _on_items(brier_score), seed),
        }

    def difference(a: str, b: str) -> dict:
        pairs = _paired(select_rows, scores, a, b)
        return {"log_loss": _paired_difference(pairs, log_loss, seed), "brier": _paired_difference(pairs, brier_score, seed)}

    both_minus_features = difference("features", "both")
    high = both_minus_features["log_loss"]["high"]
    return {
        "uses": fitted, "both_minus_features": both_minus_features,
        "both_beats_features_beyond_noise": high is not None and high < 0,
        "both_with_rank_minus_both": difference("both", "both_with_rank"), "n": len(select_rows),
    }


# ---- model <-> table row ---------------------------------------------------------------------

_JSON_COLUMNS = ("feature_names", "mean", "scale", "coef", "trained_on", "selected_on", "metrics")
_PROVENANCE = ("git_commit", "git_dirty", "seed", "converged", "iterations")  # no column of their own: kept in metrics


def model_to_row(model: dict):
    """The table row for a model dict. The row has no isotonic column, so a model that carries one is refused."""
    from db.models.integrity import CalibrationModel

    if model.get("isotonic"):
        raise ValueError("the table stores the logistic model only; keep the isotonic block in the calibration file")
    values = {name: json.dumps(model[name], sort_keys=True) for name in _JSON_COLUMNS}
    provenance = {name: model[name] for name in _PROVENANCE}
    values["metrics"] = json.dumps({**model["metrics"], "provenance": provenance}, sort_keys=True)
    return CalibrationModel(
        version=model["version"], intercept=model["intercept"], l2=model["l2"], masking=model["masking"],
        prompt_version=model["prompt_version"], **values,
    )


def row_to_model(row) -> dict:
    model = {name: json.loads(getattr(row, name)) for name in _JSON_COLUMNS}
    model.update(model["metrics"].pop("provenance"))
    for name in ("version", "intercept", "l2", "masking", "prompt_version"):
        model[name] = getattr(row, name)
    model["isotonic"] = None
    return model


# ---- the command -----------------------------------------------------------------------------

def _read_inputs(bench, predictions) -> dict:
    """Rows for one split plus everything needed to say where they came from; refuses the held-out test year."""
    _, manifest, manifest_path = load_bench(bench)
    if manifest["split"] == "test":
        raise TestSplitLockedError(f"{Path(bench).name} is the held-out test split; calibration never reads it")
    rows, skipped = feature_lib.bench_feature_rows(bench, predictions)
    predictions = Path(predictions)
    config = json.loads(predictions.with_name(predictions.name + ".config.json").read_text(encoding="utf-8"))
    return {
        "rows": rows, "skipped": skipped, "manifest": manifest, "manifest_path": manifest_path, "bench": Path(bench),
        "predictions": predictions, "config": config,
    }


def _provenance(inputs: dict) -> dict:
    return {
        "bench_file": inputs["bench"].name, "bench_sha256": inputs["config"]["bench_sha256"],
        "split": inputs["manifest"]["split"], "year": inputs["manifest"]["year"],
        "predictions_file": inputs["predictions"].name, "predictions_config": inputs["config"],
        "pairs_without_prediction": inputs["skipped"], "n_rows": len(inputs["rows"]),
    }


def run_calibration(fit_bench, fit_predictions, select_bench, select_predictions, *, version, out_dir, seed=DEFAULT_SEED) -> dict:
    fit, select = _read_inputs(fit_bench, fit_predictions), _read_inputs(select_bench, select_predictions)
    masking = select["manifest"]["masking"]
    if fit["manifest"]["masking"] != masking:
        raise CalibrationRefusedError("the fit and select benches use different maskings")
    if (fit["config"]["model"], fit["config"]["prompt"]) != (select["config"]["model"], select["config"]["prompt"]):
        raise CalibrationRefusedError("the fit and select predictions come from different models or prompts")
    fit_rows, select_rows = fit["rows"], select["rows"]

    # PROPOSAL: the logistic fit on features and the model's label, without candidate_rank, is "the" model;
    # Shahmeer decides which variant ships.
    model, grid = select_l2(fit_rows, select_rows, feature_lib.feature_names(masking, "both", include_rank=False))
    scores = [predict(model, r["features"]) for r in fit_rows]
    isotonic_model = {**model, "isotonic": fit_isotonic(scores, [r["label"] for r in fit_rows])}

    handweighted = evaluate(select_rows, lambda r: r["handweighted_confidence"], seed)
    logistic = evaluate(select_rows, lambda r: predict(model, r["features"]), seed)
    isotonic = evaluate(select_rows, lambda r: predict(isotonic_model, r["features"]), seed)

    meta = make_meta(select["bench"], select["manifest_path"], select["manifest"], seed=seed)
    meta.update({
        "fit": make_meta(fit["bench"], fit["manifest_path"], fit["manifest"], seed=seed),
        "fit_predictions": _provenance(fit), "select_predictions": _provenance(select), "l2_grid": list(L2_GRID),
    })
    calibration = {
        "meta": meta, "handweighted": handweighted, "logistic": logistic, "isotonic": isotonic,
        "isotonic_block": isotonic_model["isotonic"], "isotonic_fitted_in_sample": True, "grid": grid,
        "selected_l2": model["l2"],
    }
    study = {"meta": meta, **ablation(fit_rows, select_rows, masking, seed)}
    served = {
        "version": version, **model, "git_commit": meta["git_commit"], "git_dirty": meta["git_dirty"], "seed": seed,
        "trained_on": _provenance(fit), "selected_on": _provenance(select), "masking": masking,
        "prompt_version": select["config"]["prompt"],
        "metrics": {"select_logistic": logistic, "select_handweighted": handweighted},
    }
    stem = f"{select['manifest']['year']}_{masking}"
    out_dir = Path(out_dir)
    write_json(out_dir / f"calibration_{stem}.json", calibration)
    write_json(out_dir / f"ablation_{stem}.json", study)
    write_json(out_dir / f"{version}.json", served)
    return {"calibration": calibration, "ablation": study, "model": served}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for flag in ("fit-bench", "fit-predictions", "select-bench", "select-predictions", "version", "out-dir"):
        parser.add_argument(f"--{flag}", required=True)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        run_calibration(
            args.fit_bench, args.fit_predictions, args.select_bench, args.select_predictions,
            version=args.version, out_dir=args.out_dir, seed=args.seed,
        )
    except (TestSplitLockedError, ValueError) as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2
    commit, dirty = git_state()
    print(f"wrote calibration, ablation and model files to {args.out_dir} (commit {commit[:10]}, dirty={dirty})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
