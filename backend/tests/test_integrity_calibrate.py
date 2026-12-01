import hashlib
import json
import math

import pytest

from db.models import Base
from integrity import calibrate
from integrity.calibrate import (
    CONTINUOUS, L2_GRID, ablation, apply_isotonic, average_precision, brier_score, evaluate,
    expected_calibration_error, fit_isotonic, fit_logistic, fit_model, log_loss, main, model_to_row, predict,
    reliability_bins, row_to_model, select_l2, standardisation,
)
from integrity.features import feature_names
from tests.integrity_fixtures import write_split

def toy_rows(n=40, flip=()):
    """Rows with one continuous and one binary feature; label follows `containment` unless the index is in flip."""
    rows = []
    for i in range(n):
        label = int(i % 2 == 0)
        label = 1 - label if i in flip else label
        rows.append({
            "pair_id": f"N{i // 2}|P{i}", "label": label, "handweighted_confidence": 0.5,
            "features": {
                "containment": 0.9 - 0.8 * (i % 2) + 0.01 * (i % 5), "same_part": float(i % 3 == 0),
                "candidate_rank": 2.0 if i % 3 == 0 else 1.0,
            },
        })
    return rows


def test_separable_set_gives_near_one_and_zero():
    rows = toy_rows()
    model = fit_model(rows, ["containment", "same_part"], l2=0.01)
    assert predict(model, {"containment": 0.9, "same_part": 0.0}) > 0.99
    assert predict(model, {"containment": 0.1, "same_part": 0.0}) < 0.01


def test_fit_matches_hand_checked_one_feature_case():
    # Unpenalised maximum likelihood on a 2x2 table is the log odds of each cell.
    X = [[0.0]] * 4 + [[1.0]] * 4
    y = [1, 0, 0, 0, 1, 1, 1, 0]
    coef, intercept, _, _ = fit_logistic(X, y, l2=0.0)
    assert intercept == pytest.approx(math.log(0.25 / 0.75), abs=1e-6)
    assert coef[0] == pytest.approx(math.log(0.75 / 0.25) - math.log(0.25 / 0.75), abs=1e-6)


def test_fit_needs_both_classes_and_is_deterministic():
    with pytest.raises(ValueError):
        fit_logistic([[0.0], [1.0]], [1, 1], l2=1.0)
    rows = toy_rows(flip=(3, 8))
    first = fit_model(rows, ["containment", "same_part"], l2=1.0)
    assert fit_model(rows, ["containment", "same_part"], l2=1.0) == first


def test_penalty_shrinks_the_coefficient_but_not_the_intercept_term():
    X = [[-1.0], [-0.5], [0.5], [1.0], [-0.2], [0.3]]
    y = [0, 0, 1, 1, 1, 0]
    weak, *_ = fit_logistic(X, y, l2=0.001)
    strong, *_ = fit_logistic(X, y, l2=100.0)
    assert abs(strong[0]) < abs(weak[0])


def test_fit_reports_whether_newton_converged_and_in_how_many_steps(monkeypatch):
    X, y = [[-1.0], [-0.5], [0.5], [1.0], [-0.2], [0.3]], [0, 0, 1, 1, 1, 0]
    _, _, converged, iterations = fit_logistic(X, y, l2=1.0)
    assert converged is True and 1 <= iterations < 100
    monkeypatch.setattr(calibrate, "_MAX_ITERATIONS", 1)
    _, _, converged, iterations = fit_logistic(X, y, l2=1.0)
    assert converged is False and iterations == 1
    model = fit_model(toy_rows(), ["containment", "same_part"], l2=1.0)
    assert model["converged"] is False and model["iterations"] == 1
    _, grid = select_l2(toy_rows(), toy_rows(30), ["containment", "same_part"])
    assert all(g["converged"] is False and g["iterations"] == 1 for g in grid)


def test_predict_equals_the_formula_by_hand():
    model = {
        "feature_names": ["a", "b"], "mean": [2.0, 0.0], "scale": [4.0, 1.0], "coef": [0.5, -1.0],
        "intercept": 0.25, "isotonic": None,
    }
    z = 0.25 + 0.5 * (6.0 - 2.0) / 4.0 - 1.0 * 1.0
    assert predict(model, {"a": 6.0, "b": 1.0}) == pytest.approx(1 / (1 + math.exp(-z)))
    assert predict({**model, "intercept": -1000.0}, {"a": 6.0, "b": 1.0}) == 0.0  # no overflow


