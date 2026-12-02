"""Fault cases: a report and the corrections that follow it by citation.

A case is a connected group of reports joined only by citations (a report that names the report it
supplements, or a stored explicit-citation SUPERSEDES link). Model and automatic links never join a case.
A case is open when some report promised a supplemental ("will be submitted") and no later report in
the case cites it; otherwise it is closed. A report with no citation in or out is not a case, unless it
carries the promise itself: then it is an open case of one, its supplemental never arrived.

Run from backend/:
  python -m integrity.cases --dry-run          (default; counts only)
  python -m integrity.cases --apply            (writes FaultCase nodes and IN_CASE edges, idempotently)
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone

from integrity.apply import _citation_problem
from integrity.citations import has_open_marker, parse_citations
from integrity.retriage import _all_records, _neo4j_configured, _open_graph
from integrity.timeutil import parse_submitted

BUILDER_VERSION = "cases-v1"
STATUSES = ("open", "closed")
_LATE = datetime.max.replace(tzinfo=timezone.utc)


def _order_key(record: dict) -> tuple:
    return (parse_submitted(record.get("submitted_at")) or _LATE, record["record_id"])


def citation_links(records: list[dict], stored_links=(), rejected=()) -> set[tuple[str, str]]:
    """(citing id, cited id) pairs: explicit citations that hold under rule R1, plus stored citation links,
    minus every pair a reviewer rejected (a NOT_SUPERSEDES edge): a person's decision outranks the text."""
    by_id = {record["record_id"]: record for record in records}
    links: set[tuple[str, str]] = set()
    for record in records:
        for cited_id in parse_citations(record.get("text")):
            prior = by_id.get(cited_id)
            if prior is not None and _citation_problem(record, prior) is None:
                links.add((record["record_id"], cited_id))
    for new_id, old_id in stored_links:
        if new_id in by_id and old_id in by_id and new_id != old_id:
            links.add((new_id, old_id))
    return links - set(rejected)


def _components(ids: list[str], links: set[tuple[str, str]]) -> list[list[str]]:
    parent = {record_id: record_id for record_id in ids}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in sorted(links):
        parent[find(a)] = find(b)
    groups: dict[str, list[str]] = {}
    for record_id in ids:
        groups.setdefault(find(record_id), []).append(record_id)
    return list(groups.values())


def build_cases(records: list[dict], stored_links=(), rejected=()) -> list[dict]:
    """Every fault case in the records, ordered by case_id. Pure: nothing is read or written elsewhere."""
    unique = {record["record_id"]: record for record in records if record.get("record_id")}
    ordered = sorted(unique.values(), key=_order_key)
    links = citation_links(ordered, stored_links, rejected)
    linked = {i for pair in links for i in pair}
    cited = {old for _, old in links}
    cases = []
    for group in _components([r["record_id"] for r in ordered], links):
        members = [unique[i] for i in group]  # already in submitted order
        promising = [m["record_id"] for m in members if has_open_marker(m.get("text"))]
        if len(members) == 1 and not promising:
            continue  # no citation in or out and no promise: not a case
        waiting = [i for i in promising if i not in cited]
        first, last = members[0], members[-1]
        by_id = {m["record_id"]: m for m in members}
        if waiting:
            status = "open"
            reason = "Waiting for a supplemental that no report cites: " + ", ".join(waiting) + "."
        elif promising:
            status = "closed"
            reason = "Every promised supplemental was cited by a later report."
        else:
            status = "closed"
            reason = "No report in the case promised a supplemental."
        cases.append({
            "case_id": first["record_id"],
            "tail_number": first.get("tail_number") or first.get("asset_key") or "",
            "asset_id": first.get("asset_id"),
            "part_name": first.get("part_name", ""),
            "members": [
                {
                    "record_id": m["record_id"], "submitted_at": m.get("submitted_at", ""),
                    "promising": m["record_id"] in promising, "cited": m["record_id"] in cited,
                }
                for m in members
            ],
            "member_count": len(members),
            "first_submitted": first.get("submitted_at", ""),
            "last_submitted": last.get("submitted_at", ""),
            "status": status,
            "reason": reason,
            "waiting_record_ids": waiting,
            "waiting_record_id": waiting[0] if waiting else None,
            "waiting_since": by_id[waiting[0]].get("submitted_at", "") if waiting else None,
            "singleton": len(members) == 1,
        })
    cases.sort(key=lambda case: case["case_id"])
    return cases


