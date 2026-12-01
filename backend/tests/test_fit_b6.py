"""Smoke tests for B6 fitted hybrid (hashing embedder; no model download)."""
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from evaluation.fit import fit_weights, mean_mrr
from evaluation.rank_b6 import FittedWeights, build_candidate_features, reciprocal_rank
from evaluation.embeddings import EmbeddingBackend
from evaluation.suite_b import SuiteBConfig, run_suite_b


@pytest.fixture()
def mini(tmp_path: Path) -> Path:
    raw = tmp_path / "raw"
    raw.mkdir()
    rows = [
        {
            "OperatorControlNumber": "OLD1",
            "DifficultyDate": "01/01/2024",
            "SubmissionDate": "01/02/2024",
            "RegistryNNumber": "NTST1",
            "AircraftMake": "BOEING",
            "AircraftModel": "737",
            "PartName": "UNKNOWN",
            "JASCCode": "2900",
            "Discrepancy": "Hydraulic pump noise on ground check",
        },
        {
            "OperatorControlNumber": "NEW1",
            "DifficultyDate": "01/01/2024",
            "SubmissionDate": "01/05/2024",
            "RegistryNNumber": "NTST1",
            "AircraftMake": "BOEING",
            "AircraftModel": "737",
            "PartName": "PUMP",
            "JASCCode": "2900",
            "Discrepancy": "SUPPLEMENTAL REPORT FOR OLD1 pump found cracked",
        },
        {
            "OperatorControlNumber": "FLEET1",
            "DifficultyDate": "12/01/2023",
            "SubmissionDate": "12/15/2023",
            "RegistryNNumber": "NOTHER",
            "AircraftMake": "BOEING",
            "AircraftModel": "737",
            "PartName": "PUMP",
            "JASCCode": "2900",
            "Discrepancy": "Hydraulic pump cracked during inspection",
        },
    ]
    pd.DataFrame(rows).to_csv(raw / "SDR-2024.csv", index=False)
    pairs = pd.DataFrame(
        [
            {
                "superseded_record_id": "OLD1",
                "superseding_record_id": "NEW1",
                "tail_number": "NTST1",
                "source_year": "2024",
                "superseding_part": "PUMP",
            }
        ]
    )
    pairs.to_csv(tmp_path / "pairs.csv", index=False)
    (tmp_path / "splits.json").write_text(
        json.dumps({"tune_years": [2024], "test_years": [2025]}),
        encoding="utf-8",
    )
    return tmp_path


def test_reciprocal_rank_and_fit_smoke(mini: Path):
    assert reciprocal_rank(["PUMP", "VALVE"], "PUMP") == 1.0
    assert reciprocal_rank(["VALVE", "PUMP"], "PUMP") == 0.5

    from evaluation.corpus import load_sdr_raw
    from evaluation.embeddings import load_or_build_corpus_matrix
    from datetime import datetime, timezone

    corpus = load_sdr_raw(mini / "raw")
    corpus = corpus[corpus["_submitted_dt"].notna()].sort_values("_submitted_dt").reset_index(drop=True)
    backend = EmbeddingBackend(kind="hashing")
    vectors = load_or_build_corpus_matrix(corpus, mini / "cache", backend)
    feats = build_candidate_features(
        corpus,
        vectors,
        backend,
        "NTST1",
        "Hydraulic pump noise on ground check",
        datetime(2024, 1, 3, tzinfo=timezone.utc),
        query_model_key="BOEING|737",
        exclude_record_ids={"NEW1"},
    )
    assert feats is not None and not feats.empty
    cases = [{"target": "PUMP", "features": feats}]
    weights, mrr = fit_weights(cases, rounds=1)
    assert mrr >= 0.0
    assert abs(sum(weights.normalised().to_dict()[k] for k in ("a_bm25", "b_dense", "c_scope", "e_recency")) - 1.0) < 1e-6
    assert mean_mrr(cases, weights) == mrr


def test_suite_b_b6_with_default_weights(mini: Path):
    cfg = SuiteBConfig(
        raw_dir=mini / "raw",
        pairs_path=mini / "pairs.csv",
        splits_path=mini / "splits.json",
        split="tune",
        embedding_backend="hashing",
        embedding_cache_dir=mini / "cache",
    )
    result = run_suite_b(cfg, ranker="b6")
    assert result["pairs_evaluated"] == 1
    assert result["top1_accuracy"] == 1.0
    assert "weights" in result
