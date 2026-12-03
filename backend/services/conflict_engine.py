"""
conflict_engine.py — Conflict detection and adjudication for the maintenance domain.

Public API:
    find_candidate_pairs(graph_repo, record_id, max_candidates) -> list[dict]
    classify_conflict(groq_service, new_record, prior_record) -> dict
    adjudicate(new_record, prior_record, classification, adapter) -> dict
    score_confidence(signals) -> float
    route(record, confidence, threshold) -> str
    process_record(graph_repo, groq_service, adapter, record_id, threshold,
                   allow_stub=False) -> dict

§7 guard: process_record raises RuntimeError if groq_service.is_live is False
and allow_stub is False.  Unit tests pass allow_stub=True.

§5 — confidence threshold: MAINT_CONFIDENCE_THRESHOLD = 0.50, selected by the
recorded T7 evaluation. Runtime callers pass settings.MAINT_CONFIDENCE_THRESHOLD.
"""
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path

from integrity import apply
from integrity.candidates import PAIR_WEIGHTS, rank_candidates
from integrity.citations import parse_citations
from integrity.classify import VALID_LABELS, classify_pair, parse_classification
from integrity.prompts import PROMPT_VERSION, system_prompt

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Confidence scoring weights — one weight per signal, one comment per line.
# ---------------------------------------------------------------------------
WEIGHTS_WITH_CITATION: dict[str, float] = {
    "explicit_supersession_language": 0.40,  # "SUPPLEMENTAL REPORT FOR" in text — strongest
    "classification_supersedes": 0.20,        # LLM says 'supersedes' or 'partial_supersedes'
    "recency_advantage": 0.15,                # New record is clearly later by date
    "authority_advantage": 0.10,              # New record from more authoritative source
    "part_agreement": 0.10,                   # Same PartName and JASCCode
    "proximity_bonus": 0.05,                  # DifficultyDate within 30 days
}

WEIGHTS_NO_CITATION: dict[str, float] = {
    "explicit_supersession_language": 0.0,
    "classification_supersedes": 0.35,        # increased weight
    "recency_advantage": 0.25,                # increased weight
    "authority_advantage": 0.15,              # increased weight
    "part_agreement": 0.15,                   # increased weight
    "proximity_bonus": 0.10,                  # increased weight
}

# Fallback aligned with config.py and .env.example. The evaluation in
# docs/evaluation_results.md selected 0.50; do not change without rerunning it.
# Stored beside every proposal so a later, calibrated model can be told apart from this one.
INTEGRITY_MODEL_VERSION = "handweighted-v0"

MAINT_CONFIDENCE_THRESHOLD: float = float(
    os.environ.get("MAINT_CONFIDENCE_THRESHOLD", "0.50")
)

# Max candidates to retrieve per record — env-overridable.
MAINT_MAX_CANDIDATES: int = int(
    os.environ.get("MAINT_MAX_CANDIDATES", "25")
)

# Pre-registered on the 141-pair development set before held-out evaluation.
CASCADE_SCREEN_THRESHOLD: float = 0.79

