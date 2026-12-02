"""Fleet insights: pure summarize() cases and the GET /integrity/insights route."""
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from integrity import insights
from tests.conftest import _build_test_app
from tests.test_auth_rbac import ADMIN_EMAIL, ADMIN_PASS, _auth_settings, _login


def rec(day, part="Pump", tail="N1", asset="a1", jasc="2910", **extra):
    return {"record_id": f"{tail}-{part}-{day}", "occurred_at": day, "part_name": part, "tail_number": tail,
            "asset_id": asset, "jasc_code": jasc, **extra}


def test_months_without_records_are_filled_with_zero():
    result = insights.summarize([rec("2024-01-15"), rec("2024-04-02"), rec("2024-04-20")])
    assert result["by_month"] == [
        {"month": "2024-01", "count": 1}, {"month": "2024-02", "count": 0},
        {"month": "2024-03", "count": 0}, {"month": "2024-04", "count": 2},
    ]
    assert result["date_range"] == {"from": "2024-01-15", "to": "2024-04-20"}
    assert result["label"] == "descriptive, not a prediction"


def test_month_series_crosses_a_year_boundary():
    months = [row["month"] for row in insights.summarize([rec("2023-11-01"), rec("2024-02-01")])["by_month"]]
    assert months == ["2023-11", "2023-12", "2024-01", "2024-02"]


def test_ata_chapter_from_jasc_and_unknown_is_reported():
    result = insights.summarize([
        rec("2024-01-01", jasc="3210"), rec("2024-01-02", jasc="3299"), rec("2024-01-03", jasc="2910"),
        rec("2024-01-04", jasc=""), rec("2024-01-05", jasc=None), rec("2024-01-06", jasc="x1"),
    ])
    assert result["by_ata_chapter"] == [
        {"chapter": "unknown", "count": 3}, {"chapter": "32", "count": 2}, {"chapter": "29", "count": 1},
    ]
    assert sum(row["count"] for row in result["by_ata_chapter"]) == result["n_records"] == 6


def test_repeat_fault_at_exactly_three_within_365_days():
    start = date(2024, 1, 1)
    days = [start, start + timedelta(days=100), start + timedelta(days=365)]
    result = insights.summarize([rec(d.isoformat()) for d in days])
    assert result["repeat_faults"] == [{
        "tail_number": "N1", "asset_id": "a1", "part_name": "Pump", "count": 3,
        "first": "2024-01-01", "last": "2024-12-31",
    }]
    assert result["repeat_faults_total"] == 1


def test_no_repeat_when_third_is_366_days_after_first():
    start = date(2024, 1, 1)
    days = [start, start + timedelta(days=100), start + timedelta(days=366)]
    result = insights.summarize([rec(d.isoformat()) for d in days])
    assert result["repeat_faults"] == [] and result["repeat_faults_total"] == 0


def test_largest_window_is_reported():
    days = ["2022-01-01", "2024-01-01", "2024-02-01", "2024-03-01", "2024-04-01"]
    row = insights.summarize([rec(d) for d in days])["repeat_faults"][0]
    assert (row["count"], row["first"], row["last"]) == (4, "2024-01-01", "2024-04-01")


def test_same_part_on_two_aircraft_is_not_a_repeat():
    records = [rec("2024-01-01"), rec("2024-02-01", tail="N2", asset="a2"), rec("2024-03-01")]
    assert insights.summarize(records)["repeat_faults"] == []


def test_part_names_match_ignoring_case_and_whitespace():
    records = [rec("2024-01-01", part="Fuel  Pump"), rec("2024-02-01", part=" fuel pump "), rec("2024-03-01", part="FUEL PUMP")]
    result = insights.summarize(records)
    assert result["repeat_faults"][0]["count"] == 3


def test_records_without_a_date_are_counted_and_left_out_of_dated_views():
    result = insights.summarize([rec("2024-01-01"), rec(None), rec("not a date"), rec("")])
    assert result["records_without_date"] == 3
    assert result["n_records"] == 4
    assert sum(row["count"] for row in result["by_month"]) == 1
    assert sum(row["count"] for row in result["by_ata_chapter"]) == 4


def test_repeat_list_is_capped_with_the_full_total():
    records = []
    for index in range(insights.REPEAT_CAP + 5):
        records += [rec(f"2024-0{m}-01", part=f"Part {index}") for m in (1, 2, 3)]
    result = insights.summarize(records)
    assert len(result["repeat_faults"]) == insights.REPEAT_CAP
    assert result["repeat_faults_total"] == insights.REPEAT_CAP + 5


def test_corrections_use_the_summary_definitions():
    records = [
        rec("2024-01-01", status="auto_accepted", analysis_method="explicit_citation", corrected_by={"record_id": "x"}),
        rec("2024-01-02", status="auto_accepted", analysis_method="llm"),
        rec("2024-01-03", status="accepted", analysis_state="reviewed"),
        rec("2024-01-04", status="needs_review"),
    ]
    assert insights.summarize(records)["corrections"] == {
        "linked_by_citation": 1, "linked_automatically": 1, "decided_by_reviewer": 1, "total_corrected": 1,
    }


def test_empty_input():
    result = insights.summarize([])
    assert result["n_records"] == 0 and result["by_month"] == [] and result["date_range"] == {"from": None, "to": None}


@pytest.fixture
def env(tmp_path):
    app = _build_test_app(_auth_settings(tmp_path))
    with TestClient(app) as tc:
        yield tc, app.state.graph_repo, {"Authorization": f"Bearer {_login(tc, ADMIN_EMAIL, ADMIN_PASS)['access_token']}"}


def test_endpoint_reads_the_graph_and_needs_sign_in(env):
    tc, repo, headers = env
    assert tc.get("/api/integrity/insights").status_code == 401
    asset = repo.find_or_create_asset("N77")
    for day in ("2024-01-10", "2024-03-10"):
        repo.create_service_record({
            "record_id": f"R-{day}", "asset_key": "N77", "occurred_at": day, "submitted_at": f"{day}T00:00:00+00:00",
            "part_name": "Pump", "jasc_code": "2910", "part_location": "L", "part_condition": "Leaking", "text": "t",
        })
        repo.link_record_about_asset(f"R-{day}", asset["id"])
    body = tc.get("/api/integrity/insights", headers=headers).json()
    assert body["label"] == "descriptive, not a prediction"
    assert body["n_records"] == 2
    assert [row["month"] for row in body["by_month"]] == ["2024-01", "2024-02", "2024-03"]
    assert body["by_ata_chapter"] == [{"chapter": "29", "count": 2}]
