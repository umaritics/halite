"""The calibrated policy as the engine runs it, behind the setting INTEGRITY_POLICY.

INTEGRITY_POLICY=handweighted (the default) keeps the engine exactly as before: the hand-weighted score and
MAINT_CONFIDENCE_THRESHOLD. INTEGRITY_POLICY=calibrated scores the top candidate with the fitted confidence
named in the pre-registered protocol (`bench/protocol_2025.json`) and routes it with the protocol's primary
operating point. The model file must match the protocol's sha256, so the engine runs the model tested on 2025
and nothing else. Decided by Shahmeer on 4 December 2026 (DEC-20261204-integrity-december-decisions).

The re-triage dry run calls `score` too, so its before and after table measures what the engine would do.
"""
from __future__ import annotations

import hashlib
import json
import os
from functools import lru_cache
from pathlib import Path

from integrity import features as feature_lib
from integrity.bench.run import LeakageError
from integrity.calibrate import predict
from integrity.policy import decide
from integrity.timeutil import occurrence_gap_days, submission_gap_days

SETTING = "INTEGRITY_POLICY"
HANDWEIGHTED, CALIBRATED = "handweighted", "calibrated"
PROTOCOL_FILE = Path(__file__).parent / "bench" / "protocol_2025.json"
PRIMARY_ROLE = "primary"


class PolicyConfigError(RuntimeError):
    """The calibrated policy was asked for but its files do not match the protocol."""


def mode() -> str:
    value = (os.environ.get(SETTING) or HANDWEIGHTED).strip().lower()
    if value not in (HANDWEIGHTED, CALIBRATED):
        raise PolicyConfigError(f"{SETTING}={value!r}; expected {HANDWEIGHTED!r} or {CALIBRATED!r}")
    return value


def enabled() -> bool:
    return mode() == CALIBRATED


@lru_cache(maxsize=1)
def load(protocol_file: Path = PROTOCOL_FILE) -> dict:
    """The protocol's confidence model and primary thresholds, checked against the protocol's hash."""
    protocol = json.loads(Path(protocol_file).read_text(encoding="utf-8"))
    spec = protocol["confidence_model"]
    model_path = Path(__file__).parent.parent / spec["file"]
    raw = model_path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != spec["sha256"]:
        raise PolicyConfigError(f"{model_path.name} does not match the protocol's sha256; refusing to run it")
    point = next(p for p in protocol["operating_points"] if p["role"] == PRIMARY_ROLE)
    model = json.loads(raw)
    return {
        "model": model,
        "t_high": point["t_high"],
        "t_low": point["t_low"],
        "version": f"{model_path.stem}@{protocol['version']}/{point['name']}",
    }


def link_scope(classification: dict) -> str:
    """The scope of an accepted link: partial when the model said so, otherwise a full supersession."""
    return "partial_supersedes" if classification.get("label") == "partial_supersedes" else "supersedes"


def score(record: dict, prior: dict, classification: dict, n_candidates: int, policy: dict) -> dict:
    """{outcome, p, reason} for the record against its top candidate.

    outcome is None when the pair cannot be scored (a missing time, or text that names a supplemental report
    without an ID); the engine sends those to a person and the re-triage lists them as skipped.

    Features are read with masking "M1" whatever the model's masking, for the reason given in
    integrity.retriage.retriage: "M2" makes the leak check reject every staging report with an open marker.
    """
    if submission_gap_days(record, prior) is None or occurrence_gap_days(record, prior) is None:
        return {"outcome": None, "p": None, "reason": "time_missing"}
    try:
        row = feature_lib.pair_features(
            record, prior, candidate_rank=1, n_candidates=n_candidates, classification=classification, masking="M1",
        )
    except LeakageError:
        return {"outcome": None, "p": None, "reason": "text_names_a_supplemental_report_without_an_id"}
    p = predict(policy["model"], row)
    outcome = decide(p, classification, t_high=policy["t_high"], t_low=policy["t_low"])
    # No extra rule against the model's own label: on 2024 such a rule moved 29 correct links to review and
    # blocked no wrong one (bench/results/live_check_2024_M2.json), so the policy runs as tested.
    return {"outcome": outcome, "p": p, "reason": None}