def case_counts(cases: list[dict]) -> dict:
    return {
        "cases": len(cases),
        "open": sum(1 for c in cases if c["status"] == "open"),
        "closed": sum(1 for c in cases if c["status"] == "closed"),
        "open_singletons": sum(1 for c in cases if c["status"] == "open" and c["singleton"]),
        "members": sum(c["member_count"] for c in cases),
    }


def load_cases(graph_repo) -> list[dict]:
    """Cases computed from the records and stored citation links as they are now."""
    records = list(_all_records(graph_repo))
    return build_cases(records, graph_repo.list_citation_links(), graph_repo.list_rejected_links())


def apply_cases(graph_repo, cases: list[dict], *, dry_run: bool = True, built_at: str | None = None) -> dict:
    """Write one FaultCase node per case and IN_CASE edges member -> case; running it twice changes nothing.

    A case's previous edges are replaced, and FaultCase nodes whose case no longer exists are removed.
    """
    counts = case_counts(cases)
    existing = set(graph_repo.list_fault_case_ids())
    wanted = {case["case_id"] for case in cases}
    stale = sorted(existing - wanted)
    counts.update({"removed": len(stale), "written": 0, "dry_run": dry_run})
    if dry_run:
        return counts
    stamp = built_at or datetime.now(timezone.utc).isoformat()
    for case in cases:
        graph_repo.replace_fault_case(
            case["case_id"],
            {
                "status": case["status"], "member_count": case["member_count"],
                "first_submitted": case["first_submitted"], "last_submitted": case["last_submitted"],
                "built_at": stamp, "builder_version": BUILDER_VERSION,
            },
            [m["record_id"] for m in case["members"]],
        )
    graph_repo.delete_fault_cases(stale)
    counts["written"] = len(cases)
    return counts


def page_cases(cases: list[dict], *, status: str = "open", limit: int = 25, offset: int = 0) -> dict:
    """One page, newest last activity first; counts cover every case, not only the page."""
    counts = case_counts(cases)
    chosen = [c for c in cases if status == "all" or c["status"] == status]
    chosen.sort(key=lambda c: c["case_id"])
    chosen.sort(key=lambda c: parse_submitted(c["last_submitted"]) or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
    items = chosen[offset:offset + limit]
    nxt = offset + len(items) if offset + len(items) < len(chosen) else None
    dates = [parse_submitted(c["first_submitted"]) for c in cases]
    dates = [d for d in dates if d]
    return {
        "items": items, "total": len(chosen), "next": nxt, "status": status,
        "counts": counts,
        "date_range": {"from": min(dates).date().isoformat(), "to": max(dates).date().isoformat()} if dates else {"from": None, "to": None},
        "rule": "A case is open when a report promised a supplemental and none cites it yet.",
    }


def main(argv=None, *, graph_repo=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="the default: print counts, write nothing")
    mode.add_argument("--apply", action="store_true", help="write FaultCase nodes and IN_CASE edges")
    parser.add_argument("--allow-neo4j", action="store_true", help="use the Neo4j the settings point at; without it only the in-memory graph is opened")
    args = parser.parse_args(argv)
    dry_run = not args.apply
    verb = "dry run, nothing is written" if dry_run else "writing FaultCase nodes"
    if graph_repo is None:
        use_neo4j = _neo4j_configured()
        if use_neo4j and not args.allow_neo4j:
            print("refused: the settings point at a Neo4j graph; pass --allow-neo4j to use it", file=sys.stderr)
            return 2
        print(f"using the {'Neo4j' if use_neo4j else 'in-memory'} graph ({verb})")
        graph_repo = _open_graph(use_neo4j)
    else:
        print(f"using the {'in-memory' if graph_repo.is_memory else 'Neo4j'} graph ({verb})")
    counts = apply_cases(graph_repo, load_cases(graph_repo), dry_run=dry_run)
    for key in ("cases", "open", "closed", "open_singletons", "members", "removed", "written"):
        print(f"{key}: {counts[key]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