# Classification labels and the staging prompt live in integrity; the names stay for importers.
_VALID_LABELS = VALID_LABELS
_CLASSIFICATION_SYSTEM_PROMPT = system_prompt(PROMPT_VERSION)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def find_candidate_pairs(
    graph_repo, record_id: str, max_candidates: int = MAINT_MAX_CANDIDATES,
    analysis_mode: str = "legacy",
) -> list[dict]:
    """
    Find candidate prior records for the given record_id from the same asset's history.

    Scores each prior record on PAIR_WEIGHTS and returns the top max_candidates.
    Only searches within the same asset's graph-constrained history —
    this is the architectural reason a graph is used (not all-pairs comparison).

    Returns list of dicts with keys: record (dict), score (int).
    """
    # Get the target record
    target = graph_repo.get_service_record(record_id)
    if target is None:
        logger.warning("find_candidate_pairs: record %r not found", record_id)
        return []

    # Find the asset linked to this record
    if graph_repo.is_memory:
        target_node = graph_repo.store.get_service_record(record_id)
        if not target_node:
            return []
        sr_node_id = target_node["id"]
        # Find the asset via ABOUT edge
        asset_id = None
        for edge in graph_repo.store.edges:
            if edge["source"] == sr_node_id and edge["type"] == "ABOUT":
                asset_id = edge["target"]
                break
        if asset_id is None:
            logger.debug("find_candidate_pairs: no asset linked to %r", record_id)
            return []
    else:
        rows = graph_repo.store.run_query(
            """
            MATCH (sr:ServiceRecord {record_id: $rid})-[:ABOUT]->(a:Asset)
            RETURN a.id as asset_id
            """,
            {"rid": record_id},
        )
        if not rows:
            return []
        asset_id = rows[0]["asset_id"]

    # Get the full asset history (ascending by occurred_at)
    history = graph_repo.list_asset_history(asset_id, limit=200)

    rejected = graph_repo.rejected_prior_ids(record_id)
    result = rank_candidates(
        target, history,
        ordering="containment" if analysis_mode == "cascade" else "legacy",
        rejected=rejected,
        max_candidates=max_candidates,
    )
    logger.info(
        "find_candidate_pairs: record=%r asset=%r history=%d candidates=%d",
        record_id, asset_id, len(history), len(result),
    )
    return result


def _normalise_cached_classification(value: dict) -> dict:
    """Read both the original flat cache entries and metered cascade entries."""
    result = dict(value)
    result.setdefault("method", "llm")
    result.setdefault("model", "unknown")
    result.setdefault("passes", None)
    result.setdefault("votes", [])
    result.setdefault("prompt_tokens", None)
    result.setdefault("completion_tokens", None)
    result.setdefault("reasoning_tokens", None)
    result.setdefault("total_tokens", None)
    result.setdefault("vote_agreement", None)
    result.setdefault("vote_split", False)
    result.setdefault("timestamp", None)
    result["cache_hit"] = True
    return result


def _save_classification_cache(cache_key: str, value: dict) -> None:
    from config import settings

    cache_dir = Path(settings.MAINT_DATA_DIR)
    cache_path = cache_dir / "cache.json"
    cache = {}
    if cache_path.exists():
        try:
            cache = json.loads(cache_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cache = {}
    cache[cache_key] = {key: item for key, item in value.items() if key != "cache_hit"}
    try:
        cache_dir.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(cache, indent=2), encoding="utf-8")
    except OSError as exc:
        logger.warning("Conflict cache unavailable; continuing without persistence: %s", exc)


def classify_conflict(
    groq_service,
    new_record: dict,
    prior_record: dict,
    *,
    analysis_mode: str = "legacy",
    budget_manager=None,
) -> dict:
    """
    Ask the LLM to classify the conflict relationship between two records.
    Uses caching and supports multiple self-consistency passes.
    """
    from config import settings
    
    new_id = new_record.get("record_id")
    prior_id = prior_record.get("record_id")
    model = getattr(groq_service, "model", "test-model")
    
    # 1. Check cache
    cache_dir = Path(settings.MAINT_DATA_DIR)
    cache_path = cache_dir / "cache.json"
    
    cache = {}
    if cache_path.exists():
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                cache = json.load(f)
        except Exception:
            pass
            
    cache_key = f"{new_id}_{prior_id}_{model}"
    if cache_key in cache and "PYTEST_CURRENT_TEST" not in os.environ:
        logger.info("classify_conflict: CACHE HIT for %s", cache_key)
        return _normalise_cached_classification(cache[cache_key])

    # Legacy preserves the existing configurable pass count.
    passes = max(1, int(os.environ.get("MAINT_SELF_CONSISTENCY_PASSES", "5")))
    final_result = classify_pair(
        groq_service, new_record, prior_record,
        analysis_mode=analysis_mode, passes=passes, budget_manager=budget_manager,
    )
    # Staging's stored and returned shape predates prompt versions; keep it byte for byte.
    final_result.pop("prompt_version")

    # 3. Save to cache
    _save_classification_cache(cache_key, final_result)
        
    return final_result


