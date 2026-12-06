"""Unit tests for B7 suite_b integration, canonical metrics, and 2024-only tuning guard."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from evaluation.assoc import SymptomPartAssociation
from evaluation.rank_b7 import V2Config
from evaluation.suite_b import SuiteBConfig, run_suite_b
from evaluation.tune_b7 import _ChannelCache, _better, _eval_config, _extract_queries, _run_greedy_sweep
from evaluation.rerank import CrossEncoderReranker
from evaluation.rank_b7 import V2PreparedCorpus


def _write_synthetic_dataset(base: Path) -> tuple[Path, Path, Path]:
    raw_dir = base / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    rows_2023 = [
        {
            "OperatorControlNumber": f"R23_{i}",
            "DifficultyDate": f"01/0{(i % 9) + 1}/2023",
            "SubmissionDate": f"2023-01-{(i % 9) + 10:02d}T00:00:00Z",
            "RegistryNNumber": "N100",
            "AircraftMake": "BOEING",
            "AircraftModel": "737",
            "PartName": "TUBE" if i % 2 == 0 else "VALVE",
            "JASCCode": "2910",
            "Discrepancy": "HYDRAULIC FLUID LEAK ON LINE" if i % 2 == 0 else "BLEED VALVE STUCK CLOSED",
        }
        for i in range(12)
    ]
    rows_2024 = [
        {
            "OperatorControlNumber": "ORIG24_1",
            "DifficultyDate": "02/01/2024",
            "SubmissionDate": "2024-02-02T00:00:00Z",
            "RegistryNNumber": "N100",
            "AircraftMake": "BOEING",
            "AircraftModel": "737",
            "PartName": "TUBING",
            "JASCCode": "2910",
            "Discrepancy": "HYD FLUID LEAK ON LINE SUPPLEMENTAL REPORT WILL BE SUBMITTED",
        },
        {
            "OperatorControlNumber": "CORR24_1",
            "DifficultyDate": "02/01/2024",
            "SubmissionDate": "2024-02-05T00:00:00Z",
            "RegistryNNumber": "N100",
            "AircraftMake": "BOEING",
            "AircraftModel": "737",
            "PartName": "TUBING",
            "JASCCode": "2910",
            "Discrepancy": "SUPPLEMENTAL REPORT FOR (ORIG24_1): REPLACED TUBING",
        },
    ]
    pd.DataFrame(rows_2023).to_csv(raw_dir / "SDR-2023.csv", index=False)
    pd.DataFrame(rows_2024).to_csv(raw_dir / "SDR-2024.csv", index=False)

    pairs_path = base / "pairs.csv"
    pd.DataFrame(
        [
            {
                "superseded_record_id": "ORIG24_1",
                "superseding_record_id": "CORR24_1",
                "tail_number": "N100",
                "superseding_part": "TUBING",
                "source_year": "2024",
            }
        ]
    ).to_csv(pairs_path, index=False)

    splits_path = base / "splits.json"
    splits_path.write_text(
        json.dumps({"train_years": [2023], "tune_years": [2024], "test_years": [2025]}),
        encoding="utf-8",
    )
    return raw_dir, pairs_path, splits_path


def test_suite_b_b7_and_canonical_metrics(tmp_path):
    raw_dir, pairs_path, splits_path = _write_synthetic_dataset(tmp_path)
    cfg = SuiteBConfig(
        raw_dir=raw_dir,
        pairs_path=pairs_path,
        splits_path=splits_path,
        split="tune",
        b7_config=V2Config(
            expand=True,
            canon=True,
            fleet_cap=None,
            use_dense=False,
            use_assoc=True,
            use_graph=True,
            use_rerank=False,
            assoc_min_part_support=2,
            assoc_min_token_df=1,
            assoc_max_token_df_ratio=1.0,
        ),
        rerank_backend="none",
    )
    res = run_suite_b(cfg, ranker="b7")
    assert res["ranker"] == "b7"
    assert res["pairs_evaluated"] == 1
    assert res["canonical_top5_accuracy"] == 1.0
    assert "v2_config" in res


def test_tune_b7_helpers_and_refuses_test_split(tmp_path):
    proc = subprocess.run(
        [sys.executable, "-m", "evaluation.tune_b7", "--split", "test"],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
    )
    assert proc.returncode != 0
    assert "test" in (proc.stderr + proc.stdout).lower()

    # Acceptance gate helper checks
    assert _better({"top5_accuracy": 0.50, "top1_accuracy": 0.25}, {"top5_accuracy": 0.48, "top1_accuracy": 0.25})
    assert not _better({"top5_accuracy": 0.55, "top1_accuracy": 0.20}, {"top5_accuracy": 0.48, "top1_accuracy": 0.25})

    raw_dir, pairs_path, _ = _write_synthetic_dataset(tmp_path)
    df = pd.concat(
        [pd.read_csv(raw_dir / "SDR-2023.csv", dtype=str), pd.read_csv(raw_dir / "SDR-2024.csv", dtype=str)],
        ignore_index=True,
    ).fillna("")
    df["_submitted_dt"] = pd.to_datetime(df["SubmissionDate"], utc=True)
    df = df.sort_values("_submitted_dt").reset_index(drop=True)
    pairs = pd.read_csv(pairs_path, dtype=str).fillna("")
    pairs["_part_target"] = pairs["superseding_part"].str.upper()
    pairs["_part_target_canon"] = "TUBE"
    queries = _extract_queries(df, pairs)
    prep = V2PreparedCorpus(df, None, build_raw_bm25=True, build_expanded_bm25=True)
    assoc = SymptomPartAssociation.fit(
        df.iloc[:12]["Discrepancy"].tolist(),
        df.iloc[:12]["PartName"].tolist(),
        min_part_support=2,
        min_token_df=1,
        max_token_df_ratio=1.0,
    )
    cache = _ChannelCache(prep, queries, None, None, assoc, assoc, CrossEncoderReranker(backend="none"))
    res = _eval_config(cache, V2Config(use_dense=False, use_rerank=False), "smoke")
    assert res["n"] == 1
    best_cfg, best_res, hist = _run_greedy_sweep(cache, name="lite", use_dense=False, allow_rerank=False)
    assert isinstance(best_cfg, V2Config)
    assert hist and best_res["n"] == 1
    with pytest.raises(ValueError):
        best_cfg.save(tmp_path / "cfg.json")
        V2Config.load(tmp_path / "cfg.json")
        raise ValueError("roundtrip_ok")
