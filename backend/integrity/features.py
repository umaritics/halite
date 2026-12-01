"""One feature row per (new, prior) pair, for the calibrated confidence.

Every feature is computable without the citation, so a model fitted on these rows works on the
unannounced corrections the benchmark measures. Serving code: standard library only.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path

from integrity.bench.masking import MASKINGS, leaks
from integrity.bench.run import LeakageError, containment_rank
from integrity.citations import OPEN_MARKER_RE
from integrity.timeutil import occurrence_gap_days, submission_gap_days
from services.conflict_engine import score_confidence
from services.conflict_screen import text_overlap_features

# PROPOSAL: Shahmeer edits this list after reading reports; it is a reserved decision.
CLOSURE_WORDS = ("FOUND", "REPLACED", "REMOVED AND REPLACED", "RESECURED", "OPS CHECK GOOD")

_CLOSURE_RE = re.compile(r"(?<![A-Z0-9])(?:" + "|".join(r"\s+".join(map(re.escape, w.split())) for w in CLOSURE_WORDS) + r")(?![A-Z0-9])", re.IGNORECASE)
_CITATION_PHRASE = re.compile(r"SUPPLEMENTAL\s+REPORT\s+FOR", re.IGNORECASE)
_UNKNOWN_PARTS = ("", "UNKNOWN", "NONE")

MODEL_FEATURES = (
    "llm_supersedes", "llm_partial", "llm_contradicts", "llm_scope_disjoint", "llm_no_conflict",
    "llm_vote_agreement", "llm_parse_failed",
)
FEATURES = (
    "containment", "jaccard", "shared_tokens_log", "same_part", "same_jasc", "same_ata_chapter",
    "same_location", "prior_part_unknown", "new_part_unknown", "submission_gap_log",
    "occurrence_gap_zero", "prior_open_marker", "new_closure_words", "candidate_rank",
    "n_candidates_log",
) + MODEL_FEATURES

_LABEL_FEATURE = {
    "supersedes": "llm_supersedes", "partial_supersedes": "llm_partial", "contradicts": "llm_contradicts",
    "scope_disjoint": "llm_scope_disjoint", "no_conflict": "llm_no_conflict",
}


def feature_names(masking: str, use: str, *, include_rank: bool = False) -> list[str]:
    """Names for one fit: 'features' (no model), 'model' (model only) or 'both'.

    prior_open_marker is dropped under M2, where masking removed the marker it reads.

    PROPOSAL (Shahmeer decides): candidate_rank is left out unless include_rank. In the benchmark hard negatives
    sit below rank 1 and presumed negatives always at rank 1, so a fit learns "rank above 1 means no", which
    staging (it scores the top candidate only) never sees.
    """
    if masking not in MASKINGS:
        raise ValueError(f"unknown masking {masking!r}; expected one of {MASKINGS}")
    if use not in ("features", "model", "both"):
        raise ValueError(f"unknown use {use!r}; expected features, model or both")
    names = [n for n in FEATURES if (n in MODEL_FEATURES) == (use == "model") or use == "both"]
    return [
        n for n in names
        if not (n == "prior_open_marker" and masking == "M2") and not (n == "candidate_rank" and not include_rank)
    ]


def _unknown_part(record: dict) -> bool:
    return str(record.get("part_name") or "").strip().upper() in _UNKNOWN_PARTS


def _ata_chapter(record: dict) -> str:
    return str(record.get("jasc_code") or "").strip()[:2]


def _refuse_unmasked(new: dict, prior: dict, masking: str) -> None:
    """A feature read from unmasked text would hand the model's answer key to the calibrator."""
    new_text = new.get("text") or ""
    if "citation" in leaks(new_text, masking) or _CITATION_PHRASE.search(new_text):
        raise LeakageError("the new text still holds a citation; features need masked text")
    if masking == "M2" and any(OPEN_MARKER_RE.search(r.get("text") or "") for r in (new, prior)):
        raise LeakageError("an M2 text still holds the open marker; features need masked text")