_parse_classification = parse_classification


def adjudicate(new_record: dict, prior_record: dict, classification: dict, adapter) -> dict:
    """
    Evidence-based adjudication — takes no user input.

    Evidence considered:
      1. Recency:         newer occurred_at favours the new record
      2. Source authority: adapter.source_authority() determines weight
      3. Explicit supersession language in new_record.text
      4. Part/JASC agreement
      5. Days between records

    Returns dict with: action (str), evidence (list[str]), days_between (int|None).
    """
    evidence = []

    new_occurred = new_record.get("occurred_at", "")
    prior_occurred = prior_record.get("occurred_at", "")

    # Recency
    days_between = None
    try:
        d_new = datetime.strptime(new_occurred, "%Y-%m-%d")
        d_prior = datetime.strptime(prior_occurred, "%Y-%m-%d")
        days_between = (d_new - d_prior).days
        if days_between > 0:
            evidence.append(f"new record is {days_between} days later")
        elif days_between < 0:
            evidence.append(f"new record is {abs(days_between)} days EARLIER (unusual)")
    except ValueError:
        evidence.append("could not parse dates for recency comparison")

    # Authority
    new_auth = adapter.source_authority(new_record)
    prior_auth = adapter.source_authority(prior_record)
    if new_auth >= prior_auth:
        evidence.append(f"authority: new={new_auth}, prior={prior_auth} (new >= prior)")
    else:
        evidence.append(f"authority: new={new_auth}, prior={prior_auth} (prior wins on authority)")

    # Explicit supersession language
    new_text = new_record.get("text", "").upper()
    has_explicit = "SUPPLEMENTAL REPORT FOR" in new_text
    if has_explicit:
        evidence.append("explicit 'SUPPLEMENTAL REPORT FOR' citation found")

    # Part agreement
    same_part = (
        new_record.get("part_name", "").strip().lower()
        == prior_record.get("part_name", "").strip().lower()
        and new_record.get("part_name", "").strip()
    )
    same_jasc = (
        new_record.get("jasc_code", "").strip()
        == prior_record.get("jasc_code", "").strip()
        and new_record.get("jasc_code", "").strip()
    )
    if same_part:
        evidence.append(f"same part_name: {new_record.get('part_name', '')!r}")
    if same_jasc:
        evidence.append(f"same jasc_code: {new_record.get('jasc_code', '')!r}")

    # Determine action
    label = classification.get("label", "no_conflict")
    if has_explicit or label == "supersedes":
        action = "supersedes"
    elif label == "partial_supersedes":
        action = "partial_supersedes"
    elif label == "contradicts":
        action = "contradicts"
    else:
        action = "no_action"

    return {
        "action": action,
        "evidence": evidence,
        "days_between": days_between,
    }


def score_confidence(signals: dict) -> float:
    """
    Compute a confidence score in [0, 1] from evidence signals.
    """
    score = 0.0
    has_citation = signals.get("explicit_supersession_language", False)
    weights = WEIGHTS_WITH_CITATION if has_citation else WEIGHTS_NO_CITATION
    
    for key, weight in weights.items():
        if signals.get(key, False):
            if key == "classification_supersedes" and signals.get("classification_vote_agreement") is not None:
                score += weight * float(signals["classification_vote_agreement"])
            else:
                score += weight
    # Clamp to [0, 1]
    return max(0.0, min(1.0, score))


