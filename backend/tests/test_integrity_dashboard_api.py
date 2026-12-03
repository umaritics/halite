"""Integrity dashboard endpoints: summary counts, the committed calibration result, the paginated queue, asset registration."""
import json
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from db.models.identity import AuditEvent
from integrity import calibrate, dashboard, policy
from integrity.bench import run as bench_run
from integrity.bench.run import write_json
from tests.conftest import _build_test_app
from tests.test_auth_rbac import ADMIN_EMAIL, ADMIN_PASS, _auth_settings, _invite_and_accept, _login

NEW_FIELDS = {
    "classification_label": "supersedes", "classification_rationale": "replaced", "analysis_method": "llm",
    "status": "needs_review", "analysis_state": "needs_review",
}


class ExplodingService:
    """Fails the test if anything asks a model."""
    is_live = True
    model = "must-not-be-called"

    def __getattr__(self, name):
        raise AssertionError(f"the model service was used: {name}")


def _add(repo, asset, record_id, *, submitted, p=None, confidence=None, version=None, prior="", **fields):
    repo.create_service_record({
        "record_id": record_id, "asset_key": asset["tail_number"], "occurred_at": "2024-03-01",
        "submitted_at": submitted, "part_name": fields.pop("part_name", "Pump"), "jasc_code": "2910",
        "part_location": "Left", "part_condition": "Leaking", "text": f"text of {record_id}",
    })
    updates = {**NEW_FIELDS, **fields, "proposed_prior_id": prior}
    if p is not None:
        updates["integrity_p"] = p
        updates["integrity_model_version"] = version or "handweighted-v0"
    if confidence is not None:
        updates["confidence"] = confidence
    repo.update_service_record(record_id, updates)
    repo.link_record_about_asset(record_id, asset["id"])


def _when(days):
    return (datetime(2024, 3, 10, tzinfo=timezone.utc) + timedelta(days=days)).isoformat()


@pytest.fixture
def env(tmp_path):
    app = _build_test_app(_auth_settings(tmp_path))
    with TestClient(app) as tc:
        repo = app.state.graph_repo
        admin_token = _login(tc, ADMIN_EMAIL, ADMIN_PASS)["access_token"]
        sup = _invite_and_accept(tc, admin_token, email="sup@halite.pk", full_name="Sam Super", role="supervisor")
        tech = _invite_and_accept(tc, admin_token, email="tech@halite.pk", full_name="Tia Tech", role="technician")
        yield {
            "tc": tc, "app": app, "repo": repo, "admin": {"Authorization": f"Bearer {admin_token}"},
            "sup": {"Authorization": f"Bearer {sup['access_token']}"},
            "tech": {"Authorization": f"Bearer {tech['access_token']}"},
        }


@pytest.fixture
def results_dir(tmp_path, monkeypatch):
    path = tmp_path / "results"
    path.mkdir()
    monkeypatch.setattr(dashboard, "RESULTS_DIR", path)
    return path


# ---- result files built by the code that writes them ------------------------------------------------

def _rows():
    return [
        {"pair_id": f"R{i // 3}|P{i % 3}", "label": int(i % 3 == 0), "features": {"candidate_rank": 1 + i % 3}}
        for i in range(24)
    ]


def _write_calibration(directory, year=2024, masking="M2", split="select"):
    rows = _rows()
    logistic = calibrate.evaluate(rows, lambda r: 0.2 + 0.6 * r["label"], 7)
    handweighted = calibrate.evaluate(rows, lambda r: 0.5, 7)
    meta = {
        "year": year, "masking": masking, "split": split, "prompt_version": None,
        "select_predictions": {"predictions_config": {"prompt": "v2", "model": "m"}},
    }
    write_json(directory / f"calibration_{year}_{masking}.json", {
        "meta": meta, "handweighted": handweighted, "logistic": logistic, "isotonic": logistic,
    })
    return logistic, handweighted


