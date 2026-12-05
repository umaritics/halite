"""Replay and verify committed WP-S8 grounding calibration artifacts against the frozen packet."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from investigation.experiments.grounding_eval import consensus, load_labels, select_thresholds
from investigation.experiments.grounding_packet import review_fingerprint
from investigation.grounding_runtime import annotate, load_configuration


RESULTS_DIR = Path(__file__).resolve().parents[1] / "investigation" / "experiments" / "results" / "grounding_calibration_v1"
PACKET_PATH = Path(__file__).resolve().parents[2] / "docs" / "work" / "usman" / "grounding_review_v1" / "packet.json"


def test_committed_grounding_calibration_replays_exact_metrics():
    packet = json.loads(PACKET_PATH.read_text(encoding="utf-8"))
    pairs = packet["pairs"]
    expected_ids = {pair["pair_id"] for pair in pairs}
    digest = review_fingerprint(pairs)
    assert packet["review_sha256"] == digest

    rater_a = load_labels(RESULTS_DIR / "rater_a_blinded.csv", expected_ids=expected_ids, packet_sha256=digest)
    rater_b = load_labels(RESULTS_DIR / "rater_b_blinded.csv", expected_ids=expected_ids, packet_sha256=digest)
    adjudications = json.loads((RESULTS_DIR / "adjudications.json").read_text(encoding="utf-8"))
    labels, agreement_summary = consensus(rater_a, rater_b, adjudications)

    replayed = select_thresholds(
        pairs,
        labels,
        fit_originals=packet["fit_originals"],
        validation_originals=packet["validation_originals"],
    )
    committed = json.loads((RESULTS_DIR / "grounding_eval.json").read_text(encoding="utf-8"))

    assert agreement_summary == committed["agreement"]
    assert replayed["fit_choice"]["theta_lo"] == committed["fit_choice"]["theta_lo"]
    assert replayed["fit_choice"]["theta_hi"] == committed["fit_choice"]["theta_hi"]
    assert replayed["fit_choice"]["macro_f1"] == committed["fit_choice"]["macro_f1"]
    assert replayed["validation_metrics"] == committed["validation_metrics"]
    assert committed["held_out_2025_used"] is False


def _lf_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def test_experimental_grounding_parameters_load_into_runtime_checker():
    params_path = RESULTS_DIR / "grounding_params_experimental.json"
    eval_sha = _lf_sha256(RESULTS_DIR / "grounding_eval.json")
    raw = json.loads(params_path.read_text(encoding="utf-8"))
    assert raw["status"] == "experimental"
    assert raw["label_result_sha256"] == eval_sha

    class _Settings:
        SESSION_GROUNDING_FILE = str(params_path)

    loaded = load_configuration(_Settings())
    assert loaded is not None
    params, provenance = loaded
    assert params.theta_lo == 0.4
    assert params.theta_hi == 1.0
    assert provenance["status"] == "experimental"

    checked = annotate(
        "Hydraulic System-A quantity dropped from 93% to 77% [REC100001].",
        [{"record_id": "REC100001", "part_name": "HYDRAULIC PUMP", "text": "Hydraulic System-A quantity dropped from 93% to 77%."}],
        _Settings(),
        configuration=loaded,
    )
    assert checked["sentences"][0]["level"] == "supported"
