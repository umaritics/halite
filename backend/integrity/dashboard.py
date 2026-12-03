"""Read logic for the integrity dashboard endpoints: summary counts, the committed calibration result and the review queue.

Everything here reads the graph, the calibration_models table or committed result files. No model is called and
nothing is written, so a page load can never change what staging decides.
"""
from __future__ import annotations

import base64
import bisect
import binascii
import json
import logging
from pathlib import Path

from integrity import apply
from integrity.proposal import changed_fields, resolve_prior
from integrity.retriage import _all_records, _before
from integrity.timeutil import parse_submitted

logger = logging.getLogger(__name__)

# Resolved at call time so a test can point it at a temporary directory.
RESULTS_DIR = Path(__file__).resolve().parent / "bench" / "results"
SELECT_YEAR = 2024
SELECT_MASKING = "M2"
HELD_OUT_YEAR = 2025
HANDWEIGHTED_VERSION = "handweighted-v0"
QUEUE_DEFAULT_LIMIT = 25
QUEUE_MAX_LIMIT = 100
FIT_METRICS = ("ece", "brier", "log_loss", "average_precision", "reliability", "n_reports", "resamples")
STAGING_BLOCK = "as_staging_scores_them"


# ---- result files ------------------------------------------------------------------------------

def _read_json(path: Path) -> dict | None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        logger.warning("Could not read result file %s: %s", path.name, error)
        return None
    return payload if isinstance(payload, dict) else None


def _stem_parts(path: Path, prefix: str) -> tuple[int, str] | None:
    """(year, masking) from a name like calibration_2024_M2.json, or None when the name does not fit."""
    pieces = path.stem[len(prefix) + 1:].split("_")
    if len(pieces) != 2 or not pieces[0].isdigit():
        return None
    return int(pieces[0]), pieces[1]


def _result_files(prefix: str) -> list[tuple[Path, int, str]]:
    directory = Path(RESULTS_DIR)
    if not directory.is_dir():
        return []
    found = []
    for path in sorted(directory.glob(f"{prefix}_*.json")):
        parts = _stem_parts(path, prefix)
        if parts:
            found.append((path, *parts))
    return found


def _usable(payload: dict | None, year: int) -> bool:
    """A held-out year is used only when the file itself says it is a test result."""
    if payload is None:
        return False
    return year != HELD_OUT_YEAR or (payload.get("meta") or {}).get("split") == "test"


def _pick(prefix: str, year: int | None = None, masking: str | None = None) -> tuple[Path, int, str, dict] | None:
    """The file to show: the select year and masking when present, else the newest by name.

    With year and masking given (to match a calibration), only that pair is considered.
    """
    candidates = _result_files(prefix)
    if year is not None:
        candidates = [c for c in candidates if c[1] == year and c[2] == masking]
    preferred = [c for c in candidates if c[1] == SELECT_YEAR and c[2] == SELECT_MASKING]
    for path, file_year, file_masking in preferred + sorted(candidates, key=lambda c: c[0].name, reverse=True):
        payload = _read_json(path)
        if _usable(payload, file_year):
            return path, file_year, file_masking, payload
    return None


def _fit_block(block: dict | None) -> dict | None:
    if not isinstance(block, dict):
        return None
    return {name: block.get(name) for name in FIT_METRICS}


def _staging_block(fitted: dict | None, handweighted: dict | None) -> dict | None:
    """The rank-1 pairs (the only pairs staging scores), lifted out of both blocks into one, or None if absent."""
    fit, hand = (fitted or {}).get(STAGING_BLOCK), (handweighted or {}).get(STAGING_BLOCK)
    if not isinstance(fit, dict):
        return None
    return {"n": fit.get("n"), "fitted": _fit_block(fit), "handweighted": _fit_block(hand)}


def _prompt_version(meta: dict) -> str | None:
    config = (meta.get("select_predictions") or {}).get("predictions_config") or {}
    return config.get("prompt") or meta.get("prompt_version")