def _write_ablation(directory, year=2024, masking="M2"):
    study = {"meta": {"year": year}, "uses": {"both": {"l2": 1.0}}, "both_beats_features_beyond_noise": False, "n": 24}
    write_json(directory / f"ablation_{year}_{masking}.json", study)


def _write_policy(directory, year=2024, masking="M2"):
    scored = [
        {"p": 0.1 + 0.03 * i, "label": int(i > 14), "new_record_id": f"R{i}", "forced_review": False, "candidate_rank": 1}
        for i in range(30)
    ]
    report = policy.policy_report(scored, alpha=0.02, beta=0.05, seed=7)
    meta = {"year": year, "masking": masking, "model_version": "v1",
            "alpha": {"value": 0.02, "status": "proposal"}, "beta": {"value": 0.05, "status": "proposal"}}
    write_json(directory / f"policy_{year}_{masking}.json", {"meta": meta, **report})
    return report


@pytest.fixture(autouse=True)
def small_resamples(monkeypatch):
    monkeypatch.setattr(bench_run, "N_RESAMPLES", 20)
    monkeypatch.setattr(policy, "N_RESAMPLES", 20)


# ---- summary ------------------------------------------------------------------------------------------

def _stats(body):
    return {s["label"]: s for s in body["stats"]}


def test_summary_has_the_contract_shape_and_zero_counts_on_an_empty_graph(env, results_dir):
    body = env["tc"].get("/api/integrity/summary", headers=env["tech"]).json()
    assert body["title"] == "Record integrity" and body["link"] == "/app/integrity"
    assert [s["label"] for s in body["stats"]] == [
        "Awaiting review", "Linked by citation", "Linked automatically", "Decided by reviewers",
    ]
    assert all("hint" not in s for s in body["stats"])


def test_summary_counts_come_from_the_graph(env, results_dir):
    repo = env["repo"]
    asset = repo.find_or_create_asset("N1")
    before = _stats(env["tc"].get("/api/integrity/summary", headers=env["tech"]).json())
    _add(repo, asset, "W1", submitted=_when(0), p=0.4)
    _add(repo, asset, "W2", submitted=_when(1), p=0.6)
    _add(repo, asset, "C1", submitted=_when(2), status="auto_accepted", analysis_state="scored", analysis_method="explicit_citation")
    _add(repo, asset, "A1", submitted=_when(3), status="auto_accepted", analysis_state="scored", analysis_method="llm")
    _add(repo, asset, "H1", submitted=_when(4), status="accepted", analysis_state="reviewed")
    _add(repo, asset, "H2", submitted=_when(5), status="rejected", analysis_state="reviewed")
    after = _stats(env["tc"].get("/api/integrity/summary", headers=env["tech"]).json())
    delta = {label: after[label]["value"] - before[label]["value"] for label in after}
    assert delta == {"Awaiting review": 2, "Linked by citation": 1, "Linked automatically": 1, "Decided by reviewers": 2}


def test_summary_hint_comes_from_the_policy_file_only(env, results_dir):
    report = _write_policy(results_dir)
    stat = _stats(env["tc"].get("/api/integrity/summary", headers=env["tech"]).json())["Awaiting review"]
    share = report["at_thresholds"]["review_load"]["value"]
    assert stat["hint"] == f"policy on the 2024 benchmark sends {100 * share:.1f}% of pairs to review"


def test_summary_needs_a_signed_in_user(env):
    assert env["tc"].get("/api/integrity/summary").status_code == 401


# ---- calibration --------------------------------------------------------------------------------------

def test_calibration_with_nothing_committed_is_available_false(env, results_dir):
    resp = env["tc"].get("/api/integrity/calibration", headers=env["tech"])
    assert resp.status_code == 200 and resp.json() == {"available": False}


