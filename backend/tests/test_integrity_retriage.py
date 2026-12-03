import copy
import json
from datetime import datetime, timezone

import pytest

from graph.memory_store import MemoryGraphStore
from graph.repo import GraphRepository
from integrity import features as feature_lib
from integrity.retriage import main, retriage

TEXT = "SEAL LEAKING AT HYDRAULIC PUMP FLANGE REPLACED SEAL"
# p = sigmoid(20 * containment - 10): identical text is near 1, unrelated text near 0.
MODEL = {
    "feature_names": ["containment"], "mean": [0.0], "scale": [1.0], "coef": [20.0], "intercept": -10.0, "isotonic": None,
    "masking": "M1",
}
THRESHOLDS = {"t_high": 0.9, "t_low": 0.1}
SCORED = {"analysis_state": "scored", "analysis_method": "llm", "analysis_vote_agreement": 1.0, "analysis_votes_json": "[]"}


def repo_with(records):
    repo = GraphRepository(MemoryGraphStore())
    asset = repo.find_or_create_asset("N1", {})
    for number, record in enumerate(records):
        data = {
            "asset_key": "N1", "occurred_at": f"2025-01-{10 + number}", "submitted_at": f"2025-01-{10 + number}T10:00:00+00:00",
            "part_name": "PUMP", "jasc_code": "2913", "text": TEXT, **record,
        }
        repo.create_service_record(data)
        repo.link_record_about_asset(data["record_id"], asset["id"])
    return repo


def scored(record_id, status, prior="PRIOR0001", label="supersedes", **more):
    return {"record_id": record_id, "status": status, "proposed_prior_id": prior, "classification_label": label, **SCORED, **more}


def corpus():
    return repo_with([
        {"record_id": "PRIOR0001", "text": "PUMP SEAL WEEPING. SUPPLEMENTAL REPORT WILL BE SUBMITTED."},
        scored("HIGHP00001", "needs_review", analysis_state="needs_review"),
        scored("LOWP000001", "needs_review", analysis_state="needs_review", text="WINDSHIELD WIPER MOTOR INOPERATIVE"),
        scored("CONTRA0001", "auto_accepted", label="contradicts"),
        scored("PARSEFAIL1", "no_action", label="no_conflict", analysis_votes_json=json.dumps([{"parse_failed": True}] * 2)),
        scored("CITER00001", "needs_review", text="SUPPLEMENTAL REPORT FOR (PRIOR0001): SEAL REPLACED", analysis_state="needs_review"),
        scored("REVIEWED01", "accepted", analysis_state="reviewed"),
        scored("REJECTED01", "rejected"),
        scored("FRESH00001", "unscored", analysis_state="unscored"),
    ])


def test_each_kind_of_record_is_placed():
    result = retriage(corpus(), MODEL, THRESHOLDS)
    assert result["before"] == {"explicit_links": 0, "auto_accepted": 1, "no_action": 1, "needs_review": 3}
    # CITER -> explicit link; HIGHP -> auto_accepted; LOWP -> no_action; CONTRA and PARSEFAIL -> needs_review
    assert result["after"] == {"explicit_links": 1, "auto_accepted": 1, "no_action": 1, "needs_review": 2}
    assert result["unchanged_reviewed"] == 2
    assert result["skipped"] == {"not_analysed": 2}  # the prior itself and the fresh record


PRIOR = {"record_id": "PRIOR0001", "text": "PUMP SEAL WEEPING. SUPPLEMENTAL REPORT WILL BE SUBMITTED."}
WIPER = "WINDSHIELD WIPER MOTOR INOPERATIVE"


@pytest.mark.parametrize("record,expected", [
    (scored("N0000001", "needs_review"), "auto_accepted"),
    (scored("N0000001", "needs_review", text=WIPER), "no_action"),
    (scored("N0000001", "auto_accepted", label="contradicts"), "needs_review"),
    (scored("N0000001", "needs_review", text=WIPER, label="contradicts"), "needs_review"),
    (scored("N0000001", "no_action", label="no_conflict", analysis_votes_json=json.dumps([{"parse_failed": True}])), "needs_review"),
    (scored("N0000001", "needs_review", text=WIPER, prior=""), "no_action"),
    (scored("N0000001", "needs_review", text="SUPPLEMENTAL REPORT FOR (PRIOR0001): SEAL REPLACED"), "explicit_links"),
    (scored("N0000001", "needs_review", text=WIPER + ". SUPPLEMENTAL REPORT FOR (GONE000001)"), "no_action"),
    # Same as the engine under INTEGRITY_POLICY=calibrated: a pair the screen kept from the model is not scored.
    (scored("N0000001", "no_action", label="no_conflict", analysis_method="screen"), "no_action"),
])
def test_one_record_lands_where_the_rule_and_the_policy_say(record, expected):
    result = retriage(repo_with([PRIOR, record]), MODEL, THRESHOLDS)
    assert {k: v for k, v in result["after"].items() if v} == {expected: 1}


