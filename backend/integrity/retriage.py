"""Dry-run re-triage: what the queue would look like if every analysed record were decided by rule R1 and the policy.

Run from backend/:
  python -m integrity.retriage --dry-run --model MODEL.json --policy POLICY.json

Nothing is written to the graph; there is no write mode (that is Shahmeer's decision). Records a person has
decided are counted and never re-decided.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from integrity import apply, features as feature_lib
from integrity.bench.run import LeakageError
from integrity.calibrate import predict
from integrity.citations import parse_citations
from integrity.policy import decide
from integrity.proposal import resolve_prior
from services.conflict_engine import find_candidate_pairs

PAGE_SIZE = 100
ANALYSED_STATES = ("scored", "needs_review")
OUTCOMES = ("explicit_links", "auto_accepted", "no_action", "needs_review")
_STORED_OUTCOMES = ("auto_accepted", "no_action", "needs_review")


def _all_records(graph_repo):
    """Every record, a page at a time in a stable order."""
    offset = 0
    while offset is not None:
        page = graph_repo.list_service_records_page(sort="record_id_asc", limit=PAGE_SIZE, offset=offset)
        yield from page["items"]
        offset = page["next"]


def _before(record: dict):
    """The outcome the record is stored with, or None when it cannot be read back.

    Linking a prior overwrites the prior's status with "superseded" (the link is the record of that),
    so the status the record had before is read from status_before_superseded.
    """
    status = record.get("status")
    if status == "superseded":
        status = record.get("status_before_superseded")
    if status == "auto_accepted" and record.get("analysis_method") == "explicit_citation":
        return "explicit_links"
    return status if status in _STORED_OUTCOMES else None


def _stored_classification(record: dict) -> dict:
    """The model's stored answer. A parse failure is not stored as such: it is every vote failing to parse."""
    votes = json.loads(record.get("analysis_votes_json") or "[]")
    return {
        "label": record.get("classification_label"),
        "vote_agreement": record.get("analysis_vote_agreement"),
        "parse_failed": bool(votes) and all(vote.get("parse_failed") for vote in votes),
    }


def _after(graph_repo, record: dict, model: dict, thresholds: dict):
    """(outcome, skip reason): R1 first, then the policy on the stored proposal."""
    if parse_citations(record.get("text")):
        citations = apply.apply_explicit_citations(graph_repo, record, dry_run=True)
        if citations["linked"]:
            return "explicit_links", None
        if citations["missing"] and not citations["ineligible"]:
            return "no_action", None  # the engine's own answer when the cited report is not in the corpus
        return None, "cites_a_report_that_cannot_be_linked"
    prior_id, _ = resolve_prior(graph_repo, record)
    if not prior_id:
        return "no_action", None  # the engine found no earlier report to compare with
    prior = graph_repo.get_service_record(prior_id)
    if prior is None:
        return None, "proposed_prior_not_in_graph"
    classification = _stored_classification(record)
    # find_candidate_pairs only reads the graph, so the real candidate count is used.
    n_candidates = len(find_candidate_pairs(graph_repo, record["record_id"], analysis_mode="cascade"))
    try:
        row = feature_lib.pair_features(
            record, prior, candidate_rank=1, n_candidates=n_candidates, classification=classification, masking="M1",
        )
    except LeakageError:
        return None, "text_names_a_supplemental_report_without_an_id"
    p = predict(model, row)
    return decide(p, classification, t_high=thresholds["t_high"], t_low=thresholds["t_low"]), None


def retriage(graph_repo, model: dict, thresholds: dict, *, now=None) -> dict:
    """Before and after counts of {explicit_links, auto_accepted, no_action, needs_review}, reading only.

    A record that cannot be placed on both sides (no readable stored outcome, a citation that cannot be
    linked, a missing prior) is left out of both and listed under skipped with its reason, so the two tables
    always cover the same records. Staging text is not masked: R1 settles every record that cites before
    features are read, so the features see text without a citation.
    """
    before, after, skipped = Counter(), Counter(), Counter()
    unchanged_reviewed = 0
    for record in _all_records(graph_repo):
        if apply.is_human_decided(record):
            unchanged_reviewed += 1
            continue
        if record.get("analysis_state", "unscored") not in ANALYSED_STATES:
            skipped["not_analysed"] += 1
            continue
        stored = _before(record)
        if stored is None:
            skipped["stored_outcome_unreadable"] += 1
            continue
        outcome, reason = _after(graph_repo, record, model, thresholds)
        if outcome is None:
            skipped[reason] += 1
            continue
        before[stored] += 1
        after[outcome] += 1
    return {
        "as_of": (now or datetime.now(timezone.utc)).isoformat(),
        "before": {name: before[name] for name in OUTCOMES},
        "after": {name: after[name] for name in OUTCOMES},
        "unchanged_reviewed": unchanged_reviewed,
        "skipped": dict(sorted(skipped.items())),
    }


def format_table(result: dict) -> str:
    lines = [f"{'':16}{'before':>8}{'after':>8}"]
    lines += [f"{name:16}{result['before'][name]:>8}{result['after'][name]:>8}" for name in OUTCOMES]
    lines.append(f"unchanged (reviewed by a person): {result['unchanged_reviewed']}")
    lines += [f"skipped, {reason}: {n}" for reason, n in result["skipped"].items()]
    return "\n".join(lines)


def _open_graph():
    """The graph the settings point at, the way the application opens it."""
    from config import settings
    from graph.memory_store import MemoryGraphStore
    from graph.neo4j_client import Neo4jClient
    from graph.repo import GraphRepository

    if settings.DEMO_MODE or not settings.neo4j_configured:
        return GraphRepository(MemoryGraphStore())
    return GraphRepository(Neo4jClient(settings.NEO4J_URI, settings.NEO4J_USERNAME, settings.NEO4J_PASSWORD, database=settings.NEO4J_DATABASE))


def main(argv=None, *, graph_repo=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="the only mode: read the graph, write nothing")
    parser.add_argument("--model", required=True)
    parser.add_argument("--policy", required=True)
    args = parser.parse_args(argv)
    if not args.dry_run:
        print("refused: a write mode is Shahmeer's decision; run with --dry-run", file=sys.stderr)
        return 2
    model = json.loads(Path(args.model).read_text(encoding="utf-8"))
    thresholds = json.loads(Path(args.policy).read_text(encoding="utf-8"))["thresholds"]
    graph_repo = graph_repo or _open_graph()
    print(f"reading from the {'in-memory' if graph_repo.is_memory else 'Neo4j'} graph (dry run, nothing is written)")
    print(format_table(retriage(graph_repo, model, thresholds)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
