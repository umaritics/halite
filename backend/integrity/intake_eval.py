"""Round-trip evaluation of free-text intake: render real records to text, parse them back, count matches.

  python -m integrity.intake_eval --year 2024 --n 100 --seed 20261203 --base-url URL --model phi4-mini \
      --out integrity/bench/results/intake_roundtrip_2024.json

Only the 2023 and 2024 FAA files may be used; 2025 is the held-out year and is refused.
"""
from __future__ import annotations

import argparse
import csv
import os
import random
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from integrity import intake
from integrity.bench import corpus
from integrity.bench.metrics import bootstrap_interval
from integrity.bench.run import git_state, make_service, write_json

ALLOWED_YEARS = (2023, 2024)
N_RESAMPLES = 1000

# A fixed rendering that states each field in a sentence. Real free text is messier than this.
TEMPLATE = (
    "Maintenance difficulty report {OperatorControlNumber}. "
    "The difficulty occurred on {DifficultyDate} and the report was submitted on {SubmissionDate}. "
    "The aircraft is registered as {RegistryNNumber}; it is a {AircraftMake} {AircraftModel}, "
    "serial number {AircraftSerialNumber}. "
    "The affected part is {PartName}, located at {PartLocation}, and its condition is {PartCondition}. "
    "The JASC code is {JASCCode}. "
    "Discrepancy: {Discrepancy}"
)
NOT_STATED = "not stated"
TEMPLATE_NOTE = (
    "Each record was rendered with a fixed template that states every field in its own sentence. "
    "That is easier than real free text, so these accuracies are an upper bound for pasted reports."
)
_EXTRA_COLUMNS = {
    "AircraftMake": "AircraftMake", "AircraftModel": "AircraftModel", "AircraftSerialNumber": "AircraftSerialNumber",
}


def check_year(year: int, path) -> None:
    if year not in ALLOWED_YEARS:
        raise ValueError(f"year {year} is not allowed: only {ALLOWED_YEARS} may be used; 2025 is the held-out test year")
    if "2025" in Path(str(path)).name:
        raise ValueError(f"{path} looks like the 2025 file; it is held out and is never opened here")


def default_faa_path(year: int) -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        candidate = parent / ".prep" / "faa" / f"SDR-{year}.csv"
        if candidate.exists():
            return candidate
    return here.parents[2] / ".prep" / "faa" / f"SDR-{year}.csv"


def _extra_columns(path, ids: set[str]) -> dict[str, dict]:
    """Make, model and serial for the drawn records; the corpus loader does not keep them."""
    csv.field_size_limit(2**31 - 1)
    found: dict[str, dict] = {}
    with corpus._open_text(path) as handle:
        for row in csv.DictReader(handle):
            rid = (row.get("OperatorControlNumber") or "").strip()
            if rid in ids and rid not in found:
                found[rid] = {key: (row.get(col) or "").strip() for key, col in _EXTRA_COLUMNS.items()}
                if len(found) == len(ids):
                    break
    return found


def truth_of(record: dict, extra: dict) -> dict:
    """The twelve corpus values of one record, as the file holds them."""
    return {
        "OperatorControlNumber": record["record_id"],
        "DifficultyDate": record["occurred_at"],
        "SubmissionDate": (record["submitted_at"] or "")[:10],
        "RegistryNNumber": record["asset_key"],
        "AircraftMake": extra.get("AircraftMake", ""),
        "AircraftModel": extra.get("AircraftModel", ""),
        "AircraftSerialNumber": extra.get("AircraftSerialNumber", ""),
        "PartName": record["part_name"],
        "PartCondition": record["part_condition"],
        "PartLocation": record["part_location"],
        "JASCCode": record["jasc_code"],
        "Discrepancy": record["text"],
    }


def render(truth: dict) -> str:
    return TEMPLATE.format(**{name: (truth[name] or NOT_STATED) for name in intake.FIELDS})


def _mean(values) -> float | None:
    values = list(values)
    return sum(values) / len(values) if values else None


