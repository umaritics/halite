"""Tests for B7 (`rank_parts_v2`), weighted_rrf, and leakage-free time bounds."""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))

from evaluation.assoc import SymptomPartAssociation
from evaluation.embeddings import EmbeddingBackend, _hash_embed, doc_text
from evaluation.rank_b7 import V2Config, rank_parts_v2
from evaluation.rerank import CrossEncoderReranker
from evaluation.rrf import weighted_rrf


def _synthetic_corpus() -> tuple[pd.DataFrame, EmbeddingBackend]:
    rows = [
        {
            "OperatorControlNumber": "R100",
            "DifficultyDate": "01/05/2023",
            "SubmissionDate": "2023-01-06T00:00:00Z",
            "RegistryNNumber": "N100",
            "AircraftMake": "BOEING",
            "AircraftModel": "737",
            "PartName": "TUBING",
            "JASCCode": "2910",
            "Discrepancy": "HYDRAULIC LEAK ON LINE",
        },
        {
            "OperatorControlNumber": "R101",
            "DifficultyDate": "02/05/2023",
            "SubmissionDate": "2023-02-06T00:00:00Z",
            "RegistryNNumber": "N200",
            "AircraftMake": "BOEING",
            "AircraftModel": "737",
            "PartName": "ACTUATOR",
            "JASCCode": "2910",
            "Discrepancy": "VALVE STUCK IN HYDRAULIC MANIFOLD",
        },
        {
            "OperatorControlNumber": "R200_FUTURE",
            "DifficultyDate": "05/05/2025",
            "SubmissionDate": "2025-05-06T00:00:00Z",
            "RegistryNNumber": "N100",
            "AircraftMake": "BOEING",
            "AircraftModel": "737",
            "PartName": "FUTUREPART",
            "JASCCode": "9999",
            "Discrepancy": "HYD LEAK HYD LEAK HYD LEAK FUTURE",
        },
    ]
    df = pd.DataFrame(rows)
    df["_submitted_dt"] = pd.to_datetime(df["SubmissionDate"], utc=True)
    backend = EmbeddingBackend(kind="hashing")
    return df, backend


def test_weighted_rrf_respects_weights():
    l1 = [{"part_name": "PUMP", "rank": 1, "evidence_record_ids": ["A"], "sources": ["bm25"]}]
    l2 = [{"part_name": "VALVE", "rank": 1, "evidence_record_ids": ["B"], "sources": ["assoc"]}]
    fused = weighted_rrf([l1, l2], [1.0, 2.0], k=60)
    assert [r["part_name"] for r in fused] == ["VALVE", "PUMP"]


def test_rank_parts_v2_no_leakage_and_canonical_fusion():
    df, backend = _synthetic_corpus()
    vectors = backend.encode([doc_text(r) for _, r in df.iterrows()])
    assoc = SymptomPartAssociation.fit(
        df.iloc[:2]["Discrepancy"].tolist(),
        df.iloc[:2]["PartName"].tolist(),
        min_part_support=1,
        min_token_df=1,
        max_token_df_ratio=1.0,
    )
    reranker = CrossEncoderReranker(backend="none")
    cfg = V2Config(
        expand=True,
        canon=True,
        fleet_cap=None,
        use_dense=True,
        use_assoc=True,
        use_graph=True,
        use_rerank=True,
    )
    q_time = datetime(2024, 6, 1, tzinfo=timezone.utc)
    ranked = rank_parts_v2(
        df,
        "N100",
        "HYD LEAK",
        q_time,
        cfg,
        corpus_vectors=vectors,
        embed_backend=backend,
        assoc_model=assoc,
        reranker=reranker,
        exclude_record_ids=set(),
    )
    parts = [r["part_name"] for r in ranked]
    assert "TUBE" in parts  # TUBING canonicalized to TUBE and matched HYD -> HYDRAULIC
    assert "FUTUREPART" not in parts
    assert reranker.score_records("HYD LEAK", [("R100", "text")]) == {}
    assert _hash_embed("HYD LEAK").shape[0] == vectors.shape[1]
