"""The held-out test: apply what was frozen on 2023 and 2024 to the 2025 pairs, once, and report it.

Run from backend/, only after the protocol file is committed on origin/main:
  python -m integrity.heldout --protocol integrity/bench/protocol_2025.json \
      --bench B25 --predictions P25 --unlock-test "<reason>" --out integrity/bench/results/heldout_2025_M2.json

Nothing here chooses anything. The confidence model, the thresholds, the masking and the prompt are read from the
protocol file, and the run refuses when the file is uncommitted, changed since its commit, or not on origin/main,
or when the model file, the bench or the predictions differ from what the protocol names. The risk-coverage curve is
reported for description only: no threshold is read off it.

The label audit (protocol section "audit") is symmetric by design: it lists every presumed negative the frozen
policy auto-accepts, plus a seeded random sample of presumed negatives, for blind labelling. Labelling only the
pairs the model got "wrong" would flatter it, so the random sample estimates label noise for all of them.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import subprocess
import sys
from pathlib import Path

from integrity import features as feature_lib
from integrity.bench.run import TestSplitLockedError, load_bench, make_meta, refuse_test_split, write_json, TEST_LOG_PATH
from integrity.calibrate import evaluate, predict
from integrity.policy import (
    _outcome, _outcome_report, clopper_pearson_upper, risk_coverage_curve, scored_items,
)

BACKEND = Path(__file__).resolve().parent.parent


class ProtocolError(ValueError):
    """The protocol is missing, not committed, changed, or does not match the inputs."""


def _sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _git(*args, cwd) -> str:
    return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, check=True).stdout.strip()


def protocol_commit(path, *, require_on: str | None = "origin/main") -> str:
    """The commit that last changed the protocol file; refuses an untracked, edited or unpublished protocol."""
    path = Path(path).resolve()
    where = path.parent
    try:
        _git("ls-files", "--error-unmatch", path.name, cwd=where)
    except subprocess.CalledProcessError:
        raise ProtocolError(f"{path.name} is not committed; commit the protocol before opening the test year")
    if _git("status", "--porcelain", "--", path.name, cwd=where):
        raise ProtocolError(f"{path.name} has changes since its last commit")
    commit = _git("log", "-1", "--format=%H", "--", path.name, cwd=where)
    if require_on:
        try:
            _git("merge-base", "--is-ancestor", commit, require_on, cwd=where)
        except subprocess.CalledProcessError:
            raise ProtocolError(f"the protocol commit {commit[:10]} is not on {require_on}; merge it first")
    return commit


def load_protocol(path) -> dict:
    protocol = json.loads(Path(path).read_text(encoding="utf-8"))
    for key in ("version", "test_year", "masking", "model", "prompt", "confidence_model", "operating_points", "audit"):
        if key not in protocol:
            raise ProtocolError(f"the protocol has no '{key}'")
    return protocol


def check_inputs(protocol: dict, manifest: dict, config: dict, model_path: Path) -> None:
    """Every mismatch between the frozen protocol and what is about to be scored is a refusal."""
    if _sha256(model_path) != protocol["confidence_model"]["sha256"]:
        raise ProtocolError(f"{model_path.name} differs from the model the protocol froze")
    if manifest["split"] != "test" or manifest["year"] != protocol["test_year"]:
        raise ProtocolError("the held-out run reads only the test year the protocol names")
    if manifest["masking"] != protocol["masking"]:
        raise ProtocolError(f"the bench is {manifest['masking']} but the protocol froze {protocol['masking']}")
    if (config.get("model"), config.get("prompt")) != (protocol["model"], protocol["prompt"]):
        raise ProtocolError("the predictions come from a model or prompt the protocol did not freeze")
    expected = protocol.get("heldout_source_sha256")
    if expected:
        sources = json.dumps(manifest.get("sources", ""))
        if expected not in sources:
            raise ProtocolError("the bench was not built from the held-out file the protocol names")


def _operating_point(scored: list[dict], point: dict, seed: int) -> dict:
    t_high, t_low = point["t_high"], point["t_low"]
    chosen = [{**i, "outcome": _outcome(i["p"], i["forced_review"], t_high, t_low)} for i in scored]
    accepted = [i for i in chosen if i["outcome"] == "auto_accepted"]
    wrong = sum(i["label"] == 0 for i in accepted)
    return {
        "name": point["name"], "role": point["role"], "alpha": point["alpha"], "beta": point["beta"],
        "t_high": t_high, "t_low": t_low,
        "all_pairs": _outcome_report(chosen, seed),
        "as_staging_scores_them": _outcome_report([i for i in chosen if i["candidate_rank"] == 1], seed),
        "wrong_links": wrong, "auto_accepted": len(accepted),
        "wrong_link_upper_95": clopper_pearson_upper(wrong, len(accepted)),
        "within_alpha_by_upper_bound": clopper_pearson_upper(wrong, len(accepted)) <= point["alpha"]
        if accepted else None,
        "auto_accepted_presumed_negatives": sorted(i["pair_id"] for i in accepted if i["kind"] == "presumed_negative"),
    }


def audit_sample(rows: list[dict], *, size: int, seed: int) -> list[str]:
    """A seeded random sample of presumed negatives, drawn without looking at any score."""
    ids = sorted(r["pair_id"] for r in rows if r["kind"] == "presumed_negative")
    return sorted(random.Random(seed).sample(ids, min(size, len(ids))))


def audited_share(point: dict, really_corrections: set[str]) -> dict:
    """The wrong-link share after removing auto-accepted presumed negatives that the blind audit found to be
    real corrections. Secondary by protocol: the primary number keeps the benchmark's labels."""
    n = point["auto_accepted"]
    relabelled = sum(pid in really_corrections for pid in point["auto_accepted_presumed_negatives"])
    wrong = point["wrong_links"] - relabelled
    return {
        "auto_accepted": n, "wrong_links_as_built": point["wrong_links"], "relabelled_by_audit": relabelled,
        "wrong_links_audited": wrong, "wrong_link_share_audited": wrong / n if n else None,
        "wrong_link_upper_95_audited": clopper_pearson_upper(wrong, n),
    }


