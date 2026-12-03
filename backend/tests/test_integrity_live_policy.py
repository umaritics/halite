"""INTEGRITY_POLICY: the engine runs the protocol's fitted model and thresholds only when asked, and exactly them."""
import hashlib
import json

import pytest

from domains.maintenance import MaintenanceDomainAdapter
from graph.memory_store import MemoryGraphStore
from graph.queries import GraphRepository
from integrity import live_policy
from services.conflict_engine import INTEGRITY_MODEL_VERSION, process_record


class Groq:
    is_live = True
    model = "test/live-policy"

    def __init__(self, label):
        self.label, self.calls = label, 0

    def extract_json_with_usage(self, **_):
        self.calls += 1
        return {"content": json.dumps({"label": self.label, "rationale": self.label}),
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "reasoning_tokens": 0, "total_tokens": 2}}


OVERLAP = [
    {"record_id": "P", "occurred_at": "2025-01-01", "submitted_at": "2025-01-02", "part_name": "PUMP",
     "jasc_code": "2913", "text": "hydraulic pump seal cracked leaking fluid"},
    {"record_id": "N", "occurred_at": "2025-01-01", "submitted_at": "2025-01-09", "part_name": "PUMP",
     "jasc_code": "2913", "text": "hydraulic pump seal cracked leaking fluid replaced pump"},
]
SCREENED = [
    {"record_id": "P", "occurred_at": "2025-01-01", "submitted_at": "2025-01-02", "part_name": "PUMP", "text": "seal leak"},
    {"record_id": "N", "occurred_at": "2025-01-02", "submitted_at": "2025-01-03", "part_name": "PUMP", "text": "unrelated inspection"},
]


def _repo(records):
    repo = GraphRepository(MemoryGraphStore())
    asset = repo.find_or_create_asset("NLIVE", {})
    for record in records:
        repo.create_service_record({"asset_key": "NLIVE", "source": "faa_sdr", **record})
        repo.link_record_about_asset(record["record_id"], asset["id"])
    return repo


def _run(repo, label, monkeypatch, *, t_high, t_low, mode="cascade"):
    monkeypatch.setenv(live_policy.SETTING, live_policy.CALIBRATED)
    real = live_policy.load()
    monkeypatch.setattr(live_policy, "load", lambda: {**real, "t_high": t_high, "t_low": t_low})
    groq = Groq(label)
    return process_record(repo, groq, MaintenanceDomainAdapter(), "N", analysis_mode=mode), groq


def test_the_default_is_the_handweighted_engine_unchanged(monkeypatch):
    monkeypatch.delenv(live_policy.SETTING, raising=False)
    repo = _repo(OVERLAP)
    result = process_record(repo, Groq("supersedes"), MaintenanceDomainAdapter(), "N", analysis_mode="cascade")
    stored = repo.get_service_record("N")
    assert live_policy.mode() == live_policy.HANDWEIGHTED
    assert stored["integrity_model_version"] == INTEGRITY_MODEL_VERSION
    assert "integrity_unscored_reason" not in stored
    assert result["integrity_p"] == result["confidence"]


def test_an_unknown_setting_fails_before_anything_is_written(monkeypatch):
    monkeypatch.setenv(live_policy.SETTING, "fitted")
    repo = _repo(OVERLAP)
    with pytest.raises(live_policy.PolicyConfigError):
        process_record(repo, Groq("supersedes"), MaintenanceDomainAdapter(), "N", analysis_mode="cascade")
    assert repo.get_service_record("N").get("analysis_state") in (None, "unscored")


def test_the_loaded_policy_is_the_protocol_primary_point_and_model():
    protocol = json.loads(live_policy.PROTOCOL_FILE.read_text())
    primary = next(p for p in protocol["operating_points"] if p["role"] == "primary")
    policy = live_policy.load()
    assert (policy["t_high"], policy["t_low"]) == (primary["t_high"], primary["t_low"])
    assert policy["version"] == f"integrity-logreg-v1@{protocol['version']}/{primary['name']}"


def test_a_model_file_that_does_not_match_the_protocol_hash_is_refused(tmp_path):
    protocol = json.loads(live_policy.PROTOCOL_FILE.read_text())
    protocol["confidence_model"]["sha256"] = hashlib.sha256(b"something else").hexdigest()
    path = tmp_path / "protocol.json"
    path.write_text(json.dumps(protocol))
    with pytest.raises(live_policy.PolicyConfigError):
        live_policy.load.__wrapped__(path)


