import json
import math

import pytest

from integrity.bench.run import TestSplitLockedError, containment_rank
from integrity.features import feature_names
from integrity.policy import (
    ALPHA_PROPOSAL, BETA_PROPOSAL, choose_thresholds, clopper_pearson_upper, decide, main, policy_report,
    risk_coverage_curve, run_policy,
)
from tests.integrity_fixtures import write_split


def item(p, label, forced=False, report=None, old=None, rank=1.0):
    result = {"p": p, "label": label, "new_record_id": report or f"R{p}", "forced_review": forced, "candidate_rank": rank}
    if old:
        result["handweighted_outcome"] = old
    return result


# 0.95, 0.9, 0.8 are right; 0.7 is the first wrong link; the forced 0.99 wrong item must count for nothing.
SCORED = [
    item(0.99, 0, forced=True), item(0.95, 1), item(0.9, 1), item(0.8, 1), item(0.7, 0), item(0.6, 1),
    item(0.4, 0), item(0.3, 0), item(0.2, 0), item(0.1, 1),
]


def test_proposals_are_named_constants():
    assert (ALPHA_PROPOSAL, BETA_PROPOSAL) == (0.02, 0.05)


def test_clopper_pearson_matches_hand_values():
    assert clopper_pearson_upper(0, 10) == pytest.approx(1 - 0.05 ** (1 / 10), abs=1e-12)
    assert clopper_pearson_upper(0, 3) == pytest.approx(1 - 0.05 ** (1 / 3), abs=1e-12)
    # k = 1 of 2: P(X <= 1) = 1 - p^2 = 0.05, so p = sqrt(0.95)
    assert clopper_pearson_upper(1, 2) == pytest.approx(math.sqrt(0.95), abs=1e-12)
    assert clopper_pearson_upper(5, 5) == 1.0 and clopper_pearson_upper(0, 0) is None


def test_clopper_pearson_is_stable_for_thousands_and_covers_the_estimate():
    bound = clopper_pearson_upper(40, 3000)
    assert 40 / 3000 < bound < 0.03
    assert clopper_pearson_upper(0, 3000) == pytest.approx(1 - 0.05 ** (1 / 3000), abs=1e-12)
    assert clopper_pearson_upper(0, 50, 0.99) > clopper_pearson_upper(0, 50, 0.95)


@pytest.mark.parametrize("p,classification,expected", [
    (0.95, {"label": "supersedes"}, "auto_accepted"),
    (0.8, {"label": "supersedes"}, "auto_accepted"),
    (0.2, {"label": "no_conflict"}, "no_action"),
    (0.5, {"label": "supersedes"}, "needs_review"),
    (0.99, {"label": "contradicts"}, "needs_review"),
    (0.01, {"label": "contradicts"}, "needs_review"),
    (0.99, {"label": "no_conflict", "parse_failed": True}, "needs_review"),
    (0.01, {"label": "no_conflict", "parse_failed": True}, "needs_review"),
])
def test_decide(p, classification, expected):
    assert decide(p, classification, t_high=0.8, t_low=0.2) == expected


def test_a_missing_threshold_switches_that_side_off():
    assert decide(0.99, {"label": "supersedes"}, t_high=None, t_low=0.2) == "needs_review"
    assert decide(0.01, {"label": "supersedes"}, t_high=0.8, t_low=None) == "needs_review"


def test_thresholds_by_hand():
    chosen = choose_thresholds(SCORED, alpha=0.25, beta=0.3)
    # items with p >= 0.6 that are not forced: 5, one wrong -> 0.2; at 0.4 it is 2 of 6
    assert chosen["t_high"] == 0.6
    assert chosen["auto_accepted"] == {
        "n": 5, "wrong_links": 1, "wrong_link_share": 0.2,
        "upper_bound_95": clopper_pearson_upper(1, 5), "note": "only 5 pairs are accepted, so the upper bound is wide",
    }
    # below 0.6, items with p <= t: 0.4 holds 0.4,0.3,0.2,0.1 with one correction -> 0.25
    assert chosen["t_low"] == 0.4
    assert chosen["dismissed"] == {"n": 4, "true_corrections": 1, "true_correction_share": 0.25}
    assert chosen["t_high_by_upper_bound"] is None  # five pairs can never bound a 25% rate
    assert chosen["alpha"] == 0.25 and chosen["beta"] == 0.3


