"""Verify aggregate grounding scoring of collected model-comparison journals."""
from __future__ import annotations

import hashlib
import json

from pathlib import Path
from investigation.experiments.score_reference_grounding import score_directory


def test_score_directory_separates_evidence_and_no_evidence_arms(tmp_path):
    packet = {
        "version": "interactive-model-prompts-v1",
        "held_out_2025_used": False,
        "cases": [
            *[
                {
                    "case_id": f"F{i}",
                    "task": "facts",
                    "year": 2024,
                    "observation": f"hydraulic leak {i}",
                    "evidence": [{"record_id": f"SWIA202401010000{i}", "part_name": "PUMP", "text": "Pump leak."}],
                }
                for i in range(10)
            ],
            *[
                {
                    "case_id": f"P{i}",
                    "task": "prose",
                    "year": 2024,
                    "observation": f"hydraulic leak {i}",
                    "evidence": [
                        {
                            "record_id": f"SWIA202402010000{i}",
                            "part_name": "PUMP",
                            "text": "Hydraulic pump seal leaking at fitting.",
                        }
                    ],
                }
                for i in range(10)
            ],
        ],
    }
    from investigation.experiments.model_prompts import fingerprint

    packet["packet_sha256"] = fingerprint(packet)
    comp = tmp_path / "comparison"
    comp.mkdir()
    (comp / "packet.json").write_text(json.dumps(packet), encoding="utf-8")
    (comp / "manifest.json").write_text(
        json.dumps(
            {
                "plan": {
                    "timeout_seconds": 600,
                    "models": ["phi4-mini"],
                    "model_identities": {"phi4-mini": {"name": "phi4-mini", "digest": "abc"}},
                }
            }
        ),
        encoding="utf-8",
    )
    (comp / "results.json").write_text(
        json.dumps({"measurement_role": "staging_reference", "packet_sha256": packet["packet_sha256"]}),
        encoding="utf-8",
    )

    rows = []
    for i in range(10):
        rows.append({
            "model": "phi4-mini",
            "case_id": f"F{i}",
            "task": "facts",
            "arm": "evidence",
            "wall_seconds": 10.0,
            "raw": {
                "model": "phi4-mini",
                "done": True,
                "message": {"content": json.dumps({"symptoms": ["leak"], "observations": [], "checks_done": [], "ruled_out": []})},
            },
        })
        rows.append({
            "model": "phi4-mini",
            "case_id": f"P{i}",
            "task": "prose",
            "arm": "evidence",
            "wall_seconds": 20.0,
            "raw": {
                "model": "phi4-mini",
                "done": True,
                "message": {"content": f"Hydraulic pump seal leaking at fitting [SWIA202402010000{i}]."},
            },
        })
        rows.append({
            "model": "phi4-mini",
            "case_id": f"P{i}",
            "task": "prose",
            "arm": "no_evidence",
            "wall_seconds": 15.0,
            "raw": {
                "model": "phi4-mini",
                "done": True,
                "message": {"content": "Check the hydraulic system pump seal without record citations."},
            },
        })
    (comp / "responses.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")

    gpath = tmp_path / "grounding.json"
    eval_sha = hashlib.sha256(b"eval").hexdigest()
    gpath.write_text(
        json.dumps(
            {
                "status": "experimental",
                "label_result_sha256": eval_sha,
                "parameters": {"theta_lo": 0.4, "theta_hi": 1.0, "lexical_weight": 1, "whitelist": [], "provenance": "unit test"},
            }
        ),
        encoding="utf-8",
    )

    out = score_directory(comp, gpath, source_run_id="999")
    assert out["provider_errors"] == 0
    by_key = {(r["arm"], r["task"]): r for r in out["summaries"]}
    assert by_key[("evidence", "prose")]["unsupported_rate"] == 0.0
    assert by_key[("evidence", "prose")]["sentence_levels"]["supported"] == 10
    assert by_key[("no_evidence", "prose")]["unsupported_rate"] == 1.0
    assert by_key[("no_evidence", "prose")]["sentence_levels"]["uncited"] == 10


def test_committed_staging_reference_600s_summary_is_complete_and_consistent():
    summary_path = (
        Path(__file__).resolve().parents[1]
        / "investigation"
        / "experiments"
        / "results"
        / "staging_reference_600s_v1"
        / "summary.json"
    )
    data = json.loads(summary_path.read_text(encoding="utf-8"))
    assert data["source_run_id"] == "47524371435"
    assert data["timeout_seconds"] == 600
    assert data["n_attempts"] == 30
    assert data["n_responses"] == 30
    assert data["provider_errors"] == 0
    assert data["held_out_2025_used"] is False
    by_key = {(r["arm"], r["task"]): r for r in data["summaries"]}
    assert by_key[("evidence", "facts")]["valid_output_share"] == 1.0
    assert by_key[("evidence", "prose")]["citation_occurrences"] == 66
    assert round(by_key[("evidence", "prose")]["in_evidence_citation_share"], 4) == 0.9697
    assert by_key[("no_evidence", "prose")]["unsupported_rate"] == 1.0
    assert by_key[("no_evidence", "prose")]["citation_occurrences"] == 0