def _policy_block(payload: dict) -> dict:
    meta = payload.get("meta") or {}
    thresholds = payload.get("thresholds") or {}
    outcomes = payload.get("at_thresholds") or {}
    alpha, beta = meta.get("alpha") or {}, meta.get("beta") or {}
    return {
        "alpha": alpha.get("value", thresholds.get("alpha")),
        "beta": beta.get("value", thresholds.get("beta")),
        "alpha_is_proposal": alpha.get("status") == "proposal",
        "beta_is_proposal": beta.get("status") == "proposal",
        "t_high": thresholds.get("t_high"),
        "t_low": thresholds.get("t_low"),
        "coverage": outcomes.get("coverage"),
        "review_load": outcomes.get("review_load"),
        "wrong_link_share": outcomes.get("wrong_link_share"),
        "n": outcomes.get("n"),
        "model_version": meta.get("model_version"),
        "notes": thresholds.get("notes") or [],
        "curve": payload.get("curve") or [],
    }


def _extras(year: int, masking: str, result: dict) -> None:
    """Add the ablation and policy that belong to the same year and masking, when their files exist."""
    ablation = _pick("ablation", year, masking)
    if ablation:
        result["ablation"] = {key: value for key, value in ablation[3].items() if key != "meta"}
    policy = _pick("policy", year, masking)
    if policy:
        result["policy"] = _policy_block(policy[3])


def _from_table(rel_store) -> dict | None:
    """The newest calibration_models row as a result, or None when there is no table, no row or it cannot be read."""
    if rel_store is None or not rel_store.is_available:
        return None
    from sqlalchemy import select

    from db.models.integrity import CalibrationModel

    try:
        with rel_store.session_scope() as db:
            row = db.scalars(select(CalibrationModel).order_by(CalibrationModel.created_at.desc()).limit(1)).first()
            if row is None:
                return None
            metrics = json.loads(row.metrics)
            selected = json.loads(row.selected_on)
            version, masking, prompt = row.version, row.masking, row.prompt_version
    except Exception as error:
        logger.warning("Could not read calibration_models: %s", error)
        return None
    fitted = _fit_block(metrics.get("select_logistic"))
    year = selected.get("year") if isinstance(selected, dict) else None
    result = {
        "available": True, "source": {"kind": "table", "name": version}, "model_version": version,
        "year": year, "masking": masking, "prompt_version": prompt or None,
        "n": (metrics.get("select_logistic") or {}).get("n"),
        "fitted": fitted, "handweighted": _fit_block(metrics.get("select_handweighted")),
        STAGING_BLOCK: _staging_block(metrics.get("select_logistic"), metrics.get("select_handweighted")),
    }
    if isinstance(year, int):
        _extras(year, masking, result)
    return result


def _from_files() -> dict | None:
    picked = _pick("calibration")
    if picked is None:
        return None
    path, year, masking, payload = picked
    meta = payload.get("meta") or {}
    fitted = payload.get("logistic")
    result = {
        "available": True, "source": {"kind": "file", "name": path.name}, "model_version": None,
        "year": year, "masking": masking, "prompt_version": _prompt_version(meta),
        "n": (fitted or {}).get("n"), "fitted": _fit_block(fitted),
        "handweighted": _fit_block(payload.get("handweighted")),
        STAGING_BLOCK: _staging_block(fitted, payload.get("handweighted")),
    }
    if year == HELD_OUT_YEAR:
        result["test_result"] = True
        result["label"] = "Held-out test result"
    _extras(year, masking, result)
    policy = result.get("policy")
    if policy and policy.get("model_version"):
        result["model_version"] = policy["model_version"]
    return result


def _heldout_policy(payload: dict, point: dict) -> dict:
    """The policy block for a pre-registered operating point: decided values, outcomes on all held-out pairs."""
    outcomes = point.get("all_pairs") or {}
    upper, within = point.get("wrong_link_upper_95"), point.get("within_alpha_by_upper_bound")
    notes = []
    if isinstance(upper, (int, float)):
        notes.append(
            f"one-sided 95% upper bound on the wrong-link share {100 * upper:.1f}%: "
            f"{'within' if within else 'not within'} alpha ({point.get('wrong_links')} wrong of {point.get('auto_accepted')} accepted)"
        )
    return {
        "alpha": point.get("alpha"), "beta": point.get("beta"),
        "alpha_is_proposal": False, "beta_is_proposal": False,
        "t_high": point.get("t_high"), "t_low": point.get("t_low"),
        "coverage": outcomes.get("coverage"), "review_load": outcomes.get("review_load"),
        "wrong_link_share": outcomes.get("wrong_link_share"), "n": outcomes.get("n"),
        "model_version": (payload.get("meta") or {}).get("model_version"),
        "operating_point": point.get("name"), "wrong_link_upper_95": upper, "within_alpha_by_upper_bound": within,
        "notes": notes, "curve": payload.get("curve_descriptive_only") or [],
    }


