"""Unit and smoke tests covering Umar's WP-U0, WP-U2, Suite A, protocol, and error-analysis tooling."""
from __future__ import annotations

import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from common.faa_text import (
    classify_part_change,
    extract_cited_record_ids,
    normalise_part_name,
    split_symptom_and_finding,
    strip_boilerplate,
    tokenize_faa,
)
from evaluation.bm25 import BM25Index
from evaluation.metrics import mrr, ndcg_at_k, paired_bootstrap_ci, recall_at_k
from evaluation.protocol import assert_no_leak
from evaluation.suite_a import SuiteAConfig, run_suite_a
from evaluation.error_analysis_export import collect_failure_worksheet, sample_narratives_for_review
from scripts.fetch_sdr_data import deduplicate, extract_ground_truth_pairs


def test_faa_text_split_boilerplate_and_tokenize():
    raw = (
        "AIRCRAFT WAS GROUNDED: EMERGENCY CEILING LIGHT INOPERATIVE. "
        "**SUPPLEMENTAL REPORT FOR (AALA202412230156): FOUND LOOSE CONNECTOR "
        "PER AMM 33-51-00**(CLOSED)."
    )
    symptom, finding = split_symptom_and_finding(raw)
    assert "EMERGENCY CEILING LIGHT INOPERATIVE" in symptom
    assert "FOUND LOOSE CONNECTOR" in finding
    assert extract_cited_record_ids(raw) == ["AALA202412230156"]

    cleaned = strip_boilerplate(raw)
    assert "AIRCRAFT WAS GROUNDED:" not in cleaned
    assert "(CLOSED)" not in cleaned
    assert "**" not in cleaned

    tokens = tokenize_faa(raw)
    assert "33-51-00" in tokens
    assert "ATA33" in tokens
    assert classify_part_change("LIGHT", "ELEC CONNECTOR") == "named_to_named"
    assert classify_part_change("UNKNOWN", "RELAY") == "unknown_to_named"
    assert classify_part_change("PUMP", "pump") == "same"
    assert normalise_part_name("not reported") == ""


def test_fetch_sdr_ground_truth_pairs_and_dedupe():
    df = pd.DataFrame(
        [
            {
                "OperatorControlNumber": "ORIG10001",
                "DifficultyDate": "01/01/2025",
                "SubmissionDate": "2025-01-02T09:00:00-05:00",
                "RegistryNNumber": "N801NN",
                "PartName": "LIGHT",
                "JASCCode": "3350",
                "Discrepancy": "Emergency light inoperative. SUPPLEMENTAL REPORT WILL BE SUBMITTED(OPEN).",
            },
            {
                "OperatorControlNumber": "ORIG10001_DUP",
                "DifficultyDate": "01/01/2025",
                "SubmissionDate": "2025-01-02T09:00:00-05:00",
                "RegistryNNumber": "N801NN",
                "PartName": "LIGHT",
                "JASCCode": "3350",
                "Discrepancy": "Emergency light inoperative SUPPLEMENTAL REPORT WILL BE SUBMITTED(OPEN)",
            },
            {
                "OperatorControlNumber": "CORR10002",
                "DifficultyDate": "01/01/2025",
                "SubmissionDate": "2025-01-05T10:00:00-05:00",
                "RegistryNNumber": "N801NN",
                "PartName": "CONNECTOR",
                "JASCCode": "3397",
                "Discrepancy": "SUPPLEMENTAL REPORT FOR (ORIG10001): Replaced loose connector.",
            },
            {
                "OperatorControlNumber": "WRONGTAIL1",
                "DifficultyDate": "01/01/2025",
                "SubmissionDate": "2025-01-06T10:00:00-05:00",
                "RegistryNNumber": "N999ZZ",
                "PartName": "SWITCH",
                "JASCCode": "3350",
                "Discrepancy": "SUPPLEMENTAL REPORT FOR (ORIG10001): Tail mismatch should discard.",
            },
        ]
    )
    deduped, dropped = deduplicate(df)
    assert dropped == 1
    pairs_df, discards = extract_ground_truth_pairs(deduped)
    assert len(pairs_df) == 1
    assert pairs_df.iloc[0]["superseded_record_id"] == "ORIG10001"
    assert pairs_df.iloc[0]["superseding_record_id"] == "CORR10002"
    assert pairs_df.iloc[0]["part_change"] == "named_to_named"
    assert pairs_df.iloc[0]["jasc_change"] == "changed"
    assert discards.get("tail_mismatch") == 1


