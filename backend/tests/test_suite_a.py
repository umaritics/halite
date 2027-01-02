"""Unit, leakage, and deterministic 50-query CI fixture tests for Suite A (UM-E2)."""
from __future__ import annotations

import json
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evaluation.suite_a import (
    ALL_SUITE_A_RANKERS,
    SuiteAConfig,
    _graded_relevance,
    run_suite_a,
    run_suite_a_multi,
)

FIXTURE_PATH = Path(__file__).resolve().parent / "fixtures" / "suite_a_fixture_50.json"


def _build_50_query_corpus(tmp_path: Path) -> Path:
    """Create a deterministic 80-row corpus yielding 50+ valid 2024 queries across 5 ATA chapters."""
    raw = tmp_path / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    rng = random.Random(2024)
    specs = [
        ("2900", "PUMP", "BOEING", "737", "Hydraulic pump pressure low during climb"),
        ("3230", "PROXIMITY SENSOR", "BOEING", "737", "Landing gear proximity sensor disagree"),
        ("3350", "LIGHT", "AIRBUS", "A320", "Emergency exit ceiling light inoperative"),
        ("2430", "BATTERY", "AIRBUS", "A320", "Main battery charger voltage fault"),
        ("2820", "CHECK VALVE", "EMBRAER", "E175", "Fuel boost check valve leak observed"),
    ]
    base_dt = datetime(2024, 1, 1, 8, 0, tzinfo=timezone.utc)
    rows: list[dict] = []
    for i in range(80):
        jasc, part, make, model, text = specs[i % len(specs)]
        dt = base_dt + timedelta(days=i * 3)
        tail = f"N{100 + (i % 10)}"
        rows.append(
            {
                "OperatorControlNumber": f"FIXT2024{i:04d}",
                "DifficultyDate": dt.strftime("%m/%d/%Y"),
                "SubmissionDate": dt.isoformat(),
                "RegistryNNumber": tail,
                "AircraftMake": make,
                "AircraftModel": model,
                "AircraftSerialNumber": f"SN{i % 10}",
                "PartName": part if i % 7 != 0 else "WIRING",
                "PartCondition": "FAILED",
                "PartLocation": "FWD",
                "JASCCode": jasc,
                "Discrepancy": f"{text} case {i} token{rng.randint(1, 5)}",
            }
        )
    pd.DataFrame(rows).to_csv(raw / "SDR-2024.csv", index=False)
    return raw


def test_graded_relevance_uses_canonical_part_and_jasc():
    assert _graded_relevance("WIRING", "3350", "WIRE", "3350") == 2
    assert _graded_relevance("ORING", "2900", "O-RING", "2900") == 2
    assert _graded_relevance("VALVE", "2900", "PUMP", "2900") == 1
    assert _graded_relevance("PUMP", "3230", "PUMP", "2900") == 0


def test_b2_scoped_masks_out_of_model_fleet_records(tmp_path: Path):
    raw = tmp_path / "raw"
    raw.mkdir()
    rows = [
        {
            "OperatorControlNumber": "R_OTHER_MODEL",
            "DifficultyDate": "01/01/2024",
            "SubmissionDate": "2024-01-02T10:00:00Z",
            "RegistryNNumber": "N999",
            "AircraftMake": "AIRBUS",
            "AircraftModel": "A320",
            "PartName": "PUMP",
            "JASCCode": "2900",
            "Discrepancy": "Hydraulic pump pressure drop alpha beta gamma",
        },
        {
            "OperatorControlNumber": "R_SAME_MODEL",
            "DifficultyDate": "01/03/2024",
            "SubmissionDate": "2024-01-04T10:00:00Z",
            "RegistryNNumber": "N737B",
            "AircraftMake": "BOEING",
            "AircraftModel": "737",
            "PartName": "PUMP",
            "JASCCode": "2900",
            "Discrepancy": "Hydraulic pump pressure drop",
        },
        {
            "OperatorControlNumber": "Q_737",
            "DifficultyDate": "01/10/2024",
            "SubmissionDate": "2024-01-11T10:00:00Z",
            "RegistryNNumber": "N737A",
            "AircraftMake": "BOEING",
            "AircraftModel": "737",
            "PartName": "PUMP",
            "JASCCode": "2900",
            "Discrepancy": "Hydraulic pump pressure drop alpha beta gamma",
        },
    ]
    pd.DataFrame(rows).to_csv(raw / "SDR-2024.csv", index=False)
    cfg = SuiteAConfig(raw_dir=raw, sample_size=10, seed=42, embedding_backend="hashing", rerank_backend="none")
    res_b2 = run_suite_a(cfg, ranker="b2")
    res_scoped = run_suite_a(cfg, ranker="b2_scoped")
    assert res_b2["queries_evaluated"] == 3
    assert res_scoped["queries_evaluated"] == 3
    # R_SAME_MODEL has only R_OTHER_MODEL before it -> scoped sees 0 prior 737 records,
    # while Q_737 sees R_SAME_MODEL only in b2_scoped.
    assert res_scoped["recall_at_10"] <= res_b2["recall_at_10"]