def pair_features(new: dict, prior: dict, *, candidate_rank, n_candidates, classification: dict, masking: str) -> dict[str, float]:
    """Feature values for one pair, all floats.

    A missing submission gap is mapped to 0.0 (as if the reports were simultaneous). A negative gap cannot
    happen for an eligible prior, so it is clamped at 0. prior_open_marker is absent under M2.
    """
    if masking not in MASKINGS:
        raise ValueError(f"unknown masking {masking!r}; expected one of {MASKINGS}")
    _refuse_unmasked(new, prior, masking)
    overlap = text_overlap_features(new, prior)
    gap = submission_gap_days(new, prior)
    occurrence_gap = occurrence_gap_days(new, prior)
    chapter = _ata_chapter(new)
    parse_failed = bool(classification.get("parse_failed"))
    label = None if parse_failed else classification.get("label")
    row = {
        "containment": overlap["containment"],
        "jaccard": overlap["jaccard"],
        "shared_tokens_log": math.log1p(overlap["shared_tokens"]),
        "same_part": overlap["same_part_name"],
        "same_jasc": overlap["same_jasc_code"],
        "same_ata_chapter": len(chapter) == 2 and chapter == _ata_chapter(prior),
        "same_location": overlap["same_part_location"],
        "prior_part_unknown": _unknown_part(prior),
        "new_part_unknown": _unknown_part(new),
        "submission_gap_log": 0.0 if gap is None else math.log1p(max(gap, 0.0)),
        "occurrence_gap_zero": occurrence_gap == 0,
        "new_closure_words": _CLOSURE_RE.search(new.get("text") or "") is not None,
        "candidate_rank": candidate_rank,
        "n_candidates_log": math.log1p(n_candidates),
        "llm_vote_agreement": classification.get("vote_agreement") or 0.0,
        "llm_parse_failed": parse_failed,
    }
    if masking == "M1":
        row["prior_open_marker"] = OPEN_MARKER_RE.search(prior.get("text") or "") is not None
    for name in _LABEL_FEATURE.values():
        row[name] = False
    if label in _LABEL_FEATURE:
        row[_LABEL_FEATURE[label]] = True
    return {name: float(value) for name, value in row.items()}


def _read_jsonl(path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def bench_feature_rows(bench_path, predictions_path) -> tuple[list[dict], int]:
    """Feature rows for every benchmark pair that has a prediction, in bench file order.

    Returns (rows, skipped) where skipped counts bench pairs with no prediction yet. Refuses
    predictions made against a different bench file, since the join would be silently wrong.
    """
    bench_path, predictions_path = Path(bench_path), Path(predictions_path)
    config = json.loads(predictions_path.with_name(predictions_path.name + ".config.json").read_text(encoding="utf-8"))
    if config["bench_sha256"] != hashlib.sha256(bench_path.read_bytes()).hexdigest():
        raise ValueError(f"{predictions_path.name} was made against a different bench file")
    predictions = {p["pair_id"]: p for p in _read_jsonl(predictions_path)}
    rows, skipped = [], 0
    for pair in _read_jsonl(bench_path):
        prediction = predictions.get(pair["pair_id"])
        if prediction is None:
            skipped += 1
            continue
        classification = {
            "label": prediction["predicted_label"],
            "vote_agreement": prediction["vote_agreement"],
            "parse_failed": prediction["parse_failed"],
        }
        rows.append({
            "pair_id": pair["pair_id"],
            "new_record_id": pair["new"]["record_id"],
            "label": pair["label"],
            "kind": pair["kind"],
            "masking": pair["masking"],
            "features": pair_features(
                pair["new"], pair["prior"], candidate_rank=containment_rank(pair),
                n_candidates=pair["n_candidates"], classification=classification, masking=pair["masking"],
            ),
            "handweighted_confidence": score_confidence(prediction["handweighted_signals"]),
        })
    return rows, skipped


def vector(row_features: dict, names) -> list[float]:
    """The feature values in the order of names, the shape the fitter reads."""
    return [row_features[name] for name in names]