def test_strict_alpha_picks_the_lowest_clean_threshold_and_says_when_nothing_qualifies():
    assert choose_thresholds(SCORED, alpha=0.0, beta=0.3)["t_high"] == 0.8
    chosen = choose_thresholds(SCORED, alpha=0.0, beta=0.0)
    assert chosen["t_low"] is None and chosen["dismissed"] is None and any("dismissed" in n for n in chosen["notes"])
    nothing = choose_thresholds([item(0.9, 0), item(0.8, 0)], alpha=0.02, beta=0.05)
    assert nothing["t_high"] is None and nothing["auto_accepted"] is None
    assert any("nothing is auto-accepted" in n for n in nothing["notes"])


def test_conservative_threshold_needs_the_upper_bound_within_alpha():
    # 200 right pairs and one wrong below them: 1 of 201 is under 2% observed, but its upper bound is not; 0 of 200 is
    items = [item(0.5 + i / 1000, 1, report=f"R{i}") for i in range(200)] + [item(0.4, 0, report="W")]
    chosen = choose_thresholds(items, alpha=0.02, beta=0.05)
    assert chosen["t_high"] == 0.4 and chosen["auto_accepted"]["wrong_links"] == 1
    assert chosen["t_high_by_upper_bound"] == pytest.approx(0.5)
    assert "note" not in chosen["auto_accepted"]
    few = choose_thresholds(items[-3:], alpha=0.02, beta=0.05)
    assert few["t_high"] is not None and few["t_high_by_upper_bound"] is None


def test_t_low_stays_below_t_high():
    items = [item(0.9, 0), item(0.5, 1), item(0.2, 1)]
    chosen = choose_thresholds(items, alpha=0.0, beta=1.0)
    assert chosen["t_high"] is None and chosen["t_low"] == 0.9
    chosen = choose_thresholds([item(0.9, 0), item(0.8, 0), item(0.1, 0)], alpha=1.0, beta=1.0)
    assert chosen["t_high"] == 0.1 and chosen["t_low"] is None


def test_curve_counts_are_integers_that_add_up():
    curve = risk_coverage_curve(SCORED, t_low=0.4)
    assert len(curve) == 101 and curve[0]["t_high"] == 0.0 and curve[-1]["t_high"] == 1.0
    for point in curve:
        assert point["auto_accepted"] + point["needs_review"] + point["no_action"] == len(SCORED)
        assert all(isinstance(point[k], int) for k in ("auto_accepted", "needs_review", "no_action", "missed_corrections_dismissed"))
    at = next(p for p in curve if p["t_high"] == 0.8)
    assert (at["auto_accepted"], at["no_action"], at["needs_review"]) == (3, 4, 3)
    assert at["wrong_link_share"] == 0.0 and at["wrong_link_upper"] == pytest.approx(1 - 0.05 ** (1 / 3))
    assert at["coverage"] == pytest.approx(7 / 10) and at["missed_corrections_dismissed"] == 1
    assert curve[-1]["auto_accepted"] == 0 and curve[-1]["wrong_link_share"] is None and curve[-1]["wrong_link_upper"] is None
    assert [p["auto_accepted"] for p in curve] == sorted((p["auto_accepted"] for p in curve), reverse=True)


def test_curve_marks_rows_whose_t_high_is_not_above_t_low_and_keeps_their_counts():
    curve = risk_coverage_curve(SCORED, t_low=0.4)
    marked = [p["t_high"] for p in curve if p["below_t_low"]]
    assert marked == [p["t_high"] for p in curve if p["t_high"] <= 0.4] and marked[-1] == 0.4 and 0.41 not in marked
    row = next(p for p in curve if p["t_high"] == 0.3)
    assert row["auto_accepted"] + row["needs_review"] + row["no_action"] == len(SCORED) and row["auto_accepted"] > 0
    assert not any(p["below_t_low"] for p in risk_coverage_curve(SCORED, t_low=None))


def test_report_counts_the_pairs_staging_would_send_to_the_model_separately():
    items = [item(round(0.05 + 0.03 * i, 2), int(i % 3 != 0 and i > 12), report=f"R{i // 3}", rank=1.0 if i % 2 else 2.0) for i in range(30)]
    report = policy_report(items, alpha=0.1, beta=0.2, seed=5)
    block = report["as_staging_scores_them"]
    assert report["at_thresholds"]["n"] == 30 and block["n"] == 15
    assert sum(block["outcome_counts"].values()) == 15
    assert set(block["wrong_link_share"]) == {"value", "low", "high"}
    assert policy_report([item(0.9, 0, rank=3.0)], alpha=0.5, beta=0.5, seed=1)["as_staging_scores_them"]["n"] == 0


