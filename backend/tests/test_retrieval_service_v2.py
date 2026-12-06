"""Tests for live and offline hybrid_v2 (B7) integration in retrieval.service."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from evaluation.assoc import SymptomPartAssociation
from graph.memory_store import MemoryGraphStore
from graph.queries import GraphRepository
from retrieval import service as svc


def _build_repo() -> tuple[GraphRepository, str]:
    store = MemoryGraphStore()
    gr = GraphRepository(store)
    asset = gr.find_or_create_asset("N777", {"make": "BOEING", "model": "737"})
    gr.create_service_record(
        {
            "record_id": "REC_TUBE",
            "asset_key": "N777",
            "occurred_at": "2024-01-10",
            "part_name": "TUBING",
            "text": "HYDRAULIC FLUID SEEPAGE AT MANIFOLD",
            "status": "auto_accepted",
        }
    )
    gr.create_service_record(
        {
            "record_id": "REC_VALVE",
            "asset_key": "N888",
            "occurred_at": "2024-02-10",
            "part_name": "VALVE",
            "text": "COCKPIT WARNING LIGHT STAYED ON AFTER GEAR UP",
            "status": "auto_accepted",
        }
    )
    gr.link_record_about_asset("REC_TUBE", asset["id"])
    return gr, asset["id"]


def test_mode_aliases_for_b7():
    assert svc.normalize_mode("b7") == "hybrid_v2"
    assert svc.ranker_version("b7") == "hybrid_v2-v1"
    assert svc.ranker_version("hybrid_v2") == "hybrid_v2-v1"


def test_live_hybrid_v2_citation_rule_ruled_out_and_breakdown(tmp_path, monkeypatch):
    gr, aid = _build_repo()
    monkeypatch.setattr(svc, "_resolve_raw_dir", lambda: None)
    # Exercise full live v2 flags (canon + assoc) explicitly regardless of tuned file
    monkeypatch.setattr(svc, "_B7_LITE_CONFIG_PATH", tmp_path / "missing_cfg.json")

    assoc = SymptomPartAssociation.fit(
        ["COCKPIT WARNING LIGHT", "COCKPIT WARNING LIGHT", "UNSEEN NOISE", "UNSEEN NOISE"],
        ["VALVE", "VALVE", "GHOSTPART", "GHOSTPART"],
        min_part_support=1,
        min_token_df=1,
        max_token_df_ratio=1.0,
    )
    assoc_path = assoc.save(tmp_path / "assoc.json.gz")
    monkeypatch.setattr(svc, "_ASSOC_RESOURCE_PATH", assoc_path)
    monkeypatch.setattr(svc, "_LIVE_ASSOC_CACHE", None)

    res = svc.rank(gr, asset_id=aid, symptoms=["HYD COCKPIT WARNING"], mode="hybrid_v2", k=10)
    assert res["mode"] == "hybrid_v2"
    assert res["ranker_version"] == "hybrid_v2-v1"
    by_part = {h["part_name"]: h for h in res["hypotheses"]}
    assert "TUBE" in by_part          # HYD -> HYDRAULIC & TUBING -> TUBE
    assert "VALVE" in by_part         # Cited live record REC_VALVE
    assert "GHOSTPART" not in by_part # Dropped: zero live graph records!
    bd = by_part["TUBE"]["breakdown"]
    assert {"bm25", "dense", "graph", "validity_penalty", "assoc"}.issubset(bd.keys())

    # Canonical ruled_out strips TUBING == TUBE
    res_ro = svc.rank(gr, asset_id=aid, symptoms=["HYD"], ruled_out=["TUBING"], mode="b7", k=10)
    assert "TUBE" not in {h["part_name"] for h in res_ro["hypotheses"]}


def test_live_hybrid_v2_missing_assoc_emits_warning(tmp_path, monkeypatch):
    gr, aid = _build_repo()
    monkeypatch.setattr(svc, "_resolve_raw_dir", lambda: None)
    monkeypatch.setattr(svc, "_B7_LITE_CONFIG_PATH", tmp_path / "missing_cfg.json")
    monkeypatch.setattr(svc, "_ASSOC_RESOURCE_PATH", tmp_path / "missing_assoc.json.gz")
    monkeypatch.setattr(svc, "_LIVE_ASSOC_CACHE", None)

    res = svc.rank(gr, asset_id=aid, symptoms=["HYD"], mode="hybrid_v2", k=5)
    assert res["mode"] == "hybrid_v2"
    assert any("assoc model unavailable" in w for w in res["warnings"])
    assert res["hypotheses"]


def test_offline_hybrid_v2_falls_back_to_lite_when_embedder_fails(tmp_path, monkeypatch):
    import pandas as pd

    gr, aid = _build_repo()
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    pd.DataFrame(
        [
            {
                "OperatorControlNumber": "O1",
                "DifficultyDate": "01/01/2024",
                "SubmissionDate": "2024-01-02T00:00:00Z",
                "RegistryNNumber": "N777",
                "AircraftMake": "BOEING",
                "AircraftModel": "737",
                "PartName": "TUBING",
                "JASCCode": "2910",
                "Discrepancy": "HYDRAULIC LEAK ON MANIFOLD",
            }
        ]
    ).to_csv(raw_dir / "SDR-2024.csv", index=False)

    monkeypatch.setattr(svc, "_resolve_raw_dir", lambda: raw_dir)
    monkeypatch.setattr(svc, "_B7_CONFIG_PATH", tmp_path / "missing_full_cfg.json")
    monkeypatch.setattr(svc, "_B7_LITE_CONFIG_PATH", tmp_path / "missing_lite_cfg.json")
    monkeypatch.setattr(svc, "_ASSOC_RESOURCE_PATH", tmp_path / "missing.json.gz")
    monkeypatch.setattr(svc, "_LIVE_ASSOC_CACHE", None)

    def _boom(*args, **kwargs):
        raise RuntimeError("no onnx")

    monkeypatch.setattr("evaluation.embeddings.load_or_build_corpus_matrix", _boom)

    res = svc.rank(gr, asset_id=aid, symptoms=["HYD LEAK"], mode="hybrid_v2", k=5)
    assert res["mode"] == "hybrid_v2"
    assert any("B7-lite" in w for w in res["warnings"])
    for hyp in res["hypotheses"]:
        assert hyp["breakdown"]["dense"] == 0.0
