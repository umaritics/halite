"""Score collected staging-reference prose responses with calibrated grounding parameters.

Reads an existing comparison/ directory (packet.json, manifest.json, responses.jsonl)
and a grounding parameters JSON (e.g. grounding_params_experimental.json), re-runs
assess() cleanly without network or new model calls, and writes an aggregate summary
comparing evidence-grounded prose against the paired no-evidence baseline.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import statistics

from investigation.experiments.model_compare import assess, load_packet, load_parameters, read_rows, summarize


def score_directory(comparison_dir: Path, grounding_path: Path, *, source_run_id: str | None = None) -> dict:
    comparison_dir = Path(comparison_dir)
    grounding_path = Path(grounding_path)
    packet = load_packet(comparison_dir / "packet.json")
    manifest = json.loads((comparison_dir / "manifest.json").read_text(encoding="utf-8"))
    results = json.loads((comparison_dir / "results.json").read_text(encoding="utf-8"))
    rows = read_rows(comparison_dir / "responses.jsonl")
    params, checker = load_parameters(grounding_path)
    cases = {c["case_id"]: c for c in packet["cases"]}

    reassessed_rows = []
    level_counts: dict[tuple[str, str], Counter] = {}
    for row in rows:
        case = cases[row["case_id"]]
        baseline = row["arm"] == "no_evidence"
        item = {k: v for k, v in row.items() if k != "assessment"}
        if not row.get("error"):
            assessment = assess(row["raw"], case, baseline=baseline, parameters=params)
            item["assessment"] = assessment
            if case["task"] == "prose" and assessment.get("grounding"):
                key = (row["arm"], case["task"])
                bucket = level_counts.setdefault(key, Counter())
                for sent in assessment["grounding"]["sentences"]:
                    bucket[sent["level"]] += 1
        reassessed_rows.append(item)

    summaries = summarize(reassessed_rows)
    for row in summaries:
        key = (row["arm"], row["task"])
        counts = level_counts.get(key, Counter())
        if row["task"] == "prose":
            row["sentence_levels"] = {
                "supported": counts.get("supported", 0),
                "weak": counts.get("weak", 0),
                "unsupported": counts.get("unsupported", 0),
                "uncited": counts.get("uncited", 0),
                "unrated": counts.get("unrated", 0),
            }
            group_rows = [r for r in reassessed_rows if (r["arm"], r["task"]) == key]
            row["failed_attempts"] = sum(bool(r.get("error")) for r in group_rows)
            row["wall_seconds_max"] = max((r["wall_seconds"] for r in group_rows), default=None)
            row["wall_seconds_min"] = min((r["wall_seconds"] for r in group_rows), default=None)
            ok_times = [r["wall_seconds"] for r in group_rows if not r.get("error")]
            row["wall_seconds_mean_successful"] = statistics.mean(ok_times) if ok_times else None

    journal_sha = hashlib.sha256((comparison_dir / "responses.jsonl").read_bytes()).hexdigest()
    return {
        "version": "staging-reference-grounding-v1",
        "source_run_id": source_run_id,
        "measurement_role": results["measurement_role"],
        "timeout_seconds": manifest["plan"]["timeout_seconds"],
        "models": manifest["plan"]["models"],
        "model_identities": manifest["plan"]["model_identities"],
        "packet_sha256": results["packet_sha256"],
        "journal_sha256": journal_sha,
        "n_attempts": len(reassessed_rows),
        "n_responses": sum(not r.get("error") for r in reassessed_rows),
        "provider_errors": sum(bool(r.get("error")) for r in reassessed_rows),
        "checker": checker,
        "parameters": {
            "theta_lo": params.theta_lo,
            "theta_hi": params.theta_hi,
            "lexical_weight": params.lexical_weight,
            "provenance": params.provenance,
        },
        "held_out_2025_used": False,
        "summaries": summaries,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comparison", required=True)
    parser.add_argument("--grounding", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--run-id", default=None)
    args = parser.parse_args()
    summary = score_directory(Path(args.comparison), Path(args.grounding), source_run_id=args.run_id)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
