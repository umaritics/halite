"""Shared test fixtures for the Record Integrity calibration tests: a synthetic bench split with fake predictions."""
import hashlib
import json

SIGNALS = {"classification_supersedes": True, "classification_vote_agreement": 1.0}


def write_split(tmp_path, year, split, masking="M2", n_reports=12, model="m", prompt="v1"):
    directory = tmp_path / str(year)
    directory.mkdir()
    pairs, predictions = [], []
    for report in range(n_reports):
        for k, label in enumerate((1, 0, 0)):
            pid = f"R{year}{report}|P{k}"
            pairs.append({
                "pair_id": pid, "kind": "positive" if label else "hard_negative", "label": label, "masking": masking,
                "n_candidates": 3 + k, "ranks": {"containment": 1 + (k * 2 + report) % 4 * (1 - label) + label},
                "rank": 1 + k,
                "new": {
                    "record_id": f"R{year}{report}", "text": f"SEAL LEAKING AT PUMP FLANGE {report}", "part_name": "PUMP",
                    "jasc_code": "2910", "part_location": "LH", "occurred_at": "2024-03-01",
                    "submitted_at": "2024-03-05T10:00:00+00:00",
                },
                "prior": {
                    "record_id": f"P{k}", "text": "SEAL LEAKING AT PUMP FLANGE" + " X" * k, "part_name": "PUMP" if label else "VALVE",
                    "jasc_code": "2910", "part_location": "LH", "occurred_at": "2024-03-01",
                    "submitted_at": f"2024-03-0{2 + k}T10:00:00+00:00",
                },
            })
            predictions.append({
                "pair_id": pid, "predicted_label": "supersedes" if (label or report % 5 == 0) else "no_conflict",
                "vote_agreement": 1.0 if label else 0.6, "parse_failed": False, "handweighted_signals": SIGNALS,
            })
    bench = directory / f"bench_{year}_{masking}.jsonl"
    bench.write_text("".join(json.dumps(p) + "\n" for p in pairs), encoding="utf-8")
    bench.with_suffix(".manifest.json").write_text(json.dumps({
        "year": year, "split": split, "masking": masking, "counts": {}, "positives_hidden_by_history_cap": 0,
    }), encoding="utf-8")
    preds = directory / f"bench_{year}_{masking}__{model}__{prompt}__cascade.jsonl"
    preds.write_text("".join(json.dumps(p) + "\n" for p in predictions), encoding="utf-8")
    (directory / (preds.name + ".config.json")).write_text(json.dumps({
        "bench_sha256": hashlib.sha256(bench.read_bytes()).hexdigest(), "model": model, "prompt": prompt,
    }), encoding="utf-8")
    return bench, preds