def test_calibration_copies_the_file_values_intervals_included(env, results_dir):
    logistic, handweighted = _write_calibration(results_dir)
    _write_ablation(results_dir)
    report = _write_policy(results_dir)
    body = env["tc"].get("/api/integrity/calibration", headers=env["tech"]).json()
    assert body["available"] is True
    assert body["source"] == {"kind": "file", "name": "calibration_2024_M2.json"}
    assert (body["year"], body["masking"], body["prompt_version"], body["n"]) == (2024, "M2", "v2", logistic["n"])
    for name in ("ece", "brier", "log_loss", "average_precision", "reliability"):
        assert body["fitted"][name] == logistic[name] and body["handweighted"][name] == handweighted[name]
    assert set(body["fitted"]["ece"]) == {"value", "low", "high"}
    assert body["ablation"]["n"] == 24 and "meta" not in body["ablation"]
    pol = body["policy"]
    assert (pol["alpha"], pol["beta"], pol["alpha_is_proposal"], pol["beta_is_proposal"]) == (0.02, 0.05, True, True)
    assert pol["t_high"] == report["thresholds"]["t_high"] and pol["t_low"] == report["thresholds"]["t_low"]
    assert pol["coverage"] == report["at_thresholds"]["coverage"]
    assert pol["review_load"] == report["at_thresholds"]["review_load"]
    assert pol["wrong_link_share"] == report["at_thresholds"]["wrong_link_share"]
    assert pol["curve"] == report["curve"]


def test_calibration_carries_the_rank_one_block_and_its_counts(env, results_dir):
    logistic, handweighted = _write_calibration(results_dir)
    body = env["tc"].get("/api/integrity/calibration", headers=env["tech"]).json()
    staging = body["as_staging_scores_them"]
    assert staging["n"] == logistic["as_staging_scores_them"]["n"]
    assert staging["fitted"]["ece"] == logistic["as_staging_scores_them"]["ece"]
    assert staging["handweighted"]["brier"] == handweighted["as_staging_scores_them"]["brier"]
    # Charts state how many reports the intervals resampled, and how many resamples were drawn.
    assert body["fitted"]["n_reports"] == len({r["pair_id"].split("|")[0] for r in _rows()})
    assert body["fitted"]["resamples"] == bench_run.N_RESAMPLES == 20


def test_calibration_prefers_2024_m2_then_newest_and_skips_2025(env, results_dir):
    _write_calibration(results_dir, 2023, "M2")
    _write_calibration(results_dir, 2025, "M2")
    body = env["tc"].get("/api/integrity/calibration", headers=env["tech"]).json()
    assert body["source"]["name"] == "calibration_2023_M2.json"
    assert "ablation" not in body and "policy" not in body
    _write_calibration(results_dir, 2024, "M1")
    _write_calibration(results_dir, 2024, "M2")
    body = env["tc"].get("/api/integrity/calibration", headers=env["tech"]).json()
    assert body["source"]["name"] == "calibration_2024_M2.json"


def test_a_2025_file_is_used_only_when_it_says_it_is_a_test_result_and_is_labelled(env, results_dir):
    _write_calibration(results_dir, 2025, "M2", split="select")
    assert env["tc"].get("/api/integrity/calibration", headers=env["tech"]).json() == {"available": False}
    _write_calibration(results_dir, 2025, "M2", split="test")
    body = env["tc"].get("/api/integrity/calibration", headers=env["tech"]).json()
    assert body["year"] == 2025 and body["test_result"] is True and "test" in body["label"].lower()