def confidence_signals(
    target: dict, best: dict, classification: dict, days_between, adapter, analysis_mode: str,
) -> dict:
    """The evidence score_confidence adds up for one pair.

    A function of its own so the benchmark can score the hand-weighted baseline with the
    exact signals staging computes, instead of a copy that could drift from it.
    """
    new_text_upper = target.get("text", "").upper()
    return {
        "explicit_supersession_language": "SUPPLEMENTAL REPORT FOR" in new_text_upper,
        "classification_supersedes": classification.get("label") in (
            "supersedes", "partial_supersedes"
        ),
        "recency_advantage": (
            days_between is not None and days_between > 0
        ),
        "authority_advantage": (
            adapter.source_authority(target) >= adapter.source_authority(best)
        ),
        "part_agreement": (
            bool(target.get("part_name", "").strip())
            and target.get("part_name", "").strip().lower()
            == best.get("part_name", "").strip().lower()
            and bool(target.get("jasc_code", "").strip())
            and target.get("jasc_code", "").strip() == best.get("jasc_code", "").strip()
        ),
        "proximity_bonus": (days_between is not None and 0 < days_between <= 30),
        "classification_vote_agreement": (
            classification.get("vote_agreement") if analysis_mode == "cascade" else None
        ),
    }


def route(record: dict, confidence: float, threshold: float, classification: dict = None) -> str:
    """
    Route a record based on classification and confidence.
    """
    label = classification.get("label", "no_conflict") if classification else "no_conflict"

    if classification and classification.get("parse_failed"):
        return "needs_review"
    if label in ("contradicts", "partial_supersedes"):
        return "needs_review"
    if label in ("no_conflict", "scope_disjoint"):
        return "no_action"
        
    return "auto_accepted" if confidence >= threshold else "needs_review"


def _history_size(graph_repo, target: dict) -> int:
    asset = graph_repo.find_or_create_asset(target.get("asset_key", ""))
    return len(graph_repo.list_asset_history(asset["id"]))


def _stored_result(graph_repo, target: dict) -> dict:
    """What a reviewed record already says, returned instead of re-processing it."""
    prior_id = target.get("proposed_prior_id") or ""
    label = target.get("classification_label")
    status = target.get("status")
    return {
        "record_id": target["record_id"],
        "proposed_prior_id": prior_id,
        "candidates_considered": target.get("candidates_considered") or 0,
        "history_size": target.get("history_size") or 0,
        "best_prior": graph_repo.get_service_record(prior_id) if prior_id else None,
        "classification": (
            {"label": label, "rationale": target.get("classification_rationale") or "", "parse_failed": False}
            if label else None
        ),
        "adjudication": None,
        "signals": {},
        "confidence": target.get("confidence"),
        "route": status,
        "parse_failures": 0,
        "status_applied": status,
        "analysis_method": target.get("analysis_method"),
        "skipped": "reviewed",
    }


def _rule_classification(label: str, rationale: str, method: str, model: str, timestamp: str) -> dict:
    return {
        "label": label,
        "rationale": rationale,
        "parse_failed": False,
        "method": method,
        "model": model,
        "passes": 0,
        "votes": [],
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "reasoning_tokens": 0,
        "total_tokens": 0,
        "timestamp": timestamp,
    }


def _rule_result(
    graph_repo, target: dict, classification: dict, *, status: str, confidence: float,
    prior_id: str, dry_run: bool, force: bool, audit,
) -> dict:
    """Persist and describe an outcome decided by a rule rather than by the model."""
    scored_at = classification["timestamp"]
    history_size = _history_size(graph_repo, target)
    if not dry_run:
        apply.drop_stale_model_links(graph_repo, target["record_id"], {prior_id} - {""}, audit=audit)
        apply.record_analysis(graph_repo, target["record_id"], {
            "status": status,
            "analysis_state": "scored",
            "confidence": confidence,
            "scored_at": scored_at,
            "history_size": history_size,
            "candidate_count": 0,
            "candidates_considered": 0,
            "classification_label": classification["label"],
            "classification_rationale": classification["rationale"],
            "analysis_model": classification["model"],
            "analysis_method": classification["method"],
            "analysis_passes": 0,
            "analysis_votes_json": "[]",
            "analysis_prompt_tokens": 0,
            "analysis_completion_tokens": 0,
            "analysis_reasoning_tokens": 0,
            "analysis_total_tokens": 0,
            "analysed_at": scored_at,
            "proposed_prior_id": prior_id,
            "integrity_p": confidence,
            "integrity_model_version": classification["model"],
        }, force=force, audit=audit)
    return {
        "record_id": target["record_id"],
        "proposed_prior_id": prior_id,
        "candidates_considered": 0,
        "history_size": history_size,
        "best_prior": graph_repo.get_service_record(prior_id) if prior_id else None,
        "classification": classification,
        "adjudication": None,
        "signals": {},
        "confidence": confidence,
        "route": status,
        "parse_failures": 0,
        "status_applied": status,
        "analysis_method": classification["method"],
    }