def evaluate(truths: list[dict], service, *, seed: int, known_jasc=None, known_parts=None, n_resamples: int = N_RESAMPLES) -> dict:
    """Per-field exact-match accuracy with a 95% bootstrap interval over records, and the status mix."""
    hits = {name: [] for name in intake.FIELDS}
    present = {name: 0 for name in intake.FIELDS}
    mix = {name: Counter() for name in intake.FIELDS}
    errors = 0
    for truth in truths:
        text = render(truth)
        try:
            fields = intake.extract_fields(text, service, known_jasc=known_jasc, known_parts=known_parts)["fields"]
        except Exception:  # a failed call counts against the model, not silently skipped
            errors += 1
            fields = {name: {"value": None, "status": "missing"} for name in intake.FIELDS}
        for name in intake.FIELDS:
            expected = intake.normalize_value(name, truth[name])
            got = intake.normalize_value(name, fields[name]["value"])
            hits[name].append(1 if expected == got else 0)
            present[name] += 1 if expected else 0
            mix[name][fields[name]["status"]] += 1
    report = {}
    for name in intake.FIELDS:
        low, high = bootstrap_interval(hits[name], _mean, n_resamples=n_resamples, seed=seed)
        report[name] = {
            "n": len(truths),
            "n_truth_present": present[name],
            "correct": sum(hits[name]),
            "accuracy": _mean(hits[name]),
            "ci95_low": low,
            "ci95_high": high,
            "status_mix": {k: mix[name].get(k, 0) for k in ("extracted", "missing", "ambiguous")},
        }
    return {"fields": report, "calls_failed": errors}


def run(year: int, n: int, seed: int, service, *, faa_path=None, model=None, base_url=None, n_resamples: int = N_RESAMPLES) -> dict:
    path = Path(faa_path) if faa_path else default_faa_path(year)
    check_year(year, path)
    records, stats = corpus.load_year(path, year)
    if n < 1 or n > len(records):
        raise ValueError(f"n must be between 1 and {len(records)}")
    drawn = random.Random(seed).sample(records, n)
    extra = _extra_columns(path, {r["record_id"] for r in drawn})
    truths = [truth_of(r, extra.get(r["record_id"], {})) for r in drawn]
    # Names seen before must not include the records being tested, or "new part name" could never fire.
    held = {r["record_id"] for r in drawn}
    rest = [r for r in records if r["record_id"] not in held]
    known_jasc = {r["jasc_code"] for r in rest if r["jasc_code"]}
    known_parts = {intake.squash(r["part_name"]) for r in rest if r["part_name"]}
    result = evaluate(truths, service, seed=seed, known_jasc=known_jasc, known_parts=known_parts, n_resamples=n_resamples)
    commit, dirty = git_state()
    return {
        "meta": {
            "kind": "intake_roundtrip",
            "year": year,
            "n": n,
            "seed": seed,
            "model": model,
            "base_url": base_url,
            "git_commit": commit,
            "git_dirty": dirty,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "source_file": path.name,
            "corpus_load_stats": stats,
            "template": TEMPLATE,
            "template_note": TEMPLATE_NOTE,
            "vocabulary_note": "Known JASC codes and part names come from the same year's file, minus the drawn records.",
            "n_resamples": n_resamples,
        },
        **result,
    }


def summary(report: dict) -> str:
    lines = [f"n {report['meta']['n']}, calls failed {report['calls_failed']}"]
    for name, cell in report["fields"].items():
        low, high = cell["ci95_low"], cell["ci95_high"]
        interval = "n/a" if low is None else f"[{low:.1%}, {high:.1%}]"
        lines.append(f"{name:22s} {cell['accuracy']:.1%} {interval}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--year", type=int, required=True, choices=ALLOWED_YEARS)
    parser.add_argument("--n", type=int, default=100)
    parser.add_argument("--seed", type=int, default=20261203)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--faa-path", help="the FAA yearly csv; default .prep/faa/SDR-<year>.csv")
    parser.add_argument("--api-key-env", default="OPENAI_COMPAT_API_KEY")
    parser.add_argument("--out", required=True)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        check_year(args.year, args.faa_path or "")
        service = make_service(args.model, args.base_url, os.environ.get(args.api_key_env) or "local")
        report = run(args.year, args.n, args.seed, service, faa_path=args.faa_path, model=args.model, base_url=args.base_url)
    except (ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    write_json(args.out, report)
    print(summary(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
