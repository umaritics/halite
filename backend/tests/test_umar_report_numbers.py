"""Verify every metric and ID cited in Umar's final report draft & error sheets against committed logs."""
from __future__ import annotations

import csv
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
LOGS_DIR = REPO_ROOT / "docs" / "mid1" / "logs"
UMAR_WORK = REPO_ROOT / "docs" / "work" / "umar"
REPORT_DRAFT = REPO_ROOT / "docs" / "fyp1-final" / "UMAR_FINAL_REPORT_DRAFT.md"
SLIDES_DRAFT = REPO_ROOT / "docs" / "fyp1-final" / "UMAR_DEFENSE_SLIDES.md"


def _load_json(name: str) -> dict:
    return json.loads((LOGS_DIR / name).read_text(encoding="utf-8"))


def test_report_and_slides_match_committed_logs():
    report = REPORT_DRAFT.read_text(encoding="utf-8")
    slides = SLIDES_DRAFT.read_text(encoding="utf-8")

    # Suite B 2024 tune (n=345)
    tune = _load_json("suite_b_tune_2024_all.json")["runs"]
    tune_b5 = next(r for r in tune if r["ranker"] == "b5")
    assert tune_b5["pairs_evaluated"] == 345
    assert f"{tune_b5['top1_accuracy'] * 100:.1f}%" in report  # 27.0%
    assert f"{tune_b5['top5_accuracy'] * 100:.1f}%" in report  # 47.0%

    # Suite B 2025 test (n=141)
    test_all = _load_json("suite_b_test_2025_all_rankers.json")["runs"]
    b5 = next(r for r in test_all if r["ranker"] == "b5")
    b2 = next(r for r in test_all if r["ranker"] == "b2")
    b3 = next(r for r in test_all if r["ranker"] == "b3")
    b4 = _load_json("suite_b_test_2025_b4.json")["runs"][0]
    b5_triple = _load_json("suite_b_test_2025_b5_triple.json")["runs"][0]
    b6 = _load_json("suite_b_test_2025_b6.json")["runs"][0]

    for run in (b5, b2, b3, b4, b5_triple, b6):
        assert run["pairs_evaluated"] == 141
        pct_top1 = f"{run['top1_accuracy'] * 100:.1f}%"
        pct_top5 = f"{run['top5_accuracy'] * 100:.1f}%"
        assert pct_top1 in report, f"Missing {run['ranker']} top1 {pct_top1} in report"
        assert pct_top5 in report, f"Missing {run['ranker']} top5 {pct_top5} in report"

    assert f"{b5['top1_accuracy'] * 100:.1f}%" in slides
    assert f"{b4['top1_accuracy'] * 100:.1f}%" in slides

    # Latency NFR-02
    lat = _load_json("latency_mid_heuristic.json")
    assert f"{lat['p50_ms']} ms" in report
    assert f"{lat['p95_ms']} ms" in report
    assert f"{lat['p95_ms']} ms" in slides

    # RQ3 2025 (n=82) and 2024 (n=160)
    rq3_25 = _load_json("rq3_test_2025.json")
    rq3_24 = _load_json("rq3_tune_2024.json")
    assert f"n={rq3_25['pairs_evaluated']}" in report
    assert f"n={rq3_24['pairs_evaluated']}" in report


def test_error_analysis_sheets_and_narrative_sample_complete():
    sheet_path = UMAR_WORK / "error_analysis_2025_b2_sheet.csv"
    draft_path = UMAR_WORK / "error_analysis_2025_b2_draft.csv"
    md_path = UMAR_WORK / "error_analysis_2025_b2_classified_draft.md"
    narratives_path = UMAR_WORK / "narrative_sample_100.csv"

    with sheet_path.open(encoding="utf-8") as f:
        sheet_rows = list(csv.DictReader(f))
    with draft_path.open(encoding="utf-8") as f:
        draft_rows = list(csv.DictReader(f))
    with narratives_path.open(encoding="utf-8") as f:
        narrative_rows = list(csv.DictReader(f))

    assert len(sheet_rows) == 30
    assert len(draft_rows) == 30
    assert len(narrative_rows) == 100
    assert [r["superseded_record_id"] for r in sheet_rows] == [
        r["superseded_record_id"] for r in draft_rows
    ]
    assert all(r["human_cause_category"].strip() for r in draft_rows)
    assert all(r["human_notes"].strip() for r in draft_rows)

    md_text = md_path.read_text(encoding="utf-8")
    for row in draft_rows:
        assert row["superseded_record_id"] in md_text