def test_standardisation_uses_fit_rows_only_and_binary_stay_raw():
    fit = [{"features": {"containment": v, "same_part": 1.0}} for v in (0.2, 0.4, 0.6)]
    mean, scale = standardisation(fit, ["containment", "same_part"])
    assert mean[0] == pytest.approx(0.4) and scale[0] == pytest.approx(math.sqrt((0.04 + 0 + 0.04) / 3))
    assert (mean[1], scale[1]) == (0.0, 1.0)
    assert standardisation([{"features": {"containment": 0.5}}] * 3, ["containment"]) == ([0.5], [1.0])
    assert "same_part" not in CONTINUOUS and "llm_vote_agreement" in CONTINUOUS


def test_isotonic_is_monotone_and_matches_a_hand_example():
    block = fit_isotonic([0.1, 0.2, 0.3, 0.4, 0.5], [0, 1, 0, 1, 1])
    # 0.2 and 0.3 violate (1 then 0) and pool to 0.5.
    assert block == {"x": [0.1, 0.2, 0.4, 0.5], "y": [0.0, 0.5, 1.0, 1.0]}
    assert block["y"] == sorted(block["y"])
    assert apply_isotonic(block, 0.25) == 0.5 and apply_isotonic(block, 0.4) == 1.0
    assert apply_isotonic(block, 0.0) == 0.0 and apply_isotonic(block, 0.99) == 1.0


def test_isotonic_pools_tied_scores_and_serves_on_top_of_the_logistic():
    assert fit_isotonic([0.5, 0.5, 0.5, 0.9], [1, 0, 0, 1]) == {"x": [0.5, 0.9], "y": [1 / 3, 1.0]}
    model = {
        "feature_names": ["a"], "mean": [0.0], "scale": [1.0], "coef": [1.0], "intercept": 0.0,
        "isotonic": {"x": [0.0, 0.5], "y": [0.1, 0.9]},
    }
    assert predict(model, {"a": 0.0}) == 0.9 and predict(model, {"a": -3.0}) == 0.1


def test_metrics_on_hand_examples():
    p, y = [0.1, 0.9, 0.8, 0.3], [0, 1, 0, 1]
    assert brier_score(p, y) == pytest.approx((0.01 + 0.01 + 0.64 + 0.49) / 4)
    assert log_loss(p, y) == pytest.approx(-(math.log(0.9) + math.log(0.9) + math.log(0.2) + math.log(0.3)) / 4)
    assert log_loss([0.0, 1.0], [1, 0]) == pytest.approx(-math.log(1e-12))
    # bins: 0.1 -> [0.1,0.2) alone, 0.3 -> [0.3,0.4), 0.8 and 0.9 each in their own bin: gaps 0.1, 0.7, 0.8, 0.1
    assert expected_calibration_error(p, y) == pytest.approx((0.1 + 0.7 + 0.8 + 0.1) / 4)
    assert expected_calibration_error([0.55, 0.55], [1, 0]) == pytest.approx(0.05)
    # ranked: 0.9(+) 0.8(-) 0.3(+) 0.1(-): precision 1 at recall 1/2, 2/3 at recall 1
    assert average_precision(p, y) == pytest.approx(0.5 * 1.0 + 0.5 * (2 / 3))
    assert average_precision([0.5, 0.5], [1, 0]) == pytest.approx(0.5)
    assert average_precision([0.5], [0]) is None


def test_reliability_bins_shape_and_top_edge():
    bins = reliability_bins([0.05, 0.07, 1.0], [0, 1, 1])
    assert len(bins) == 10 and bins[0]["n"] == 2 and bins[0]["observed_rate"] == 0.5
    assert bins[9]["n"] == 1 and bins[9]["bin_low"] == 0.9 and bins[5]["mean_p"] is None
    assert set(bins[0]) == {"bin_low", "bin_high", "n", "mean_p", "observed_rate"}