def test_calibration_reads_the_newest_table_row_first(env, results_dir):
    from db.models.integrity import CalibrationModel

    _write_calibration(results_dir)
    _write_policy(results_dir)
    logistic = calibrate.evaluate(_rows(), lambda r: 0.3 + 0.4 * r["label"], 3)
    hand = calibrate.evaluate(_rows(), lambda r: 0.5, 3)

    def model(version):
        return {
            "version": version, "feature_names": ["a"], "mean": [0.0], "scale": [1.0], "coef": [1.0], "intercept": 0.1,
            "l2": 1.0, "trained_on": {"year": 2023}, "selected_on": {"year": 2024},
            "metrics": {"select_logistic": logistic, "select_handweighted": hand}, "masking": "M2",
            "prompt_version": "v2", "git_commit": "abc", "git_dirty": False, "seed": 1, "converged": True, "iterations": 3,
        }

    old, new = calibrate.model_to_row(model("old-v1")), calibrate.model_to_row(model("new-v2"))
    old.created_at = datetime(2024, 1, 1, tzinfo=timezone.utc)
    new.created_at = datetime(2024, 6, 1, tzinfo=timezone.utc)
    with env["app"].state.rel_store.session_scope() as db:
        db.add_all([old, new])
    body = env["tc"].get("/api/integrity/calibration", headers=env["tech"]).json()
    assert body["source"] == {"kind": "table", "name": "new-v2"}
    assert (body["year"], body["masking"], body["prompt_version"], body["n"]) == (2024, "M2", "v2", logistic["n"])
    assert body["fitted"]["brier"] == logistic["brier"] and body["handweighted"]["reliability"] == hand["reliability"]
    assert body["policy"]["alpha"] == 0.02  # the policy of the same year and masking still comes from its file


def test_an_unreadable_result_file_is_skipped_not_a_crash(env, results_dir):
    (results_dir / "calibration_2024_M2.json").write_text("{not json", encoding="utf-8")
    assert env["tc"].get("/api/integrity/calibration", headers=env["tech"]).json() == {"available": False}


# ---- queue --------------------------------------------------------------------------------------------

@pytest.fixture
def queue_env(env):
    repo = env["repo"]
    asset = repo.find_or_create_asset("N7")
    _add(repo, asset, "PRIOR", submitted=_when(-9), status="scored", analysis_state="scored", part_name="Valve")
    _add(repo, asset, "Q_FAR", submitted=_when(1), p=0.95, version="integrity-logreg-v1", prior="PRIOR")
    _add(repo, asset, "Q_MID_OLD", submitted=_when(2), p=0.45, version="integrity-logreg-v1", prior="PRIOR")
    _add(repo, asset, "Q_MID_NEW", submitted=_when(3), p=0.55, version="integrity-logreg-v1", prior="PRIOR")
    _add(repo, asset, "Q_HAND", submitted=_when(4), p=0.30, version="handweighted-v0")
    _add(repo, asset, "Q_CONF", submitted=_when(5), confidence=0.52)
    _add(repo, asset, "Q_NONE", submitted=_when(6))
    _add(repo, asset, "DONE", submitted=_when(7), p=0.5, status="accepted", analysis_state="reviewed")
    return env


def _queue(env, **params):
    resp = env["tc"].get("/api/integrity/queue", params=params, headers=env["tech"])
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_queue_orders_by_closeness_to_half_then_newest_and_leaves_out_decided(queue_env):
    body = _queue(queue_env)
    ids = [i["record_id"] for i in body["items"]]
    # |p-0.5|: CONF .02, MID_NEW/MID_OLD .05 (newer first), HAND .20, FAR .45, no score last.
    assert ids == ["Q_CONF", "Q_MID_NEW", "Q_MID_OLD", "Q_HAND", "Q_FAR", "Q_NONE"]
    assert body["total"] == 6 and body["next_cursor"] is None


def test_queue_labels_the_score_and_its_kind(queue_env):
    items = {i["record_id"]: i for i in _queue(queue_env)["items"]}
    assert (items["Q_MID_NEW"]["score"], items["Q_MID_NEW"]["score_kind"]) == (0.55, "calibrated")
    assert items["Q_MID_NEW"]["model_version"] == "integrity-logreg-v1"
    assert (items["Q_HAND"]["score"], items["Q_HAND"]["score_kind"]) == (0.30, "handweighted")
    assert (items["Q_CONF"]["score"], items["Q_CONF"]["score_kind"]) == (0.52, "handweighted")
    assert items["Q_NONE"]["score"] is None
    assert "integrity_p" not in items["Q_MID_NEW"] and "confidence" not in items["Q_MID_NEW"]


