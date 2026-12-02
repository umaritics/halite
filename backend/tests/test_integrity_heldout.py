"""The held-out evaluator applies a committed protocol and refuses anything that was not frozen in advance."""
import hashlib
import json
import subprocess

import pytest

from integrity import heldout
from integrity.bench.run import TestSplitLockedError
from integrity.features import feature_names
from tests.integrity_fixtures import write_split


def git(repo, *args):
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True)


def write_model(directory, masking="M2"):
    names = feature_names(masking, "both")
    model = {
        "version": "integrity-logreg-test", "feature_names": names, "mean": [0.0] * len(names),
        "scale": [1.0] * len(names), "coef": [2.0 if n in ("containment", "llm_supersedes") else 0.0 for n in names],
        "intercept": -1.0, "l2": 1.0, "isotonic": None, "masking": masking,
    }
    path = directory / "model.json"
    path.write_text(json.dumps(model), encoding="utf-8")
    return path


def mark_presumed(split):
    """Turn every second negative into a presumed negative and re-tie the predictions to the changed bench."""
    bench, predictions = split
    pairs = [json.loads(line) for line in bench.read_text().splitlines()]
    negatives = [p for p in pairs if p["label"] == 0]
    for pair in negatives[::2]:
        pair["kind"] = "presumed_negative"
    bench.write_text("".join(json.dumps(p) + "\n" for p in pairs), encoding="utf-8")
    config_path = predictions.with_name(predictions.name + ".config.json")
    config = json.loads(config_path.read_text())
    config["bench_sha256"] = hashlib.sha256(bench.read_bytes()).hexdigest()
    config_path.write_text(json.dumps(config), encoding="utf-8")
    return split


def protocol_payload(model_path, **changes):
    payload = {
        "version": "protocol-test", "test_year": 2025, "masking": "M2", "model": "m", "prompt": "v1", "seed": 7,
        "confidence_model": {"file": str(model_path), "sha256": hashlib.sha256(model_path.read_bytes()).hexdigest()},
        "operating_points": [
            {"name": "primary", "role": "primary", "alpha": 0.03, "beta": 0.05, "t_high": 0.9, "t_low": 0.4},
            {"name": "secondary", "role": "secondary", "alpha": 0.05, "beta": 0.05, "t_high": 0.6, "t_low": 0.5},
        ],
        "audit": {"random_sample_size": 5},
    }
    payload.update(changes)
    return payload