def test_report_has_intervals_and_the_old_routing_beside_it():
    items = [
        item(round(0.05 + 0.03 * i, 2), int(i % 3 != 0 and i > 12), report=f"R{i // 3}", old="auto_accepted" if i % 4 == 0 else "needs_review")
        for i in range(30)
    ]
    first = policy_report(items, alpha=0.1, beta=0.2, seed=5)
    assert first == policy_report(items, alpha=0.1, beta=0.2, seed=5)
    assert len(first["curve"]) == 101
    for name in ("coverage", "review_load", "wrong_link_share", "false_link_rate"):
        assert set(first["at_thresholds"][name]) == {"value", "low", "high"}
    counts = first["at_thresholds"]["outcome_counts"]
    assert sum(counts.values()) == 30
    assert first["at_thresholds"]["coverage"]["value"] == pytest.approx(1 - counts.get("needs_review", 0) / 30)
    assert first["handweighted"]["threshold"] == 0.5
    assert first["handweighted"]["outcome_counts"] == {"auto_accepted": 8, "needs_review": 22}
    assert policy_report(items[:5], alpha=0.1, beta=0.2, seed=5)["handweighted"]["n"] == 5
    assert policy_report([{k: v for k, v in i.items() if k != "handweighted_outcome"} for i in items], alpha=0.1, beta=0.2, seed=5)["handweighted"] is None


def test_nothing_accepted_gives_no_wrong_link_share():
    report = policy_report([item(0.9, 0), item(0.8, 0)], alpha=0.02, beta=0.05, seed=1)
    assert report["at_thresholds"]["wrong_link_share"] == {"value": None, "low": None, "high": None}


# ---- the command ----------------------------------------------------------------------------

def write_model(tmp_path, masking="M2"):
    names = feature_names(masking, "both")
    model = {
        "version": "integrity-logreg-test", "feature_names": names, "mean": [0.0] * len(names), "scale": [1.0] * len(names),
        "coef": [2.0 if n in ("containment", "llm_supersedes") else 0.0 for n in names], "intercept": -1.0,
        "l2": 1.0, "isotonic": None, "masking": masking,
    }
    path = tmp_path / "model.json"
    path.write_text(json.dumps(model), encoding="utf-8")
    return path


def run_cli(tmp_path, model, split, out="policy.json", extra=()):
    return main([
        "--model", str(model), "--bench", str(split[0]), "--predictions", str(split[1]), "--alpha", "0.02",
        "--beta", "0.05", "--out", str(tmp_path / out), *extra,
    ])


def test_cli_writes_the_report_with_meta(tmp_path):
    split = write_split(tmp_path, 2024, "select")
    assert run_cli(tmp_path, write_model(tmp_path), split) == 0
    report = json.loads((tmp_path / "policy.json").read_text())
    meta = report["meta"]
    assert meta["alpha"] == {"value": 0.02, "status": "proposal"} and meta["beta"] == {"value": 0.05, "status": "proposal"}
    assert meta["model_version"] == "integrity-logreg-test" and meta["split"] == "select"
    assert {"git_commit", "git_dirty", "bench_sha256", "seed"} <= set(meta) and meta["n_rows"] == 36
    assert set(report) >= {"thresholds", "curve", "at_thresholds", "handweighted"}
    assert report["at_thresholds"]["n"] == 36 and report["handweighted"]["n"] == 36
    bench = [json.loads(line) for line in split[0].read_text().splitlines()]
    assert report["as_staging_scores_them"]["n"] == sum(containment_rank(pair) == 1 for pair in bench) > 0


def test_cli_refuses_the_test_split_with_no_override(tmp_path, capsys):
    split = write_split(tmp_path, 2025, "test")
    assert run_cli(tmp_path, write_model(tmp_path), split) == 2
    assert "held-out test split" in capsys.readouterr().err and not (tmp_path / "policy.json").exists()
    with pytest.raises(TestSplitLockedError):
        run_policy(write_model(tmp_path), split[0], split[1], alpha=0.02, beta=0.05, out=tmp_path / "x.json")
    with pytest.raises(SystemExit):
        run_cli(tmp_path, write_model(tmp_path), split, extra=("--unlock-test", "why"))


def test_cli_refuses_a_model_fitted_on_another_masking(tmp_path, capsys):
    split = write_split(tmp_path, 2024, "select", masking="M2")
    assert run_cli(tmp_path, write_model(tmp_path, "M1"), split) == 2
    assert "M1" in capsys.readouterr().err and not (tmp_path / "policy.json").exists()
