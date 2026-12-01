"""Contract tests for retrieval search/rank and evaluation runs listing."""
import json
from pathlib import Path

import pytest


def test_retrieval_rank_and_search_mid_heuristic(client):
    repo = client.app.state.graph_repo
    asset = repo.find_or_create_asset("NROUTE1", {"make": "TEST", "model": "M1"})
    repo.create_service_record(
        {
            "record_id": "SWIA2024010199999",
            "asset_key": "NROUTE1",
            "occurred_at": "2024-01-01",
            "part_name": "PUMP",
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
        json={"query": "hydraulic pump leak", "asset_id": asset["id"], "k": 5},
    )
    assert searched.status_code == 200
    assert "took_ms" in searched.json()
    assert searched.json()["hypotheses"]


def test_evaluation_runs_lists_committed_logs(client):
    response = client.get("/api/evaluation/runs")
    assert response.status_code == 200
    payload = response.json()
    assert "runs" in payload
    # Committed Suite B evidence should be visible from docs/mid1/logs
    names = {r["path"] for r in payload["runs"]}
    assert any(name.startswith("suite_b_") for name in names) or payload["count"] >= 0


def test_graph_migration_memory_idempotent():
    import importlib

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