def _primary_point(payload: dict) -> dict | None:
    return next((p for p in payload.get("operating_points") or [] if p.get("role") == "primary"), None)


def _from_heldout() -> dict | None:
    """The pre-registered held-out result (heldout_<year>_<masking>.json), when one exists and says it is a test.

    It is the honest headline, so it comes before a fitted model's own selection-year numbers. The ablation it
    shows is the selection year's, labelled as such: the held-out run does not repeat it.
    """
    picked = _pick("heldout")
    if picked is None or picked[1] != HELD_OUT_YEAR:
        return None
    path, year, masking, payload = picked
    meta = payload.get("meta") or {}
    calibration = payload.get("calibration") or {}
    fitted, handweighted = calibration.get("logistic"), calibration.get("handweighted")
    if not isinstance(fitted, dict):
        return None
    result = {
        "available": True, "source": {"kind": "file", "name": path.name}, "model_version": meta.get("model_version"),
        "year": year, "masking": masking, "prompt_version": meta.get("prompt_version"),
        "n": fitted.get("n"), "fitted": _fit_block(fitted), "handweighted": _fit_block(handweighted),
        STAGING_BLOCK: _staging_block(fitted, handweighted),
        "test_result": True, "label": "Held-out test result (pre-registered, run once)",
        "protocol_version": meta.get("protocol_version"),
    }
    point = _primary_point(payload)
    if point:
        result["policy"] = _heldout_policy(payload, point)
    ablation = _pick("ablation", SELECT_YEAR, masking)
    if ablation:
        result["ablation"] = {key: value for key, value in ablation[3].items() if key != "meta"}
        result["ablation_year"] = SELECT_YEAR
    return result


def calibration_result(rel_store) -> dict:
    """The pre-registered held-out result when committed; else the newest table row; else the result files."""
    return _from_heldout() or _from_table(rel_store) or _from_files() or {"available": False}


def latest_policy() -> dict | None:
    """For the summary's hint: the held-out primary point when committed, else the preferred policy file."""
    heldout = _pick("heldout")
    point = _primary_point(heldout[3]) if heldout and heldout[1] == HELD_OUT_YEAR else None
    if point:
        return {"year": heldout[1], **_heldout_policy(heldout[3], point)}
    picked = _pick("policy")
    return {"year": picked[1], **_policy_block(picked[3])} if picked else None


# ---- summary -----------------------------------------------------------------------------------

# The statuses the accept and reject routes act on; a record in any other status would be refused (409).
DECIDABLE_STATUSES = ("needs_review", "auto_accepted")


def _awaiting(record: dict) -> bool:
    """Waiting for a person: stored outcome needs_review, not decided by a reviewer, and still decidable.

    A queued prior that another accept has since superseded keeps analysis_state needs_review but
    status superseded; the review routes refuse it, so it must not sit in the queue or the count.
    """
    return (
        record.get("analysis_state") == "needs_review"
        and record.get("status") in DECIDABLE_STATUSES
        and not apply.is_human_decided(record)
    )


def _hint(policy: dict | None) -> str | None:
    share = ((policy or {}).get("review_load") or {}).get("value")
    if not isinstance(share, (int, float)):
        return None
    return f"policy on the {policy['year']} benchmark sends {100 * share:.1f}% of pairs to review"


def summary(graph_repo) -> dict:
    """Contract 4.6 shape. Outcomes are read the way the re-triage reads them, so the two always agree."""
    awaiting = citation = automatic = decided = 0
    groups = (
        graph_repo.integrity_summary_groups()
        if hasattr(graph_repo, "integrity_summary_groups")
        else [{**record, "n": 1} for record in _all_records(graph_repo)]
    )
    for row in groups:
        n = int(row.get("n") or 0)
        if not n:
            continue
        if apply.is_human_decided(row):
            decided += n
            continue
        if _awaiting(row):
            awaiting += n
        outcome = _before(row)
        if outcome == "explicit_links":
            citation += n
        elif outcome == "auto_accepted":
            automatic += n
    stat = {"label": "Awaiting review", "value": awaiting}
    hint = _hint(latest_policy())
    if hint:
        stat["hint"] = hint
    return {
        "title": "Record integrity", "link": "/app/integrity",
        "stats": [
            stat,
            {"label": "Linked by citation", "value": citation},
            {"label": "Linked automatically", "value": automatic},
            {"label": "Decided by reviewers", "value": decided},
        ],
    }