def test_queue_items_carry_the_stored_prior_and_the_changed_fields(queue_env):
    item = {i["record_id"]: i for i in _queue(queue_env)["items"]}["Q_MID_NEW"]
    for key in ("record_id", "asset_id", "tail_number", "submitted_at", "occurred_at", "part_name", "jasc_code",
                "part_location", "text", "label", "rationale", "method"):
        assert key in item
    assert item["tail_number"] == "N7" and item["label"] == "supersedes" and item["method"] == "llm"
    assert item["prior_source"] == "stored" and item["prior"]["record_id"] == "PRIOR"
    assert item["prior"]["part_name"] == "Valve" and item["prior"]["text"] == "text of PRIOR"
    assert item["changed_fields"] == [{"field": "part_name", "prior": "Valve", "new": "Pump"}]


def test_queue_prior_is_null_when_none_was_stored(queue_env):
    item = {i["record_id"]: i for i in _queue(queue_env)["items"]}["Q_HAND"]
    assert item["prior"] is None and item["prior_source"] == "none" and item["changed_fields"] == []


def test_queue_never_searches_again_for_a_record_without_a_stored_prior(queue_env, monkeypatch):
    queue_env["repo"].update_service_record("Q_HAND", {"proposed_prior_id": None})  # analysed before the field existed
    from services import conflict_engine

    calls = []
    monkeypatch.setattr(conflict_engine, "find_candidate_pairs", lambda *a, **k: calls.append(a) or [])
    item = {i["record_id"]: i for i in _queue(queue_env)["items"]}["Q_HAND"]
    assert calls == [] and item["prior"] is None and item["prior_source"] == "none"


def test_queue_calls_no_model(queue_env, monkeypatch):
    import services.conflict_engine as engine
    import integrity.classify as classify

    def boom(*a, **k):
        raise AssertionError("the model was called")

    for name in ("process_record", "find_candidate_pairs"):
        monkeypatch.setattr(engine, name, boom)
    monkeypatch.setattr(classify, "classify_pair", boom)
    queue_env["app"].state.groq_service = ExplodingService()
    assert _queue(queue_env)["total"] == 6
    assert queue_env["tc"].get("/api/integrity/summary", headers=queue_env["tech"]).status_code == 200


def test_queue_pages_with_an_opaque_cursor_and_ends_with_null(queue_env):
    first = _queue(queue_env, limit=4)
    assert [i["record_id"] for i in first["items"]] == ["Q_CONF", "Q_MID_NEW", "Q_MID_OLD", "Q_HAND"]
    assert first["next_cursor"] and first["total"] == 6
    second = _queue(queue_env, limit=4, cursor=first["next_cursor"])
    assert [i["record_id"] for i in second["items"]] == ["Q_FAR", "Q_NONE"]
    assert second["next_cursor"] is None and second["total"] == 6


def test_queue_does_not_skip_records_after_decisions_on_the_page_before(queue_env):
    first = _queue(queue_env, limit=4)
    # A reviewer decides two items from the first page before asking for the next one.
    for record_id in ("Q_CONF", "Q_MID_NEW"):
        queue_env["repo"].update_service_record(record_id, {"status": "accepted", "analysis_state": "reviewed"})
    second = _queue(queue_env, limit=4, cursor=first["next_cursor"])
    assert [i["record_id"] for i in second["items"]] == ["Q_FAR", "Q_NONE"]
    assert second["total"] == 4


def test_queue_and_count_leave_out_a_superseded_prior_the_routes_would_refuse(queue_env):
    # Accepting another record superseded this one: analysis_state still says needs_review,
    # but the accept and reject routes refuse status superseded, so it cannot be decided.
    queue_env["repo"].update_service_record("Q_HAND", {"status": "superseded"})
    ids = [i["record_id"] for i in _queue(queue_env, limit=25)["items"]]
    assert "Q_HAND" not in ids and len(ids) == 5
    stats = queue_env["tc"].get("/api/integrity/summary", headers=queue_env["tech"]).json()["stats"]
    assert next(s["value"] for s in stats if s["label"] == "Awaiting review") == 5