def _explicit_citation_result(graph_repo, target: dict, linked: list[str], **kwargs) -> dict:
    cited = ", ".join(linked)
    classification = _rule_classification(
        "supersedes", f"The report names {cited} as the report it supplements.",
        "explicit_citation", "rule-R1", datetime.now(timezone.utc).isoformat(),
    )
    return _rule_result(
        graph_repo, target, classification, status="auto_accepted", confidence=1.0,
        prior_id=linked[0], **kwargs,
    )


def _cited_prior_missing_result(graph_repo, target: dict, **kwargs) -> dict:
    classification = _rule_classification(
        "cited_prior_missing", "The cited report is not in the corpus, so there is nothing to supersede.",
        "explicit_citation", "rule-R1", datetime.now(timezone.utc).isoformat(),
    )
    return _rule_result(
        graph_repo, target, classification, status="no_action", confidence=0.0, prior_id="", **kwargs,
    )


def process_record(
    graph_repo,
    groq_service,
    adapter,
    record_id: str,
    threshold: float = MAINT_CONFIDENCE_THRESHOLD,
    allow_stub: bool = False,
    dry_run: bool = False,
    analysis_mode: str | None = None,
    budget_manager=None,
    *,
    force: bool = False,
    audit=None,
) -> dict:
    """
    Full conflict-detection pipeline for a single ServiceRecord.

    §7 guard: raises RuntimeError if groq_service.is_live is False
    and allow_stub is False.  Unit tests MUST pass allow_stub=True.

    A reviewed record is returned untouched (skipped="reviewed") unless force is set; a report that
    cites an earlier report is linked to it by rule R1 before any candidate search. `audit` is
    forwarded to integrity.apply, which is the only writer of links and statuses.

    Returns:
      record_id, proposed_prior_id (str), candidates_considered (int), best_prior (dict|None),
      classification (dict|None), adjudication (dict|None),
      signals (dict), confidence (float), route (str),
      parse_failures (int), status_applied (str)
    """
    # §7: refuse to run with canned responses in production context
    if analysis_mode is None:
        from config import settings
        analysis_mode = settings.MAINT_ANALYSIS_MODE
    if analysis_mode not in ("legacy", "cascade"):
        raise ValueError(f"Unknown maintenance analysis mode: {analysis_mode!r}")

    # INTEGRITY_POLICY=calibrated: the fitted confidence and the protocol's primary thresholds decide instead
    # of the hand-weighted score. Loaded first, so a bad setting or a changed model file fails before any write.
    from integrity import live_policy
    policy = live_policy.load() if live_policy.enabled() else None

    target = graph_repo.get_service_record(record_id)
    if target is None:
        raise ValueError(f"process_record: record {record_id!r} not found in graph")

    # 0. A reviewer's decision is never overwritten by re-processing
    if apply.is_human_decided(target) and not force and not dry_run:
        return _stored_result(graph_repo, target)

    # 1. Rule R1: a report that names its prior is linked to it without a model
    citation_ineligible = None
    if parse_citations(target.get("text")):
        citations = apply.apply_explicit_citations(graph_repo, target, dry_run=dry_run, audit=audit)
        if citations["linked"]:
            return _explicit_citation_result(
                graph_repo, target, citations["linked"], dry_run=dry_run, force=force, audit=audit,
            )
        if citations["missing"] and not citations["ineligible"]:
            return _cited_prior_missing_result(graph_repo, target, dry_run=dry_run, force=force, audit=audit)
        citation_ineligible = citations["ineligible"]

    if analysis_mode == "legacy" and not allow_stub and not groq_service.is_live:
        raise RuntimeError(
            "process_record: groq_service is not live (is_live=False). "
            "Running with a canned LLM response would produce meaningless results. "
            "Either configure GROQ_API_KEY or call with allow_stub=True (tests only)."
        )

    parse_failures = 0
    scored_at = datetime.now(timezone.utc).isoformat()
    analysis_model = getattr(groq_service, "model", "unknown")

    # 1. Find candidates
    candidates = find_candidate_pairs(
        graph_repo, record_id, max_candidates=MAINT_MAX_CANDIDATES,
        analysis_mode=analysis_mode,
    )
    history_size = _history_size(graph_repo, target)

    if not candidates:
        if not dry_run:
            apply.drop_stale_model_links(graph_repo, record_id, set(), audit=audit)
            apply.record_analysis(graph_repo, record_id, {
                "status": "no_action",
                "analysis_state": "scored",
                "confidence": 0.0,
                "scored_at": scored_at,
                "history_size": history_size,
                "candidate_count": 0,
                "candidates_considered": 0,
                "classification_label": "no_candidates",
                "classification_rationale": "No comparable earlier record was found.",
                "analysis_model": "none",
                "analysis_method": "screen",
                "analysis_passes": 0,
                "analysis_votes_json": "[]",
                "analysis_prompt_tokens": 0,
                "analysis_completion_tokens": 0,
                "analysis_reasoning_tokens": 0,
                "analysis_total_tokens": 0,
                "analysed_at": scored_at,
                "proposed_prior_id": "",
                "integrity_p": 0.0,
                "integrity_model_version": INTEGRITY_MODEL_VERSION,
            }, force=force, audit=audit)
        result = {
            "record_id": record_id,
            "proposed_prior_id": "",
            "candidates_considered": 0,
            "history_size": history_size,
            "best_prior": None,
            "classification": {
                "label": "no_candidates",
                "rationale": "No comparable earlier record was found.",
                "parse_failed": False,
            },
            "adjudication": None,
            "signals": {},
            "confidence": 0.0,
            "route": "no_action",
            "parse_failures": 0,
            "status_applied": "no_action",
            "analysis_method": "screen",
        }
        if citation_ineligible is not None:
            result["citation_ineligible"] = citation_ineligible
        return result

    # 2. Classify against the top candidate
    best = candidates[0]["record"]
    screen_features = candidates[0].get("screen_features") or {}
    if analysis_mode == "cascade" and screen_features.get("screen_score", 0.0) < CASCADE_SCREEN_THRESHOLD:
        any_scope_match = any(screen_features.get(key) for key in (
            "same_part_name", "same_jasc_code", "same_part_location"
        ))
        classification = {
            "label": "no_conflict" if any_scope_match else "scope_disjoint",
            "rationale": "Deterministic text-and-scope screen found insufficient overlap for model classification.",
            "parse_failed": False,
            "method": "screen",
            "model": "deterministic-screen-v1",
            "passes": 0,
            "votes": [],
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "reasoning_tokens": 0,
            "total_tokens": 0,
            "vote_agreement": None,
            "vote_split": False,
            "timestamp": scored_at,
            "cache_hit": False,
        }
        _save_classification_cache(
            f"{record_id}_{best.get('record_id')}_deterministic-screen-v1",
            classification,
        )
    else:
        if not allow_stub and not groq_service.is_live:
            raise RuntimeError(
                "process_record: groq_service is not live (is_live=False). "
                "The cascade screen requires a live model for this record."
            )
        classification = classify_conflict(
            groq_service, target, best,
            analysis_mode=analysis_mode,
            budget_manager=budget_manager,
        )
    if classification.get("parse_failed"):
        parse_failures += 1
        logger.warning("process_record: parse failure for record %r", record_id)

    # 3. Adjudicate
    adjudication_result = adjudicate(target, best, classification, adapter)

    # 4. Build signals dict
    signals = confidence_signals(
        target, best, classification, adjudication_result.get("days_between"), adapter, analysis_mode,
    )

    # 5. Score confidence
    confidence = score_confidence(signals)
    integrity_p, model_version, unscored_reason = confidence, INTEGRITY_MODEL_VERSION, None

    # 6. Route
    if policy is None:
        routing_decision = route(target, confidence, threshold, classification)
    elif classification.get("method") == "screen":
        # The screen keeps the model away from pairs with too little overlap, as staging does today. The fitted
        # model was never given a screen's label, so the pair is not scored: it is no action, as before.
        routing_decision, integrity_p, model_version = "no_action", None, policy["version"]
    else:
        n_all = len(find_candidate_pairs(graph_repo, record_id, max_candidates=None, analysis_mode=analysis_mode))
        scored = live_policy.score(target, best, classification, n_all, policy)
        model_version, unscored_reason = policy["version"], scored["reason"]
        if scored["outcome"] is None:
            routing_decision, integrity_p = "needs_review", None  # cannot be scored: a person decides
        else:
            routing_decision, integrity_p = scored["outcome"], scored["p"]
            confidence = scored["p"]
    if analysis_mode == "cascade" and classification.get("vote_split"):
        routing_decision = "needs_review"

    # 7. Apply to graph on confirmed supersession
    action = adjudication_result.get("action")
    if policy is not None:
        # The tested policy links whatever it accepts; the model's label only sets full or partial scope.
        links_best = routing_decision == "auto_accepted"
        if links_best:
            action = live_policy.link_scope(classification)
    else:
        links_best = routing_decision == "auto_accepted" and action in ("supersedes", "partial_supersedes")
    if not dry_run:
        apply.drop_stale_model_links(
            graph_repo, record_id, {best["record_id"]} if links_best else set(), audit=audit,
        )
    if links_best:
        if not dry_run:
            apply.link_supersedes(
                graph_repo, record_id, best["record_id"],
                scope=action,
                confidence=confidence,
                rationale=classification.get("rationale", ""),
                method="model",
                model_version=model_version,
                audit=audit,
            )
        status_applied = "auto_accepted"
    else:
        status_applied = routing_decision

    if not dry_run:
        apply.record_analysis(graph_repo, record_id, {
            "status": status_applied, 
            "analysis_state": "needs_review" if status_applied == "needs_review" else "scored",
            "confidence": confidence,
            "scored_at": scored_at,
            "history_size": history_size,
            "candidate_count": len(candidates),
            "candidates_considered": len(candidates),
            "classification_label": classification.get("label") if classification else None,
            "classification_rationale": classification.get("rationale") if classification else None,
            "analysis_model": classification.get("model", analysis_model),
            "analysis_method": classification.get("method", "llm"),
            "analysis_passes": classification.get("passes"),
            "analysis_vote_agreement": classification.get("vote_agreement"),
            "analysis_votes_json": json.dumps(classification.get("votes", [])),
            "analysis_prompt_tokens": classification.get("prompt_tokens"),
            "analysis_completion_tokens": classification.get("completion_tokens"),
            "analysis_reasoning_tokens": classification.get("reasoning_tokens"),
            "analysis_total_tokens": classification.get("total_tokens"),
            "analysed_at": classification.get("timestamp") or scored_at,
            "proposed_prior_id": best["record_id"],
            "integrity_p": integrity_p,
            "integrity_model_version": model_version,
            **({"integrity_unscored_reason": unscored_reason or ""} if policy is not None else {}),
        }, force=force, audit=audit)

    result = {
        "record_id": record_id,
        "proposed_prior_id": best["record_id"],
        "candidates_considered": len(candidates),
        "history_size": history_size,
        "best_prior": best,
        "classification": classification,
        "adjudication": adjudication_result,
        "signals": signals,
        "confidence": confidence,
        "route": routing_decision,
        "parse_failures": parse_failures,
        "status_applied": status_applied,
        "analysis_method": classification.get("method", "llm"),
        "integrity_p": integrity_p,
        "integrity_model_version": model_version,
    }
    if unscored_reason:
        result["integrity_unscored_reason"] = unscored_reason
    if citation_ineligible is not None:
        result["citation_ineligible"] = citation_ineligible
    return result