def test_evaluate_reports_intervals_and_is_reproducible():
    rows = toy_rows()
    model = fit_model(rows, ["containment", "same_part"], l2=1.0)
    first = evaluate(rows, lambda r: predict(model, r["features"]), seed=7)
    assert first == evaluate(rows, lambda r: predict(model, r["features"]), seed=7)
    assert first["n"] == len(rows) and len(first["reliability"]) == 10
    for name in ("ece", "brier", "log_loss", "average_precision"):
        assert set(first[name]) == {"value", "low", "high"} and first[name]["low"] <= first[name]["high"]
    assert evaluate(rows, lambda r: r["handweighted_confidence"], seed=7)["brier"]["value"] == pytest.approx(0.25)


def test_evaluate_adds_a_block_for_the_pairs_staging_would_score():
    rows = toy_rows(30)
    result = evaluate(rows, lambda r: r["handweighted_confidence"], seed=7)
    block = result["as_staging_scores_them"]
    assert result["n"] == 30 and block["n"] == sum(r["features"]["candidate_rank"] == 1 for r in rows) == 20
    assert "as_staging_scores_them" not in block and set(block) == {"ece", "brier", "log_loss", "average_precision", "reliability", "n", "n_reports", "resamples"}
    assert block["brier"]["value"] == pytest.approx(0.25)
    none_at_one = [{**r, "features": {**r["features"], "candidate_rank": 3.0}} for r in rows]
    assert evaluate(none_at_one, lambda r: 0.5, seed=7)["as_staging_scores_them"]["n"] == 0


def rank_leaks_rows(n, masking="M2"):
    """Every feature at zero, except that candidate_rank alone says the label: rank 1 is a positive, rank 2 is not."""
    from integrity.features import FEATURES

    rows = []
    for i in range(n):
        label = i % 2
        rows.append({
            "pair_id": f"N{i // 2}|P{i}", "label": label, "handweighted_confidence": 0.5,
            "features": {**{name: 0.0 for name in FEATURES}, "candidate_rank": 1.0 if label else 2.0},
        })
    return rows


def test_the_rank_feature_is_out_of_the_fit_unless_asked_for_and_the_ablation_shows_what_it_does():
    fit, select = rank_leaks_rows(60), rank_leaks_rows(40)
    result = ablation(fit, select, "M2", seed=3)
    assert set(result["uses"]) == {"features", "model", "both", "both_with_rank"}
    plain, ranked = result["uses"]["both"], result["uses"]["both_with_rank"]
    assert ranked["n_features"] == plain["n_features"] + 1
    assert ranked["n_features"] == len(feature_names("M2", "both", include_rank=True))
    assert ranked["log_loss"]["value"] < plain["log_loss"]["value"] / 10  # rank alone separates the classes
    difference = result["both_with_rank_minus_both"]
    assert set(difference) == {"log_loss", "brier"}
    assert difference["log_loss"]["value"] == pytest.approx(ranked["log_loss"]["value"] - plain["log_loss"]["value"])
    assert difference["brier"]["value"] == pytest.approx(ranked["brier"]["value"] - plain["brier"]["value"])


def test_grid_picks_the_lowest_select_log_loss_with_ties_to_larger_l2():
    fit, select = toy_rows(40, flip=(3, 8, 12)), toy_rows(30, flip=(5, 10))
    names = ["containment", "same_part"]
    best, grid = select_l2(fit, select, names)
    assert [g["l2"] for g in grid] == list(L2_GRID)
    lowest = min(g["select_log_loss"] for g in grid)
    assert best["l2"] == max(g["l2"] for g in grid if g["select_log_loss"] == lowest)


def test_ablation_has_the_four_uses_and_the_paired_difference(monkeypatch):
    def rows(n, flip):
        out = toy_rows(n, flip)
        for r in out:
            r["features"]["llm_supersedes"] = float(r["label"])
        return out

    fit, select = rows(40, (3, 8)), rows(30, (5,))
    names = {"features": ["containment"], "model": ["llm_supersedes"], "both": ["containment", "llm_supersedes"]}
    monkeypatch.setattr(
        calibrate.feature_lib, "feature_names",
        lambda masking, use, include_rank=False: names[use] + (["candidate_rank"] if include_rank else []),
    )
    result = ablation(fit, select, "M2", seed=3)
    assert set(result["uses"]) == {"features", "model", "both", "both_with_rank"}
    for use in result["uses"].values():
        assert set(use["log_loss"]) == {"value", "low", "high"} and set(use["brier"]) == {"value", "low", "high"}
    diff = result["both_minus_features"]["log_loss"]
    assert diff["value"] == pytest.approx(result["uses"]["both"]["log_loss"]["value"] - result["uses"]["features"]["log_loss"]["value"])
    assert result["both_beats_features_beyond_noise"] == (diff["high"] is not None and diff["high"] < 0)
    assert result["both_beats_features_beyond_noise"] is True  # the label leaks the answer here, by construction