@pytest.fixture
def setup(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    git(repo, "config", "user.email", "t@example.invalid")
    git(repo, "config", "user.name", "t")
    model = write_model(tmp_path)
    protocol = repo / "protocol.json"
    protocol.write_text(json.dumps(protocol_payload(model)), encoding="utf-8")
    git(repo, "add", "protocol.json")
    git(repo, "commit", "-q", "-m", "protocol")
    split = mark_presumed(write_split(tmp_path, 2025, "test"))
    return repo, protocol, model, split, tmp_path


def run(setup, **kwargs):
    repo, protocol, _, split, tmp_path = setup
    return heldout.run_heldout(
        protocol, split[0], split[1], unlock_test=kwargs.pop("unlock_test", "pre-registered run"),
        out=tmp_path / "heldout.json", test_log_path=tmp_path / "log.jsonl", require_on=kwargs.pop("require_on", None),
    )


def test_runs_the_frozen_points_and_logs_the_opening(setup):
    result = run(setup)
    _, protocol, _, _, tmp_path = setup
    assert [p["name"] for p in result["operating_points"]] == ["primary", "secondary"]
    primary = result["operating_points"][0]
    assert (primary["t_high"], primary["t_low"]) == (0.9, 0.4)
    counts = primary["all_pairs"]["outcome_counts"]
    assert sum(counts.values()) == result["meta"]["n_rows"] == 36
    assert {"logistic", "handweighted"} == set(result["calibration"])
    assert result["meta"]["protocol_commit"] and result["meta"]["protocol_sha256"]
    log = [json.loads(line) for line in (tmp_path / "log.jsonl").read_text().splitlines()]
    assert len(log) == 1 and log[0]["stage"] == "heldout" and log[0]["reason"] == "pre-registered run"
    assert json.loads((tmp_path / "heldout.json").read_text())["meta"]["split"] == "test"


def test_wrong_links_and_presumed_negatives_are_counted_from_outcomes(setup):
    result = run(setup)
    for point in result["operating_points"]:
        assert point["auto_accepted"] == point["all_pairs"]["outcome_counts"].get("auto_accepted", 0)
        assert len(point["auto_accepted_presumed_negatives"]) <= point["wrong_links"]


def test_refuses_without_a_reason(setup):
    with pytest.raises(TestSplitLockedError):
        run(setup, unlock_test="  ")


def test_refuses_an_uncommitted_or_edited_protocol(setup):
    repo, protocol, model, _, _ = setup
    protocol.write_text(json.dumps(protocol_payload(model, prompt="v2")), encoding="utf-8")
    with pytest.raises(heldout.ProtocolError, match="changes since"):
        run(setup)
    loose = repo / "loose.json"
    loose.write_text("{}", encoding="utf-8")
    with pytest.raises(heldout.ProtocolError, match="not committed"):
        heldout.protocol_commit(loose, require_on=None)


def test_refuses_a_protocol_that_is_not_on_the_required_branch(setup):
    repo, protocol, _, _, _ = setup
    git(repo, "branch", "-m", "work")
    git(repo, "branch", "published", "HEAD")
    git(repo, "commit", "-q", "--allow-empty", "-m", "later")
    protocol.write_text(protocol.read_text() + "\n", encoding="utf-8")
    git(repo, "commit", "-q", "-am", "edit after publishing")
    with pytest.raises(heldout.ProtocolError, match="not on published"):
        heldout.protocol_commit(protocol, require_on="published")
    git(repo, "branch", "-f", "published", "HEAD")
    assert heldout.protocol_commit(protocol, require_on="published")


def test_refuses_a_changed_model_file(setup):
    _, _, model, _, _ = setup
    model.write_text(model.read_text().replace('"intercept": -1.0', '"intercept": -0.5'), encoding="utf-8")
    with pytest.raises(heldout.ProtocolError, match="differs from the model"):
        run(setup)


def test_refuses_predictions_from_another_prompt(setup):
    _, _, _, split, _ = setup
    config_path = split[1].with_name(split[1].name + ".config.json")
    config = json.loads(config_path.read_text())
    config["prompt"] = "v2-unannounced"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    with pytest.raises(heldout.ProtocolError, match="did not freeze"):
        run(setup)


def test_refuses_a_select_year_bench(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    model = write_model(tmp_path)
    split = write_split(tmp_path, 2024, "select")
    manifest = json.loads(split[0].with_suffix(".manifest.json").read_text())
    config = json.loads(split[1].with_name(split[1].name + ".config.json").read_text())
    with pytest.raises(heldout.ProtocolError, match="only the test year"):
        heldout.check_inputs(protocol_payload(model), manifest, config, model)


def test_audit_sample_ignores_scores_and_is_seeded():
    rows = [{"pair_id": f"p{i}", "kind": "presumed_negative" if i % 2 else "positive"} for i in range(40)]
    first = heldout.audit_sample(rows, size=5, seed=3)
    assert first == heldout.audit_sample(list(reversed(rows)), size=5, seed=3)
    assert len(first) == 5 and all(int(pid[1:]) % 2 for pid in first)


def test_audited_share_only_moves_presumed_negatives_the_audit_confirmed():
    point = {"auto_accepted": 100, "wrong_links": 6, "auto_accepted_presumed_negatives": ["a", "b", "c"]}
    audited = heldout.audited_share(point, {"a", "c", "z"})
    assert audited["relabelled_by_audit"] == 2 and audited["wrong_links_audited"] == 4
    assert audited["wrong_link_share_audited"] == 0.04 and audited["wrong_link_upper_95_audited"] > 0.04


def test_cli_refuses_without_unlock_flag(setup, capsys):
    _, protocol, _, split, tmp_path = setup
    with pytest.raises(SystemExit):
        heldout.main(["--protocol", str(protocol), "--bench", str(split[0]), "--predictions", str(split[1]),
                      "--out", str(tmp_path / "x.json")])
