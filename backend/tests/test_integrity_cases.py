"""Fault cases: pure grouping, the idempotent migration, the CLI and GET /integrity/cases."""
import pytest
from fastapi.testclient import TestClient

from graph.memory_store import MemoryGraphStore
from graph.repo import GraphRepository
from integrity import cases
from tests.conftest import _build_test_app
from tests.test_auth_rbac import ADMIN_EMAIL, ADMIN_PASS, _auth_settings, _login

OPEN = "SUPPLEMENTAL REPORT WILL BE SUBMITTED."


def rec(rid, day, text="", tail="N1"):
    return {"record_id": rid, "asset_key": tail, "tail_number": tail, "asset_id": f"id-{tail}", "part_name": "Pump",
            "submitted_at": f"2024-01-{day:02d}T00:00:00+00:00", "text": text}


def cite(rid):
    return f"SUPPLEMENTAL REPORT FOR {rid}."


def by_id(found):
    return {c["case_id"]: c for c in found}


def test_chain_is_one_case_closed_when_last_has_no_marker():
    found = cases.build_cases([rec("AAA111", 1, OPEN), rec("BBB222", 2, cite("AAA111")), rec("CCC333", 3, cite("BBB222"))])
    assert len(found) == 1
    case = found[0]
    assert case["case_id"] == "AAA111" and case["status"] == "closed" and case["member_count"] == 3
    assert [m["record_id"] for m in case["members"]] == ["AAA111", "BBB222", "CCC333"]
    assert case["first_submitted"].startswith("2024-01-01") and case["last_submitted"].startswith("2024-01-03")


def test_promising_report_without_a_later_citation_is_open():
    found = cases.build_cases([rec("AAA111", 1, OPEN), rec("BBB222", 2, cite("AAA111") + " " + OPEN)])
    assert found[0]["status"] == "open"
    assert found[0]["waiting_record_id"] == "BBB222" and found[0]["waiting_since"].startswith("2024-01-02")


def test_middle_promise_cited_by_next_closes_the_case():
    found = cases.build_cases([
        rec("AAA111", 1, OPEN), rec("BBB222", 2, cite("AAA111") + " " + OPEN), rec("CCC333", 3, cite("BBB222")),
    ])
    assert found[0]["status"] == "closed" and found[0]["waiting_record_ids"] == []


def test_citation_to_another_aircraft_or_a_later_report_is_ignored():
    other = [rec("AAA111", 1, "x"), rec("BBB222", 2, cite("AAA111"), tail="N2")]
    assert cases.build_cases(other) == []
    later = [rec("AAA111", 5, cite("BBB222")), rec("BBB222", 6, "x")]
    assert cases.build_cases(later) == []


def test_model_and_automatic_links_do_not_join_cases():
    records = [rec("AAA111", 1, "same fault"), rec("BBB222", 2, "same fault again")]
    assert cases.build_cases(records) == []
    # only a stored citation link joins; the builder is given citation links only
    assert len(cases.build_cases(records, stored_links=[("BBB222", "AAA111")])) == 1


def test_open_singleton_is_a_case_and_plain_singleton_is_not():
    found = cases.build_cases([rec("AAA111", 1, OPEN), rec("BBB222", 2, "nothing")])
    assert [c["case_id"] for c in found] == ["AAA111"]
    assert found[0]["status"] == "open" and found[0]["singleton"] and "AAA111" in found[0]["reason"]
    assert cases.case_counts(found)["open_singletons"] == 1


def _repo(records):
    repo = GraphRepository(MemoryGraphStore())
    for r in records:
        asset = repo.find_or_create_asset(r["asset_key"])
        repo.create_service_record({**r, "occurred_at": "2024-01-01"})
        repo.link_record_about_asset(r["record_id"], asset["id"])
    return repo


def _snapshot(repo):
    store = repo.store
    nodes = {n["case_id"]: {k: v for k, v in n.items() if k not in ("created_at", "updated_at")}
             for n in store._find_nodes("FaultCase")}
    edges = sorted((store.nodes[e["source"]]["record_id"], store.nodes[e["target"]]["case_id"])
                   for e in store.edges if e["type"] == "IN_CASE")
    return nodes, edges


CHAIN = [rec("AAA111", 1, OPEN), rec("BBB222", 2, cite("AAA111")), rec("CCC333", 3, "x"), rec("DDD444", 4, OPEN)]


def test_apply_twice_gives_identical_graph_and_dry_run_writes_nothing():
    repo = _repo(CHAIN)
    found = cases.load_cases(repo)
    assert cases.apply_cases(repo, found)["dry_run"] is True and _snapshot(repo) == ({}, [])
    cases.apply_cases(repo, found, dry_run=False, built_at="t")
    first = _snapshot(repo)
    counts = cases.apply_cases(repo, found, dry_run=False, built_at="t")
    assert _snapshot(repo) == first and counts["written"] == 2
    assert sorted(first[0]) == ["AAA111", "DDD444"]
    assert first[1] == [("AAA111", "AAA111"), ("BBB222", "AAA111"), ("DDD444", "DDD444")]
    assert first[0]["AAA111"]["status"] == "closed" and first[0]["DDD444"]["status"] == "open"
    assert first[0]["AAA111"]["builder_version"] == cases.BUILDER_VERSION