def test_queue_limit_defaults_and_is_capped(queue_env):
    assert queue_env["tc"].get("/api/integrity/queue?limit=101", headers=queue_env["tech"]).status_code == 422
    assert queue_env["tc"].get("/api/integrity/queue?limit=0", headers=queue_env["tech"]).status_code == 422
    assert queue_env["tc"].get("/api/integrity/queue?limit=100", headers=queue_env["tech"]).status_code == 200
    assert queue_env["tc"].get("/api/integrity/queue?sort=newest", headers=queue_env["tech"]).status_code == 422


def test_queue_default_page_size_is_25(env):
    repo = env["repo"]
    asset = repo.find_or_create_asset("N8")
    for n in range(27):
        _add(repo, asset, f"B{n:02d}", submitted=_when(n), p=0.5)
    body = _queue(env)
    assert len(body["items"]) == 25 and body["total"] == 27 and body["next_cursor"]


def test_queue_rejects_a_cursor_it_did_not_issue(queue_env):
    assert queue_env["tc"].get("/api/integrity/queue?cursor=%21%21", headers=queue_env["tech"]).status_code == 422


def test_queue_needs_a_signed_in_user(env):
    assert env["tc"].get("/api/integrity/queue").status_code == 401
    assert env["tc"].get("/api/integrity/calibration").status_code == 401


# ---- register an aircraft -------------------------------------------------------------------------------

def _post_asset(env, who, **body):
    return env["tc"].post("/api/maintenance/assets", json=body, headers=env[who])


def test_a_supervisor_registers_an_aircraft(env):
    resp = _post_asset(env, "sup", tail_number="  n123ab ", make=" Airbus", model="A321", serial_number="SN9")
    assert resp.status_code == 201
    asset = resp.json()
    assert (asset["tail_number"], asset["make"], asset["model"], asset["serial_number"]) == ("N123AB", "Airbus", "A321", "SN9")
    assert any(
        a["tail_number"] == "N123AB"
        for a in env["tc"].get("/api/maintenance/assets", headers=env["sup"]).json()["items"]
    )
    with env["app"].state.rel_store.session_scope() as db:
        events = [e for e in db.scalars(select(AuditEvent)) if e.action == "maintenance.asset.registered"]
    assert len(events) == 1 and events[0].target_type == "asset" and events[0].target_id == asset["id"]


def test_optional_fields_may_be_left_out(env):
    resp = _post_asset(env, "admin", tail_number="N555")
    assert resp.status_code == 201 and resp.json()["make"] == ""


def test_registering_a_tail_number_twice_is_a_conflict_whatever_its_case(env):
    assert _post_asset(env, "sup", tail_number="N777").status_code == 201
    again = _post_asset(env, "sup", tail_number="n777", make="Boeing")
    assert again.status_code == 409
    assert [a["make"] for a in env["tc"].get("/api/maintenance/assets", headers=env["sup"]).json()["items"]
            if a["tail_number"] == "N777"] == [""]


def test_a_technician_cannot_register_an_aircraft(env):
    assert _post_asset(env, "tech", tail_number="N888").status_code == 403
    assert not any(
        a["tail_number"] == "N888"
        for a in env["tc"].get("/api/maintenance/assets", headers=env["sup"]).json()["items"]
    )


@pytest.mark.parametrize("body", [{"tail_number": ""}, {"tail_number": "   "}, {"tail_number": "N 12"}, {}])
def test_a_blank_or_spaced_tail_number_is_refused(env, body):
    assert _post_asset(env, "sup", **body).status_code == 422


# ---- the pre-registered held-out result ----------------------------------------------------------------