def test_bm25_hand_computed_toy_corpus():
    """
    Hand calculation for BM25Index(k1=1.5, b=0.75) on 5 2-token docs:
      d0: PUMP LEAK       (dl=2)
      d1: VALVE LEAK      (dl=2)
      d2: SENSOR FAULT    (dl=2)
      d3: SWITCH OPEN     (dl=2)
      d4: LIGHT DIM       (dl=2)
    N=5, avgdl=2.0. Query='PUMP':
      df('PUMP') = 1 -> IDF = ln(1 + (5 - 1 + 0.5) / (1 + 0.5)) = ln(4.0)
      In d0: tf=1, denom = 1 + 1.5*(1 - 0.75 + 0.75*(2/2)) = 2.5 -> tf*(1.5+1)/2.5 = 1.0
      Exact d0 score == ln(4.0), all other docs == 0.0.
    """
    docs = ["PUMP LEAK", "VALVE LEAK", "SENSOR FAULT", "SWITCH OPEN", "LIGHT DIM"]
    idx = BM25Index(docs, k1=1.5, b=0.75)
    scores = idx.score("PUMP")
    assert scores[0] == pytest.approx(math.log(4.0), rel=1e-6)
    assert all(s == 0.0 for s in scores[1:])


def test_protocol_assert_no_leak_catches_violations():
    q_ts = datetime(2025, 3, 1, tzinfo=timezone.utc)
    assert_no_leak(
        "Q1",
        q_ts,
        [{"record_id": "R0", "_submitted_dt": datetime(2025, 2, 1, tzinfo=timezone.utc)}],
        excluded_ids={"EXCL"},
    )

    with pytest.raises(AssertionError, match="Temporal leak"):
        assert_no_leak(
            "Q1",
            q_ts,
            [{"record_id": "R_FUTURE", "_submitted_dt": datetime(2025, 3, 1, tzinfo=timezone.utc)}],
        )

    with pytest.raises(AssertionError, match="excluded/same-chain"):
        assert_no_leak(
            "Q1",
            q_ts,
            [{"record_id": "CORR1", "_submitted_dt": datetime(2025, 2, 1, tzinfo=timezone.utc)}],
            excluded_ids={"CORR1"},
        )


def test_suite_a_metrics_and_smoke_run(tmp_path: Path):
    assert recall_at_k([2, 0, 1], total_relevant=4, k=3) == pytest.approx(0.5)
    assert mrr([0, 1, 2]) == pytest.approx(0.5)
    assert ndcg_at_k([2, 1], k=2, total_grade_counts=(1, 1)) == pytest.approx(1.0)
    diff, lo, hi = paired_bootstrap_ci([1.0, 1.0, 0.0], [0.0, 0.0, 0.0], samples=100, seed=42)
    assert diff > 0 and lo <= diff <= hi

    raw = tmp_path / "raw"
    raw.mkdir()
    rows = [
        {"OperatorControlNumber": "R1", "DifficultyDate": "01/01/2025", "SubmissionDate": "2025-01-02T10:00:00Z", "RegistryNNumber": "N1", "AircraftMake": "BOEING", "AircraftModel": "737", "PartName": "PUMP", "JASCCode": "2900", "Discrepancy": "Hydraulic pump pressure low during climb"},
        {"OperatorControlNumber": "R2", "DifficultyDate": "01/05/2025", "SubmissionDate": "2025-01-06T10:00:00Z", "RegistryNNumber": "N2", "AircraftMake": "BOEING", "AircraftModel": "737", "PartName": "LIGHT", "JASCCode": "3350", "Discrepancy": "Emergency exit sign dark at row 12"},
        {"OperatorControlNumber": "R3", "DifficultyDate": "02/01/2025", "SubmissionDate": "2025-02-02T10:00:00Z", "RegistryNNumber": "N3", "AircraftMake": "BOEING", "AircraftModel": "737", "PartName": "PUMP", "JASCCode": "2900", "Discrepancy": "Hydraulic pump pressure drop noticed"},
    ]
    pd.DataFrame(rows).to_csv(raw / "SDR-2025.csv", index=False)

    res = run_suite_a(SuiteAConfig(raw_dir=raw, sample_size=5, mask_part=True), ranker="b2")
    assert res["suite"] == "A-masked"
    assert res["queries_evaluated"] == 3
    assert res["ndcg_at_10"] > 0

    pairs_path = tmp_path / "pairs.csv"
    pd.DataFrame([
        {
            "superseded_record_id": "R1",
            "superseding_record_id": "R3",
            "tail_number": "N1",
            "source_year": "2025",
            "superseding_part": "VALVE",
        }
    ]).to_csv(pairs_path, index=False)
    failures = collect_failure_worksheet(
        raw_dir=raw, pairs_path=pairs_path, splits_path=None, split="all", ranker="b2", limit=10
    )
    assert len(failures) == 1
    assert failures[0]["human_cause_category"] == ""
    assert failures[0]["human_notes"] == ""

    samples = sample_narratives_for_review(raw, count=2, seed=42)
    assert len(samples) == 2
    assert samples[0]["human_abbreviations_found"] == ""