def test_removed_case_and_changed_members_are_replaced():
    repo = _repo(CHAIN)
    cases.apply_cases(repo, cases.load_cases(repo), dry_run=False, built_at="t")
    repo.update_service_record("DDD444", {"text": "no promise now"})
    repo.update_service_record("BBB222", {"text": "no citation now"})
    counts = cases.apply_cases(repo, cases.load_cases(repo), dry_run=False, built_at="t2")
    # DDD444 is gone; AAA111 still promises, so it is now an open case of one and BBB222 left it
    assert counts["removed"] == 1
    nodes, edges = _snapshot(repo)
    assert sorted(nodes) == ["AAA111"] and nodes["AAA111"]["status"] == "open" and edges == [("AAA111", "AAA111")]


def test_stored_explicit_citation_link_joins_a_case():
    repo = _repo([rec("AAA111", 1, OPEN), rec("BBB222", 2, "corrected without a quoted id")])
    repo.link_record_supersedes("BBB222", "AAA111", "supersedes", 1.0, "r", method="explicit_citation")
    repo.link_record_supersedes("AAA111", "BBB222", "supersedes", 0.9, "r", method="model")
    found = cases.load_cases(repo)
    assert len(found) == 1 and found[0]["status"] == "closed"


def test_a_citation_a_reviewer_rejected_does_not_join_a_case():
    records = [rec("AAA111", 1, OPEN), rec("BBB222", 2, cite("AAA111"))]
    assert len(cases.build_cases(records)) == 1 and cases.build_cases(records)[0]["member_count"] == 2
    found = cases.build_cases(records, rejected=[("BBB222", "AAA111")])
    assert [(c["case_id"], c["status"], c["member_count"]) for c in found] == [("AAA111", "open", 1)]
    repo = _repo(records)
    repo.link_record_not_supersedes("BBB222", "AAA111", by="reviewer@example.invalid", at="2024-01-03T00:00:00+00:00")
    assert repo.list_rejected_links() == [("BBB222", "AAA111")]
    assert [(c["case_id"], c["member_count"]) for c in cases.load_cases(repo)] == [("AAA111", 1)]


def test_cli_refuses_neo4j_without_the_flag(monkeypatch, capsys):
    monkeypatch.setattr(cases, "_neo4j_configured", lambda: True)
    opened = []
    monkeypatch.setattr(cases, "_open_graph", lambda use: opened.append(use))
    assert cases.main([]) == 2 and opened == []
    assert "refused" in capsys.readouterr().err


def test_cli_dry_run_prints_counts_and_apply_writes(monkeypatch, capsys):
    repo = _repo(CHAIN)
    assert cases.main(["--dry-run"], graph_repo=repo) == 0
    out = capsys.readouterr().out
    assert "in-memory" in out and "cases: 2" in out and "open: 1" in out and "open_singletons: 1" in out
    assert _snapshot(repo) == ({}, [])
    assert cases.main(["--apply"], graph_repo=repo) == 0
    assert sorted(_snapshot(repo)[0]) == ["AAA111", "DDD444"]
    monkeypatch.setattr(cases, "_neo4j_configured", lambda: False)
    monkeypatch.setattr(cases, "_open_graph", lambda use: _repo(CHAIN))
    assert cases.main([]) == 0
    assert "in-memory" in capsys.readouterr().out


@pytest.fixture
def env(tmp_path):
    app = _build_test_app(_auth_settings(tmp_path))
    with TestClient(app) as tc:
        yield tc, app.state.graph_repo, {"Authorization": f"Bearer {_login(tc, ADMIN_EMAIL, ADMIN_PASS)['access_token']}"}


def test_endpoint_filter_paging_and_sign_in(env):
    tc, repo, headers = env
    assert tc.get("/api/integrity/cases").status_code == 401
    for r in [rec("AAA111", 1, OPEN), rec("BBB222", 2, cite("AAA111")), rec("EEE555", 5, OPEN), rec("FFF666", 6, OPEN)]:
        asset = repo.find_or_create_asset(r["asset_key"])
        repo.create_service_record({**r, "occurred_at": "2024-01-01"})
        repo.link_record_about_asset(r["record_id"], asset["id"])
    body = tc.get("/api/integrity/cases", headers=headers).json()
    assert [c["case_id"] for c in body["items"]] == ["FFF666", "EEE555"]  # newest last activity first
    assert body["total"] == 2 and body["counts"] == {
        "cases": 3, "open": 2, "closed": 1, "open_singletons": 2, "members": 4}
    assert body["items"][0]["waiting_record_id"] == "FFF666" and body["items"][0]["tail_number"] == "N1"
    page = tc.get("/api/integrity/cases?status=all&limit=2", headers=headers).json()
    assert len(page["items"]) == 2 and page["next"] == 2 and page["total"] == 3
    last = tc.get("/api/integrity/cases?status=all&limit=2&offset=2", headers=headers).json()
    assert [c["case_id"] for c in last["items"]] == ["AAA111"] and last["next"] is None
    closed = tc.get("/api/integrity/cases?status=closed", headers=headers).json()
    assert [c["case_id"] for c in closed["items"]] == ["AAA111"]
    assert tc.get("/api/integrity/cases?status=bogus", headers=headers).status_code == 422
