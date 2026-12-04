"""Contract tests for retrieval search/rank, evaluation APIs, and evaluation_runs table."""
import importlib
import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "true")
    from tests.conftest import _build_test_app

    app = _build_test_app()
    with TestClient(app, raise_server_exceptions=True) as tc:
        yield tc


def test_retrieval_rank_and_search_mid_heuristic(client, monkeypatch):
    monkeypatch.setattr("retrieval.service._resolve_raw_dir", lambda: None)
    repo = client.app.state.graph_repo
    asset = repo.find_or_create_asset("NROUTE1", {"make": "TEST", "model": "M1"})
    repo.create_service_record(
        {
            "record_id": "SWIA2024010199999",
            "asset_key": "NROUTE1",
            "occurred_at": "2024-01-01",
            "part_name": "PUMP",
            "jasc_code": "2900",
            "text": "hydraulic pump leak",
            "status": "auto_accepted",
        }
    )
    repo.link_record_about_asset("SWIA2024010199999", asset["id"])
    ranked = client.post(
        "/api/retrieval/rank",
        json={"asset_id": asset["id"], "symptoms": ["hydraulic pump leak"], "k": 5},
    )
    assert ranked.status_code == 200, ranked.text
    body = ranked.json()
    assert body["mode"] == "mid_heuristic"
    assert body["hypotheses"]

    searched = client.post(
        "/api/retrieval/search",
        json={
            "query": "hydraulic pump leak",
            "asset_id": asset["id"],
            "mode": "hybrid_rrf",
            "k": 5,
            "filters": {"scope": ["same_aircraft"], "jasc_code": "29"},
        },
    )
    assert searched.status_code == 200
    payload = searched.json()
    assert "took_ms" in payload
    assert payload["mode"] == "hybrid_rrf"
    assert payload["hypotheses"]
    assert "breakdown" in payload["hypotheses"][0]
    assert payload["hits"]
    hit = payload["hits"][0]
    assert hit["asset_uuid"] == asset["id"]
    assert hit["scope"] == "same_aircraft"
    assert "combined" in hit["scores"]
    assert "bm25" in hit["scores"]

    summary_meta = client.get("/api/retrieval/summary").json()
    assert summary_meta["mode"] in ("mid_heuristic", "bm25", "dense", "hybrid_rrf")
    assert "corpus_loaded" in summary_meta
    from retrieval.service import retrieval_status
    assert retrieval_status()["downgraded"] is False


def test_evaluation_runs_overview_summary_and_replay(client):
    runs_resp = client.get("/api/evaluation/runs")
    assert runs_resp.status_code == 200
    payload = runs_resp.json()
    assert "runs" in payload
    names = {r["path"] for r in payload["runs"]}
    assert any(name.startswith("suite_b_") for name in names)

    summary_resp = client.get("/api/evaluation/summary")
    assert summary_resp.status_code == 200
    summary = summary_resp.json()
    assert summary["link"] == "/app/evaluation"
    assert summary["committed_runs"] >= 1
    assert summary["stats"]

    overview_resp = client.get("/api/evaluation/overview")
    assert overview_resp.status_code == 200
    overview = overview_resp.json()
    assert overview["suite_b_test"]
    assert overview["rq3"]["test"]["suite"] == "RQ3"
    assert overview["latency"]["target_p95_ms"] == 500

    pairs_resp = client.get("/api/evaluation/pairs")
    assert pairs_resp.status_code == 200
    pairs_payload = pairs_resp.json()
    if pairs_payload["available"] and pairs_payload["pairs"]:
        pid = pairs_payload["pairs"][0]["pair_id"]
        replay_resp = client.get(f"/api/evaluation/replay/{pid}?methods=b1,b2,b5")
        assert replay_resp.status_code == 200
        replay = replay_resp.json()
        assert replay["pair"]["superseded_record_id"] == pid
        assert "target_rank_before" in replay
        assert "target_rank_after" in replay
        assert "method_comparisons" in replay

    from db.models.evaluation import EvaluationRun
    with client.app.state.rel_store.session_scope() as session:
        assert session.query(EvaluationRun).count() >= 1


def test_evaluation_run_model_registered():
    from db.models import Base, evaluation

    assert hasattr(evaluation, "EvaluationRun")
    assert "evaluation_runs" in Base.metadata.tables


def test_graph_migration_memory_idempotent():
    from graph.memory_store import MemoryGraphStore

    mig = importlib.import_module("graph.migrations.001_retrieval_part_system_model")
    migrate_memory = mig.migrate_memory

    store = MemoryGraphStore()
    asset = store.find_or_create_asset("NMIG1", {"make": "BOEING", "model": "737"})
    rec = store.create_service_record(
        {
            "record_id": "R_MIG",
            "asset_key": "NMIG1",
            "part_name": "Valve",
            "jasc_code": "2900",
            "text": "leak",
        }
    )
    store._add_edge(rec["id"], asset["id"], "ABOUT", {})
    first = migrate_memory(store, dry_run=False)
    second = migrate_memory(store, dry_run=False)
    assert first["parts"] == 1 and first["systems"] == 1 and first["models"] == 1
    assert second == {"parts": 0, "systems": 0, "models": 0, "involves": 0, "concerns": 0, "of_model": 0}
    assert len(store._find_nodes("Part")) == 1
    assert any(e["type"] == "INVOLVES" for e in store.edges)