def test_above_t_high_a_supersession_is_linked_with_the_fitted_version(monkeypatch):
    repo = _repo(OVERLAP)
    result, groq = _run(repo, "supersedes", monkeypatch, t_high=0.0, t_low=None)
    stored = repo.get_service_record("N")
    assert groq.calls > 0 and result["status_applied"] == "auto_accepted"
    assert stored["integrity_model_version"] == live_policy.load()["version"]
    assert stored["integrity_p"] == result["integrity_p"] == result["confidence"]
    assert 0.0 <= stored["integrity_p"] <= 1.0
    link = repo.get_supersedes_link("N", "P")
    assert link["method"] == "model" and link["model_version"] == live_policy.load()["version"]


def test_below_t_low_nothing_is_linked(monkeypatch):
    repo = _repo(OVERLAP)
    result, _ = _run(repo, "supersedes", monkeypatch, t_high=None, t_low=1.0)
    assert result["status_applied"] == "no_action"


def test_between_the_thresholds_a_person_decides(monkeypatch):
    repo = _repo(OVERLAP)
    result, _ = _run(repo, "supersedes", monkeypatch, t_high=None, t_low=None)
    assert result["status_applied"] == "needs_review"
    assert repo.get_service_record("N")["analysis_state"] == "needs_review"


def test_a_contradiction_always_goes_to_a_person_whatever_the_score(monkeypatch):
    repo = _repo(OVERLAP)
    result, _ = _run(repo, "contradicts", monkeypatch, t_high=0.0, t_low=None)
    assert result["status_applied"] == "needs_review"
    assert repo.get_supersedes_link("N", "P") is None


@pytest.mark.parametrize("label,scope", [("no_conflict", "supersedes"), ("partial_supersedes", "partial_supersedes")])
def test_an_accepted_pair_is_linked_as_tested_with_the_scope_the_model_gave(label, scope, monkeypatch):
    # The tested policy links whatever it accepts (an extra label rule cost 29 correct links on 2024 and
    # blocked no wrong one); an accepted status always has a link behind it.
    repo = _repo(OVERLAP)
    result, _ = _run(repo, label, monkeypatch, t_high=0.0, t_low=None)
    assert result["status_applied"] == "auto_accepted"
    assert repo.get_supersedes_link("N", "P")["scope"] == scope


def test_a_screened_pair_is_no_action_without_a_model_call_or_a_score(monkeypatch):
    repo = _repo(SCREENED)
    result, groq = _run(repo, "supersedes", monkeypatch, t_high=0.0, t_low=None)
    stored = repo.get_service_record("N")
    assert groq.calls == 0
    assert result["status_applied"] == "no_action"
    assert stored.get("integrity_p") is None
    assert stored["integrity_model_version"] == live_policy.load()["version"]


def test_a_pair_without_a_time_goes_to_a_person_unscored(monkeypatch):
    records = [dict(r) for r in OVERLAP]
    records[1]["occurred_at"] = ""  # still a candidate (ordered by submission), but the occurrence gap is unknown
    repo = _repo(records)
    result, _ = _run(repo, "supersedes", monkeypatch, t_high=0.0, t_low=None)
    stored = repo.get_service_record("N")
    assert result["status_applied"] == "needs_review"
    assert stored.get("integrity_p") is None
    assert stored["integrity_unscored_reason"] == "time_missing"


def test_the_live_check_counts_what_each_engine_rule_moves():
    from integrity.bench.live_check import compare

    def row(pair_id, label, llm):
        features = {name: 0.0 for name in live_policy.load()["model"]["feature_names"]}
        features.update({"candidate_rank": 1.0, "llm_contradicts": 0.0, "llm_parse_failed": 0.0,
                         "llm_supersedes": 0.0, "llm_partial": 0.0, "llm_scope_disjoint": 0.0, "llm_no_conflict": 0.0})
        features[llm] = 1.0
        return {"pair_id": pair_id, "label": label, "new_record_id": pair_id, "features": features,
                "handweighted_confidence": 0.0}

    rows = [row("A", 1, "llm_supersedes"), row("B", 0, "llm_supersedes"), row("C", 1, "llm_no_conflict")]
    policy = {**live_policy.load(), "t_high": 0.0, "t_low": None}  # everything is accepted as tested
    result = compare(rows, {"A": 0.9, "B": 0.1, "C": 0.9}, {"A": False, "B": False, "C": True}, policy, seed=1)
    assert result["as_tested"]["outcome_counts"] == {"auto_accepted": 3}
    assert result["as_engine_runs_it"]["outcome_counts"] == {"auto_accepted": 1, "needs_review": 1, "no_action": 1}
    assert result["moved"] == {
        "screened: auto_accepted -> no_action (negative)": 1,
        "vote_split: auto_accepted -> needs_review (true correction)": 1,
    }
    assert result["rejected_rule_no_link_against_model_label"] == {
        "would move auto_accepted -> needs_review (true correction)": 1,
    }