def test_an_announced_citation_becomes_an_explicit_link_whatever_the_score():
    record = scored("N0000001", "no_action", text="SUPPLEMENTAL REPORT FOR (PRIOR0001): " + WIPER, label="no_conflict")
    result = retriage(repo_with([PRIOR, record]), MODEL, THRESHOLDS)
    assert result["before"]["no_action"] == 1 and result["after"]["explicit_links"] == 1


def test_a_citation_to_another_aircraft_is_skipped_not_guessed():
    repo = repo_with([PRIOR, scored("N0000001", "needs_review", text="SUPPLEMENTAL REPORT FOR (OTHER00001)")])
    other = repo.find_or_create_asset("N2", {})
    repo.create_service_record({"record_id": "OTHER00001", "asset_key": "N2", "text": "x", "submitted_at": "2025-01-01T00:00:00+00:00"})
    repo.link_record_about_asset("OTHER00001", other["id"])
    result = retriage(repo, MODEL, THRESHOLDS)
    assert result["skipped"]["cites_a_report_that_cannot_be_linked"] == 1 and sum(result["after"].values()) == 0


def test_a_reviewed_record_is_never_changed_or_counted():
    repo = repo_with([PRIOR, scored("N0000001", "accepted", analysis_state="reviewed")])
    result = retriage(repo, MODEL, THRESHOLDS)
    assert result["unchanged_reviewed"] == 1 and sum(result["before"].values()) == sum(result["after"].values()) == 0
    assert repo.get_service_record("N0000001")["status"] == "accepted"


def test_a_missing_threshold_sends_everything_to_review():
    result = retriage(repo_with([PRIOR, scored("N0000001", "auto_accepted")]), MODEL, {"t_high": None, "t_low": None})
    assert result["after"]["needs_review"] == 1


def test_a_record_superseded_later_is_read_by_the_status_it_had():
    repo = repo_with([PRIOR, scored("N0000001", "superseded")])
    repo.update_service_record("N0000001", {"status_before_superseded": "needs_review"})
    assert retriage(repo, MODEL, THRESHOLDS)["before"]["needs_review"] == 1
    unreadable = scored("N0000001", "superseded")
    assert retriage(repo_with([PRIOR, unreadable]), MODEL, THRESHOLDS)["skipped"] == {
        "not_analysed": 1, "stored_outcome_unreadable": 1,
    }


def test_a_citation_phrase_without_an_id_is_skipped_not_scored():
    record = scored("N0000001", "needs_review", text="SUPPLEMENTAL REPORT FOR ENGINE FAILURE SEAL")
    assert retriage(repo_with([PRIOR, record]), MODEL, THRESHOLDS)["skipped"] == {
        "not_analysed": 1, "text_names_a_supplemental_report_without_an_id": 1,
    }


@pytest.mark.parametrize("masking", ["M3", "", None])
def test_a_model_with_an_unknown_masking_is_refused(masking, tmp_path, capsys):
    model = {**MODEL, "masking": masking}
    with pytest.raises(ValueError, match="masking"):
        retriage(corpus(), model, THRESHOLDS)
    (tmp_path / "model.json").write_text(json.dumps(model), encoding="utf-8")
    (tmp_path / "policy.json").write_text(json.dumps({"thresholds": THRESHOLDS}), encoding="utf-8")
    argv = ["--dry-run", "--model", str(tmp_path / "model.json"), "--policy", str(tmp_path / "policy.json")]
    assert main(argv, graph_repo=corpus()) == 2
    assert "masking" in capsys.readouterr().err


def test_an_m2_model_places_records_like_an_m1_one_because_it_ignores_the_open_marker():
    assert retriage(corpus(), {**MODEL, "masking": "M2"}, THRESHOLDS)["after"] == retriage(corpus(), MODEL, THRESHOLDS)["after"]


def test_the_open_marker_sentence_does_not_move_any_feature_an_m2_model_reads():
    new = {
        "record_id": "N1", "occurred_at": "2025-01-20", "submitted_at": "2025-01-20T10:00:00+00:00",
        "part_name": "PUMP", "jasc_code": "2913", "text": TEXT,
    }
    with_marker = {**PRIOR, "occurred_at": "2025-01-10", "submitted_at": "2025-01-10T10:00:00+00:00", "part_name": "PUMP", "jasc_code": "2913"}
    without = {**with_marker, "text": "PUMP SEAL WEEPING."}
    assert "WILL BE SUBMITTED" in with_marker["text"]
    names = feature_lib.feature_names("M2", "both")

    def row(prior):
        return feature_lib.pair_features(new, prior, candidate_rank=1, n_candidates=3, classification={}, masking="M1")

    assert feature_lib.vector(row(with_marker), names) == feature_lib.vector(row(without), names)


@pytest.mark.parametrize("which,field,blank", [
    ("new", "submitted_at", None), ("prior", "submitted_at", None), ("new", "occurred_at", ""), ("prior", "occurred_at", ""),
])
def test_a_record_or_prior_without_a_time_is_skipped_not_scored_as_same_day(which, field, blank):
    record = scored("N0000001", "needs_review", **({field: blank} if which == "new" else {}))
    prior = {**PRIOR, **({field: blank} if which == "prior" else {})}
    result = retriage(repo_with([prior, record]), MODEL, THRESHOLDS)
    assert result["skipped"] == {"not_analysed": 1, "time_missing": 1} and sum(result["after"].values()) == 0