def test_suite_a_temporal_and_self_leakage_blocked(tmp_path: Path):
    """Future records with identical text must never be retrieved by any ranker."""
    raw = tmp_path / "raw"
    raw.mkdir()
    rows = [
        {
            "OperatorControlNumber": "Q_EARLY",
            "DifficultyDate": "01/01/2024",
            "SubmissionDate": "2024-01-02T10:00:00Z",
            "RegistryNNumber": "N1",
            "AircraftMake": "BOEING",
            "AircraftModel": "737",
            "PartName": "PUMP",
            "JASCCode": "2900",
            "Discrepancy": "Unique xylophone hydraulic pump symptom",
        },
        {
            "OperatorControlNumber": "R_FUTURE",
            "DifficultyDate": "02/01/2024",
            "SubmissionDate": "2024-02-02T10:00:00Z",
            "RegistryNNumber": "N1",
            "AircraftMake": "BOEING",
            "AircraftModel": "737",
            "PartName": "PUMP",
            "JASCCode": "2900",
            "Discrepancy": "Unique xylophone hydraulic pump symptom",
        },
    ]
    pd.DataFrame(rows).to_csv(raw / "SDR-2024.csv", index=False)
    cfg2 = SuiteAConfig(raw_dir=raw, sample_size=2, seed=42, embedding_backend="hashing", rerank_backend="none")
    runs = run_suite_a_multi(cfg2, rankers=ALL_SUITE_A_RANKERS)
    for run in runs:
        assert run["queries_evaluated"] == 2
        # Q_EARLY has 0 visible prior records, R_FUTURE sees Q_EARLY (1 hit) -> mean recall <= 0.5
        assert run["recall_at_10"] <= 0.5


def test_suite_a_50_query_deterministic_fixture(tmp_path: Path):
    raw = _build_50_query_corpus(tmp_path)
    cfg = SuiteAConfig(
        raw_dir=raw,
        split="all",
        sample_size=50,
        seed=42,
        embedding_backend="hashing",
        embedding_cache_dir=tmp_path / "cache",
        rerank_backend="none",
        bootstrap_samples=1000,
    )
    runs = run_suite_a_multi(cfg, rankers=ALL_SUITE_A_RANKERS)
    assert len(runs) == len(ALL_SUITE_A_RANKERS)
    for run in runs:
        assert run["queries_evaluated"] == 50
        for metric, ci_key in (
            ("recall_at_10", "recall_at_10_ci_95"),
            ("mrr", "mrr_ci_95"),
            ("ndcg_at_10", "ndcg_at_10_ci_95"),
            ("top1_accuracy", "top1_ci_95"),
        ):
            lo, hi = run[ci_key]
            assert lo <= run[metric] <= hi, f"{run['ranker']} {metric}: {lo} <= {run[metric]} <= {hi}"

    assert FIXTURE_PATH.is_file(), f"Missing fixture {FIXTURE_PATH}"
    expected = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    comparable_keys = (
        "suite",
        "ranker",
        "queries_evaluated",
        "recall_at_10",
        "recall_at_10_ci_95",
        "mrr",
        "mrr_ci_95",
        "ndcg_at_10",
        "ndcg_at_10_ci_95",
        "top1_accuracy",
        "top3_accuracy",
        "top5_accuracy",
        "top1_ci_95",
    )
    actual_clean = [{k: r[k] for k in comparable_keys} for r in runs]
    assert actual_clean == expected["runs"]


def test_suite_a_b7_rerank_doc_ranking_nonempty(tmp_path: Path):
    """Ensure _rank_v2_docs with an active reranker returns ranked doc indices (rank >= 1 for weighted_rrf)."""
    from evaluation.suite_a import _prepare_corpus, _run_suite_a_with_corpus

    class _FakeReranker:
        available = True

        def score_records(self, query: str, records):
            return {rid: float(len(records) - i) for i, (rid, _) in enumerate(records)}

    raw = _build_50_query_corpus(tmp_path)
    corpus = _prepare_corpus(raw)
    cfg = SuiteAConfig(
        raw_dir=raw,
        split="all",
        sample_size=10,
        seed=42,
        embedding_backend="hashing",
        rerank_backend="none",
        bootstrap_samples=50,
    )
    res = _run_suite_a_with_corpus(corpus, cfg, "b7", reranker=_FakeReranker())  # type: ignore[arg-type]
    assert res["queries_evaluated"] == 10
    assert res["mrr"] > 0.0
    assert res["ndcg_at_10"] > 0.0