def _write_heldout(directory, split="test"):
    rows = _rows()
    logistic = calibrate.evaluate(rows, lambda r: 0.25 + 0.5 * r["label"], 7)
    handweighted = calibrate.evaluate(rows, lambda r: 0.5, 7)
    scored = [
        {"p": 0.1 + 0.03 * i, "label": int(i > 14), "new_record_id": f"R{i}", "forced_review": False, "candidate_rank": 1}
        for i in range(30)
    ]
    report = policy.policy_report(scored, alpha=0.03, beta=0.05, seed=7)
    chosen = [{**i, "outcome": policy._outcome(i["p"], False, 0.8, 0.4)} for i in scored]
    point = {
        "name": "alpha_0.03", "role": "primary", "alpha": 0.03, "beta": 0.05, "t_high": 0.8, "t_low": 0.4,
        "all_pairs": policy._outcome_report(chosen, 7), "wrong_links": 1, "auto_accepted": 7,
        "wrong_link_upper_95": 0.5786, "within_alpha_by_upper_bound": False,
    }
    secondary = {**point, "name": "alpha_0.05", "role": "secondary", "alpha": 0.05}
    meta = {"year": 2025, "masking": "M2", "split": split, "model_version": "integrity-logreg-v1",
            "prompt_version": "v1", "protocol_version": "protocol-2025-v1"}
    payload = {"meta": meta, "calibration": {"logistic": logistic, "handweighted": handweighted},
               "operating_points": [secondary, point], "curve_descriptive_only": report["curve"]}
    write_json(directory / "heldout_2025_M2.json", payload)
    return payload


def test_the_held_out_result_comes_first_with_the_decided_primary_point(env, results_dir):
    _write_calibration(results_dir)
    _write_ablation(results_dir)
    _write_policy(results_dir)
    payload = _write_heldout(results_dir)
    body = env["tc"].get("/api/integrity/calibration", headers=env["tech"]).json()
    assert body["source"] == {"kind": "file", "name": "heldout_2025_M2.json"}
    assert (body["year"], body["test_result"], body["protocol_version"]) == (2025, True, "protocol-2025-v1")
    assert "held-out" in body["label"].lower()
    assert body["fitted"]["ece"] == payload["calibration"]["logistic"]["ece"]
    assert body["as_staging_scores_them"]["fitted"]["ece"] == payload["calibration"]["logistic"]["as_staging_scores_them"]["ece"]
    pol, point = body["policy"], payload["operating_points"][1]
    assert (pol["alpha"], pol["alpha_is_proposal"], pol["beta_is_proposal"]) == (0.03, False, False)
    assert (pol["t_high"], pol["t_low"], pol["operating_point"]) == (0.8, 0.4, "alpha_0.03")
    assert pol["coverage"] == point["all_pairs"]["coverage"] and pol["n"] == point["all_pairs"]["n"]
    assert pol["curve"] == payload["curve_descriptive_only"]
    assert pol["notes"] == ["one-sided 95% upper bound on the wrong-link share 57.9%: not within alpha (1 wrong of 7 accepted)"]
    # The ablation shown is the selection year's, and says so.
    assert body["ablation_year"] == 2024 and body["ablation"]["n"] == 24


def test_a_held_out_file_that_is_not_marked_as_a_test_is_ignored(env, results_dir):
    _write_calibration(results_dir)
    _write_heldout(results_dir, split="select")
    body = env["tc"].get("/api/integrity/calibration", headers=env["tech"]).json()
    assert body["source"]["name"] == "calibration_2024_M2.json"


def test_the_summary_hint_uses_the_held_out_primary_point(env, results_dir):
    _write_policy(results_dir)
    payload = _write_heldout(results_dir)
    stat = _stats(env["tc"].get("/api/integrity/summary", headers=env["tech"]).json())["Awaiting review"]
    share = payload["operating_points"][1]["all_pairs"]["review_load"]["value"]
    assert stat["hint"] == f"policy on the 2025 benchmark sends {100 * share:.1f}% of pairs to review"