def test_the_candidate_count_is_not_capped_at_the_number_staging_sends_on():
    priors = [
        {"record_id": f"OLD{i:05d}", "occurred_at": f"2024-02-{1 + i % 28:02d}", "submitted_at": f"2024-02-{1 + i % 28:02d}T10:00:00+00:00"}
        for i in range(30)
    ]
    record = scored("N0000001", "needs_review", prior="OLD00000", occurred_at="2025-01-05", submitted_at="2025-01-05T10:00:00+00:00")
    seen = []
    real = feature_lib.pair_features

    def spy(*args, **kwargs):
        seen.append(kwargs["n_candidates"])
        return real(*args, **kwargs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(feature_lib, "pair_features", spy)
        retriage(repo_with([*priors, record]), MODEL, THRESHOLDS)
    assert seen == [30]


def test_nothing_is_written_to_the_graph():
    repo = corpus()
    before = copy.deepcopy((repo.store.nodes, repo.store.edges))
    retriage(repo, MODEL, THRESHOLDS)
    assert (repo.store.nodes, repo.store.edges) == before


def test_the_result_is_stamped_with_the_given_time_and_reproducible():
    now = datetime(2026, 1, 2, tzinfo=timezone.utc)
    first = retriage(corpus(), MODEL, THRESHOLDS, now=now)
    assert first == retriage(corpus(), MODEL, THRESHOLDS, now=now) and first["as_of"] == now.isoformat()


# ---- the command ----------------------------------------------------------------------------

def write_inputs(tmp_path):
    (tmp_path / "model.json").write_text(json.dumps(MODEL), encoding="utf-8")
    (tmp_path / "policy.json").write_text(json.dumps({"thresholds": THRESHOLDS}), encoding="utf-8")
    return ["--model", str(tmp_path / "model.json"), "--policy", str(tmp_path / "policy.json")]


def test_cli_refuses_without_dry_run_and_never_opens_a_graph(tmp_path, capsys, monkeypatch):
    def opened():
        raise AssertionError("the graph must not be opened")

    monkeypatch.setattr("integrity.retriage._open_graph", opened)
    assert main(write_inputs(tmp_path)) == 2
    assert "write mode is Shahmeer's decision" in capsys.readouterr().err


def test_cli_names_the_graph_before_printing_the_table(tmp_path, capsys):
    repo = corpus()
    snapshot = copy.deepcopy((repo.store.nodes, repo.store.edges))
    assert main(["--dry-run", *write_inputs(tmp_path)], graph_repo=repo) == 0
    out = capsys.readouterr().out
    assert out.index("in-memory graph") < out.index("before") and "explicit_links" in out and "needs_review" in out
    assert (repo.store.nodes, repo.store.edges) == snapshot


def test_cli_without_allow_neo4j_refuses_when_neo4j_is_configured_and_never_connects(tmp_path, capsys, monkeypatch):
    def opened(_use_neo4j):
        raise AssertionError("the graph must not be opened")

    monkeypatch.setattr("integrity.retriage._neo4j_configured", lambda: True)
    monkeypatch.setattr("integrity.retriage._open_graph", opened)
    assert main(["--dry-run", *write_inputs(tmp_path)]) == 2
    captured = capsys.readouterr()
    assert "Neo4j" in captured.err and "--allow-neo4j" in captured.err and "before" not in captured.out


def test_cli_with_allow_neo4j_says_which_graph_before_it_connects(tmp_path, capsys, monkeypatch):
    events = []

    def opened(use_neo4j):
        events.append(("open", use_neo4j, capsys.readouterr().out))
        return corpus()

    monkeypatch.setattr("integrity.retriage._neo4j_configured", lambda: True)
    monkeypatch.setattr("integrity.retriage._open_graph", opened)
    assert main(["--dry-run", "--allow-neo4j", *write_inputs(tmp_path)]) == 0
    assert events[0][1] is True and "Neo4j graph" in events[0][2]


def test_cli_uses_the_in_memory_graph_when_neo4j_is_not_configured(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr("integrity.retriage._neo4j_configured", lambda: False)
    assert main(["--dry-run", *write_inputs(tmp_path)]) == 0
    assert "in-memory graph" in capsys.readouterr().out


def test_cli_protocol_uses_the_engine_policy_and_needs_no_files(capsys, monkeypatch):
    from integrity import live_policy

    monkeypatch.setattr("integrity.retriage._neo4j_configured", lambda: False)
    assert main(["--dry-run", "--protocol"]) == 0
    out = capsys.readouterr().out
    policy = live_policy.load()
    assert policy["version"] in out and str(policy["t_high"]) in out
    assert "in-memory graph" in out


@pytest.mark.parametrize("extra", [[], ["--protocol", "--model", "m.json"]])
def test_cli_needs_exactly_one_source_of_policy(extra, capsys):
    assert main(["--dry-run", *extra]) == 2
    assert "refused" in capsys.readouterr().err
