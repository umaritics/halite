"""The error-reading aid: which pairs count as errors, how they are drawn, and what the CSV holds."""
from __future__ import annotations

import csv
import hashlib
import json

import pytest

from integrity.bench import errors
from integrity.bench.corpus import _REQUIRED_COLUMNS
from integrity.bench.run import system_report


def _record(pair_id, label, predicted_label, *, rank=1, screen=0.9, kind=None):
    return {
        "pair_id": pair_id, "label": label, "kind": kind or ("positive" if label else "hard_negative"),
        "predicted_label": predicted_label, "parse_failed": False, "passes": 2, "seconds": 1.0,
        "vote_agreement": 1.0, "vote_labels": [predicted_label, predicted_label],
        "screen": {"screen_score": screen}, "containment_rank": rank,
    }


def test_errors_are_those_of_the_deployed_system():
    records = [
        _record("a", 1, "supersedes"),                # found
        _record("b", 1, "supersedes", rank=2),        # true prior not first: staging never asks the model
        _record("c", 1, "supersedes", screen=0.1),    # screened out
        _record("d", 0, "supersedes"),                # false link
        _record("e", 0, "no_conflict"),               # right
        _record("f", 1, "no_conflict"),               # model said no
    ]
    assert [errors.error_type(r) for r in records] == [
        None, "missed_correction", "missed_correction", "false_link", None, "missed_correction",
    ]


def test_predicted_as_deployed_matches_system_report():
    records = [_record(str(i), i % 2, label, rank=1 + i % 3, screen=(i % 5) / 4)
               for i, label in enumerate(["supersedes", "no_conflict", "partial_supersedes", "contradicts"] * 6)]
    confusion = system_report(records, cascaded=True, seed=1, top_candidate_only=True)["confusion"]
    predicted = [errors.predicted_as_deployed(r) for r in records]
    assert confusion["tp"] == sum(p and r["label"] == 1 for p, r in zip(predicted, records))
    assert confusion["fp"] == sum(p and r["label"] == 0 for p, r in zip(predicted, records))


def test_draw_takes_half_of_each_type_and_fills_from_the_other():
    missed = [_record(f"m{i}", 1, "no_conflict") for i in range(40)]
    false_links = [_record(f"f{i}", 0, "supersedes") for i in range(3)]
    drawn = errors.draw_errors(missed + false_links, 30, seed=7)
    assert len(drawn) == 30
    assert sum(errors.error_type(r) == "false_link" for r in drawn) == 3

    many_false = [_record(f"f{i}", 0, "supersedes") for i in range(40)]
    drawn = errors.draw_errors(missed + many_false, 30, seed=7)
    assert sum(errors.error_type(r) == "false_link" for r in drawn) == 15


def test_draw_is_seeded():
    pool = [_record(f"m{i}", 1, "no_conflict") for i in range(50)]
    assert errors.draw_errors(pool, 10, seed=3) == errors.draw_errors(list(reversed(pool)), 10, seed=3)
    assert errors.draw_errors(pool, 10, seed=3) != errors.draw_errors(pool, 10, seed=4)


def _raw_row(record_id, tail, text):
    row = {column: "" for column in _REQUIRED_COLUMNS}
    row.update({"OperatorControlNumber": record_id, "RegistryNNumber": tail, "DifficultyDate": "01/02/2024",
                "SubmissionDate": "2024-01-03T10:00:00.000-05:00", "PartName": "VALVE", "JASCCode": "2130",
                "Discrepancy": text})
    return row


def _write_fixture(tmp_path, split="select"):
    raw = tmp_path / "raw"
    raw.mkdir()
    with open(raw / "SDR-2024.csv", "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(_REQUIRED_COLUMNS))
        writer.writeheader()
        writer.writerow(_raw_row("NEW1", "N1", "SUPPLEMENTAL REPORT FOR (OLD1): VALVE REPLACED."))
        writer.writerow(_raw_row("OLD1", "N1", "VALVE LEAKING."))
    bench = tmp_path / "bench_2024_M2.jsonl"
    pair = {"pair_id": "NEW1|OLD1", "label": 1, "kind": "positive",
            "new": {"record_id": "NEW1", "text": "VALVE REPLACED."}, "prior": {"record_id": "OLD1", "text": "VALVE LEAKING."}}
    bench.write_text(json.dumps(pair) + "\n", encoding="utf-8")
    bench.with_suffix(".manifest.json").write_text(json.dumps({"split": split, "year": 2024, "masking": "M2"}), encoding="utf-8")
    predictions = tmp_path / "bench_2024_M2__phi4-mini__v1__cascade.jsonl"
    predictions.write_text(json.dumps(_record("NEW1|OLD1", 1, "no_conflict")) + "\n", encoding="utf-8")
    predictions.with_name(predictions.name + ".config.json").write_text(
        json.dumps({"bench_sha256": hashlib.sha256(bench.read_bytes()).hexdigest()}), encoding="utf-8")
    return bench, predictions, raw


def test_csv_holds_unmasked_texts_and_an_empty_notes_column(tmp_path):
    bench, predictions, raw = _write_fixture(tmp_path)
    out = tmp_path / "out" / "errors.csv"
    summary = errors.write_errors(bench, predictions, raw, out, n=30, seed=1)
    assert summary["errors"] == {"missed_correction": 1, "false_link": 0}
    rows = list(csv.DictReader(open(out, encoding="utf-8")))
    assert len(rows) == 1
    assert rows[0]["new_text"].startswith("SUPPLEMENTAL REPORT FOR (OLD1)")
    assert rows[0]["prior_text"] == "VALVE LEAKING."
    assert rows[0]["error_type"] == "missed_correction"
    assert rows[0]["reader_notes"] == ""


def test_refuses_the_test_split(tmp_path):
    bench, predictions, raw = _write_fixture(tmp_path, split="test")
    with pytest.raises(PermissionError):
        errors.write_errors(bench, predictions, raw, tmp_path / "e.csv")
    assert errors.main(["--bench", str(bench), "--predictions", str(predictions), "--raw-dir", str(raw),
                        "--out", str(tmp_path / "e.csv")]) == 2


def test_refuses_predictions_from_another_bench(tmp_path):
    bench, predictions, raw = _write_fixture(tmp_path)
    bench.write_text(bench.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(ValueError):
        errors.write_errors(bench, predictions, raw, tmp_path / "e.csv")