def run_heldout(protocol_path, bench, predictions, *, unlock_test, out, test_log_path=None,
                require_on: str | None = "origin/main") -> dict:
    protocol_path = Path(protocol_path)
    commit = protocol_commit(protocol_path, require_on=require_on)
    protocol = load_protocol(protocol_path)
    _, manifest, manifest_path = load_bench(bench)
    predictions = Path(predictions)
    config = json.loads(predictions.with_name(predictions.name + ".config.json").read_text(encoding="utf-8"))
    model_path = (BACKEND / protocol["confidence_model"]["file"]).resolve()
    check_inputs(protocol, manifest, config, model_path)
    refuse_test_split(
        manifest, bench_name=Path(bench).name, model=protocol["model"], prompt=protocol["prompt"], reason=unlock_test,
        log_path=test_log_path or TEST_LOG_PATH, details={"stage": "heldout", "protocol_commit": commit},
    )
    seed = protocol.get("seed", 20261124)
    model = json.loads(model_path.read_text(encoding="utf-8"))
    rows, skipped = feature_lib.bench_feature_rows(bench, predictions)
    scored = [{**item, "pair_id": row["pair_id"], "kind": row["kind"]} for item, row in zip(scored_items(model, rows), rows)]

    result = {
        "meta": {
            **make_meta(bench, manifest_path, manifest, seed=seed, model=protocol["model"], prompt=protocol["prompt"]),
            "protocol_file": protocol_path.name, "protocol_version": protocol["version"], "protocol_commit": commit,
            "protocol_sha256": _sha256(protocol_path), "model_file": model_path.name, "model_version": model["version"],
            "predictions_file": predictions.name, "pairs_without_prediction": skipped, "n_rows": len(rows),
        },
        "calibration": {
            "logistic": evaluate(rows, lambda r: predict(model, r["features"]), seed),
            "handweighted": evaluate(rows, lambda r: r["handweighted_confidence"], seed),
        },
        "operating_points": [_operating_point(scored, point, seed) for point in protocol["operating_points"]],
        "handweighted_routing": _outcome_report([{**i, "outcome": i["handweighted_outcome"]} for i in scored], seed),
        "curve_descriptive_only": risk_coverage_curve(scored, t_low=None),
        "audit_random_sample": audit_sample(rows, size=protocol["audit"]["random_sample_size"], seed=seed),
    }
    write_json(out, result)
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for flag in ("protocol", "bench", "predictions", "out"):
        parser.add_argument(f"--{flag}", required=True)
    parser.add_argument("--unlock-test", metavar="REASON", required=True, help="logged in test_split_log.jsonl")
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        run_heldout(args.protocol, args.bench, args.predictions, unlock_test=args.unlock_test, out=args.out)
    except (TestSplitLockedError, ValueError) as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2
    print(f"wrote the held-out result to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