# ---- the command ----------------------------------------------------------------------------

def run_cli(tmp_path, fit, select, out="out"):
    return main([
        "--fit-bench", str(fit[0]), "--fit-predictions", str(fit[1]), "--select-bench", str(select[0]),
        "--select-predictions", str(select[1]), "--version", "integrity-logreg-test", "--out-dir", str(tmp_path / out),
    ])


def test_cli_refuses_the_test_split_with_no_override(tmp_path, capsys):
    fit, select = write_split(tmp_path, 2023, "fit"), write_split(tmp_path, 2025, "test")
    assert run_cli(tmp_path, fit, select) == 2
    assert "held-out test split" in capsys.readouterr().err
    assert run_cli(tmp_path, select, write_split(tmp_path, 2024, "select")) == 2
    assert not (tmp_path / "out").exists()
    with pytest.raises(SystemExit):
        main(["--unlock-test", "reason"])


def test_cli_refuses_mixed_maskings(tmp_path, capsys):
    fit, select = write_split(tmp_path, 2023, "fit", masking="M1"), write_split(tmp_path, 2024, "select", masking="M2")
    assert run_cli(tmp_path, fit, select) == 2
    assert "different maskings" in capsys.readouterr().err


def test_cli_writes_the_three_files(tmp_path):
    fit, select = write_split(tmp_path, 2023, "fit"), write_split(tmp_path, 2024, "select")
    assert run_cli(tmp_path, fit, select) == 0
    out = tmp_path / "out"
    assert sorted(p.name for p in out.iterdir()) == [
        "ablation_2024_M2.json", "calibration_2024_M2.json", "integrity-logreg-test.json",
    ]
    calibration = json.loads((out / "calibration_2024_M2.json").read_text())
    assert set(calibration) >= {"meta", "handweighted", "logistic", "isotonic", "grid", "isotonic_block"}
    assert calibration["meta"]["split"] == "select" and calibration["meta"]["fit"]["split"] == "fit"
    assert calibration["meta"]["seed"] and "git_commit" in calibration["meta"] and "bench_sha256" in calibration["meta"]
    study = json.loads((out / "ablation_2024_M2.json").read_text())
    assert set(study["uses"]) == {"features", "model", "both", "both_with_rank"}
    assert "both_beats_features_beyond_noise" in study and "both_with_rank_minus_both" in study
    assert "as_staging_scores_them" in calibration["logistic"] and "as_staging_scores_them" in calibration["handweighted"]
    assert calibration["isotonic_fitted_in_sample"] is True
    model = json.loads((out / "integrity-logreg-test.json").read_text())
    assert model["feature_names"] == feature_names("M2", "both") and model["isotonic"] is None
    assert "candidate_rank" not in model["feature_names"]
    assert model["masking"] == "M2" and model["prompt_version"] == "v1" and model["trained_on"]["split"] == "fit"
    assert model["seed"] == calibration["meta"]["seed"] and model["git_commit"] == calibration["meta"]["git_commit"]
    assert model["git_dirty"] == calibration["meta"]["git_dirty"] and isinstance(model["converged"], bool)
    assert model["iterations"] >= 1 and all("converged" in g and "iterations" in g for g in calibration["grid"])
    assert model["selected_on"]["bench_sha256"] == hashlib.sha256(select[0].read_bytes()).hexdigest()


def test_model_round_trips_through_the_table_row(tmp_path):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    fit, select = write_split(tmp_path, 2023, "fit"), write_split(tmp_path, 2024, "select")
    run_cli(tmp_path, fit, select)
    model = json.loads((tmp_path / "out" / "integrity-logreg-test.json").read_text())
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(model_to_row(model))
        session.commit()
    with Session(engine) as session:
        from db.models.integrity import CalibrationModel

        assert row_to_model(session.query(CalibrationModel).one()) == model
    with pytest.raises(ValueError):
        model_to_row({**model, "isotonic": {"x": [0.0], "y": [1.0]}})