# ---- queue -------------------------------------------------------------------------------------

class BadCursor(ValueError):
    """The cursor is not one this endpoint issued."""


def encode_cursor(key: tuple) -> str:
    """The sort key of the last item shown. The next page starts after it, so records decided meanwhile
    shift nothing: an offset would skip as many records as were decided on the page before."""
    return base64.urlsafe_b64encode(json.dumps(list(key)).encode("utf-8")).decode("ascii")


def decode_cursor(cursor: str | None) -> tuple | None:
    if not cursor:
        return None
    try:
        key = json.loads(base64.urlsafe_b64decode(cursor.encode("ascii")).decode("utf-8"))
    except (ValueError, binascii.Error, UnicodeError):
        raise BadCursor("cursor is not valid") from None
    if not (isinstance(key, list) and len(key) == 4 and isinstance(key[0], bool) and isinstance(key[3], str)
            and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in key[1:3])):
        raise BadCursor("cursor is not valid")
    return tuple(key)


def _score(record: dict) -> tuple[float | None, str]:
    """(score, kind): the stored integrity_p when there is one, else the stored confidence."""
    p = record.get("integrity_p")
    if p is not None:
        version = record.get("integrity_model_version") or ""
        return p, "handweighted" if version in ("", HANDWEIGHTED_VERSION) else "calibrated"
    return record.get("confidence"), "handweighted"


def _priority(record: dict) -> tuple:
    """abs(p - 0.5) ascending, then newest submission, then record_id; a record without a score goes last.

    The distance is rounded so 0.45 and 0.55 tie, as they do on paper, instead of being split by float noise.
    """
    score, _ = _score(record)
    submitted = parse_submitted(record.get("submitted_at"))
    newest = -submitted.timestamp() if submitted else float("inf")
    return (score is None, round(abs(score - 0.5), 9) if score is not None else 0.0, newest, record.get("record_id") or "")


def _report(record: dict) -> dict:
    return {
        "record_id": record.get("record_id"),
        "asset_id": record.get("asset_id"),
        "tail_number": record.get("tail_number") or record.get("asset_key") or "",
        "submitted_at": record.get("submitted_at"),
        "occurred_at": record.get("occurred_at"),
        "part_name": record.get("part_name"),
        "jasc_code": record.get("jasc_code"),
        "part_location": record.get("part_location"),
        "part_condition": record.get("part_condition"),
        "text": record.get("text"),
    }


def _stored_prior_id(graph_repo, record: dict) -> str:
    """The prior analysis stored, or "" when reading it would mean searching again, which this route never does."""
    if record.get("proposed_prior_id") is None and not graph_repo.superseded_prior_ids(record["record_id"]):
        return ""
    prior_id, source = resolve_prior(graph_repo, record)
    return prior_id if source == "stored" else ""


def queue_page(graph_repo, *, cursor: str | None, limit: int) -> dict:
    """One page of the records awaiting review, most uncertain first."""
    after = decode_cursor(cursor)
    candidates = (
        graph_repo.list_awaiting_review_records()
        if hasattr(graph_repo, "list_awaiting_review_records")
        else _all_records(graph_repo)
    )
    waiting = sorted((r for r in candidates if _awaiting(r)), key=_priority)
    total = len(waiting)
    start = 0 if after is None else bisect.bisect_right([_priority(r) for r in waiting], after)
    page = waiting[start:start + limit]
    prior_ids = {record["record_id"]: _stored_prior_id(graph_repo, record) for record in page}
    wanted = sorted({prior_id for prior_id in prior_ids.values() if prior_id})
    priors = {p["record_id"]: p for p in graph_repo.get_service_records_by_ids(wanted)} if wanted else {}
    items = []
    for record in page:
        score, kind = _score(record)
        prior = priors.get(prior_ids[record["record_id"]])
        items.append({
            **_report(record),
            "label": record.get("classification_label"),
            "rationale": record.get("classification_rationale"),
            "method": record.get("analysis_method"),
            "score": score,
            "score_kind": kind,
            "model_version": record.get("integrity_model_version"),
            "prior": _report(prior) if prior else None,
            "prior_source": "stored" if prior else "none",
            "changed_fields": changed_fields(record, prior) if prior else [],
        })
    more = start + len(page) < total
    return {"items": items, "next_cursor": encode_cursor(_priority(page[-1])) if more else None, "total": total}
