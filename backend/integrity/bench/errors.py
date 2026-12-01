"""Draw model errors for a person to read, with the unmasked report texts beside them.

Run:  python -m integrity.bench.errors --bench <bench_2024_M2.jsonl> --predictions <predictions .jsonl>
        --raw-dir <dir with SDR-<year>.csv> --out <model_errors_2024_M2_v1.csv>

The benchmark scores the model on masked text, but a reader judging why the model was wrong needs the
reports as they were filed. The errors are those of the system as staging runs it (top candidate only,
then the screen, then the model's label), because those are the mistakes staging would make. The CSV is
written under backend/data/processed/ (git-ignored): it holds FAA report text and is never committed.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import sys
from pathlib import Path

from integrity.bench.build import DEFAULT_SEED, _source_files
from integrity.bench.corpus import load_year
from integrity.bench.run import POSITIVE_LABELS, load_bench, read_predictions
from services.conflict_engine import CASCADE_SCREEN_THRESHOLD

ERROR_TYPES = ("missed_correction", "false_link")
COLUMNS = (
    "pair_id", "error_type", "kind", "true_label", "model_label", "vote_labels", "vote_agreement",
    "screen_score", "containment_rank", "new_record_id", "prior_record_id", "new_submitted_at",
    "prior_submitted_at", "new_part_name", "prior_part_name", "new_jasc_code", "prior_jasc_code",
    "new_text", "prior_text", "reader_notes",
)


def predicted_as_deployed(record: dict) -> bool:
    """The deployed_end_to_end answer for one stored prediction, the same rule as run.system_report.

    Staging sends only its first candidate to the model, and the screen answers "no" below its
    threshold without a model call; only a pair past both can be linked.
    """
    if record["containment_rank"] != 1:
        return False
    if record["screen"]["screen_score"] < CASCADE_SCREEN_THRESHOLD:
        return False
    return record["predicted_label"] in POSITIVE_LABELS


def error_type(record: dict) -> str | None:
    predicted = predicted_as_deployed(record)
    if record["label"] == 1 and not predicted:
        return "missed_correction"
    if record["label"] == 0 and predicted:
        return "false_link"
    return None


def draw_errors(records: list[dict], n: int, seed: int) -> list[dict]:
    """Up to n errors by seeded draw, half of each type where both have enough.

    Missed corrections far outnumber false links in a run like this, so a plain draw would show the
    reader almost no false links; a type that runs short leaves its places to the other.
    """
    pools = {kind: sorted((r for r in records if error_type(r) == kind), key=lambda r: r["pair_id"])
             for kind in ERROR_TYPES}
    rng = random.Random(seed)
    for pool in pools.values():
        rng.shuffle(pool)
    half = n // 2
    take_false = min(len(pools["false_link"]), max(half, n - len(pools["missed_correction"])))
    take_missed = min(len(pools["missed_correction"]), n - take_false)
    drawn = pools["missed_correction"][:take_missed] + pools["false_link"][:take_false]
    return sorted(drawn, key=lambda r: (r["label"] == 0, r["pair_id"]))


def _check_predictions(bench_path: Path, predictions_path: Path) -> None:
    config_path = predictions_path.with_name(predictions_path.name + ".config.json")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if config["bench_sha256"] != hashlib.sha256(bench_path.read_bytes()).hexdigest():
        raise ValueError(f"{predictions_path.name} was made against a different bench file")


def write_errors(bench_path, predictions_path, raw_dir, out_path, *, n: int = 30, seed: int = DEFAULT_SEED) -> dict:
    """Write the CSV and return counts. Refuses the held-out test split: errors there are read once, later."""
    bench_path, predictions_path, out_path = Path(bench_path), Path(predictions_path), Path(out_path)
    rows, manifest, _ = load_bench(bench_path)
    if manifest["split"] == "test":
        raise PermissionError(f"{bench_path.name} is the held-out test split; its errors are not drawn here")
    _check_predictions(bench_path, predictions_path)
    records = read_predictions(predictions_path)
    pairs = {row["pair_id"]: row for row in rows}
    scored = [records[pid] for pid in sorted(records) if pid in pairs]
    drawn = draw_errors(scored, n, seed)

    texts = {}
    for year, path in _source_files(Path(raw_dir), manifest["year"]):
        for record in load_year(path, year)[0]:
            texts.setdefault(record["record_id"], record)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        for record in drawn:
            pair = pairs[record["pair_id"]]
            new = texts.get(pair["new"]["record_id"], {})
            prior = texts.get(pair["prior"]["record_id"], {})
            writer.writerow({
                "pair_id": record["pair_id"], "error_type": error_type(record), "kind": record["kind"],
                "true_label": record["label"], "model_label": record["predicted_label"],
                "vote_labels": " ".join(str(v) for v in record["vote_labels"]),
                "vote_agreement": record["vote_agreement"], "screen_score": record["screen"]["screen_score"],
                "containment_rank": record["containment_rank"],
                "new_record_id": pair["new"]["record_id"], "prior_record_id": pair["prior"]["record_id"],
                "new_submitted_at": new.get("submitted_at", ""), "prior_submitted_at": prior.get("submitted_at", ""),
                "new_part_name": new.get("part_name", ""), "prior_part_name": prior.get("part_name", ""),
                "new_jasc_code": new.get("jasc_code", ""), "prior_jasc_code": prior.get("jasc_code", ""),
                "new_text": new.get("text", ""), "prior_text": prior.get("text", ""), "reader_notes": "",
            })
    counts = {kind: sum(error_type(r) == kind for r in scored) for kind in ERROR_TYPES}
    return {"pairs_scored": len(scored), "errors": counts,
            "drawn": {kind: sum(error_type(r) == kind for r in drawn) for kind in ERROR_TYPES}, "out": str(out_path)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--bench", required=True)
    parser.add_argument("--predictions", required=True, help="the predictions .jsonl file of one run")
    parser.add_argument("--raw-dir", required=True, help="folder with SDR-<year>.csv for the bench year and earlier")
    parser.add_argument("--out", required=True)
    parser.add_argument("--n", type=int, default=30)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args(argv)
    try:
        summary = write_errors(args.bench, args.predictions, args.raw_dir, args.out, n=args.n, seed=args.seed)
    except PermissionError as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
