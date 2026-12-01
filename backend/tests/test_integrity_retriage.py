import copy
import json
from datetime import datetime, timezone

import pytest

from graph.memory_store import MemoryGraphStore
from graph.repo import GraphRepository
from integrity.retriage import main, retriage

TEXT = "SEAL LEAKING AT HYDRAULIC PUMP FLANGE REPLACED SEAL"
# p = sigmoid(20 * containment - 10): identical text is near 1, unrelated text near 0.
MODEL = {"feature_names": ["containment"], "mean": [0.0], "scale": [1.0], "coef": [20.0], "intercept": -10.0, "isotonic": None}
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
