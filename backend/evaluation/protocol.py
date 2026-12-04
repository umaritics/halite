"""Benchmark leakage rules and visibility assertions (BENCHMARK_PROTOCOL.md)."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable, Mapping, Any


def _to_utc(dt: Any) -> datetime | None:
    if dt is None:
        return None
    if hasattr(dt, "to_pydatetime"):
        dt = dt.to_pydatetime()
    if not isinstance(dt, datetime):
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def assert_no_leak(
    query_record_id: str,
    query_submitted_dt: datetime,
    hits: Iterable[Mapping[str, Any]],
    *,
    excluded_ids: set[str] | None = None,
    query_chain_id: str | None = None,
) -> None:
    """Fail loudly if any retrieved hit violates knowledge-time visibility or chain exclusion."""
    q_ts = _to_utc(query_submitted_dt)
    if q_ts is None:
        raise ValueError(f"Query {query_record_id} lacks a valid submission timestamp.")
    blocked = set(excluded_ids or ())
    if query_record_id:
        blocked.add(query_record_id)

    for hit in hits:
        hid = str(hit.get("record_id") or hit.get("OperatorControlNumber") or "")
        if hid and hid in blocked:
            raise AssertionError(
                f"Leakage detected for query {query_record_id}: hit {hid} is excluded/same-chain."
            )
        if query_chain_id and hit.get("chain_id") == query_chain_id:
            raise AssertionError(
                f"Leakage detected for query {query_record_id}: hit {hid} shares chain_id={query_chain_id}."
            )
        h_ts = _to_utc(hit.get("_submitted_dt") or hit.get("submitted_dt"))
        if h_ts is None:
            raise AssertionError(
                f"Leakage check failed for query {query_record_id}: hit {hid} missing submission timestamp."
            )
        if h_ts >= q_ts:
            raise AssertionError(
                f"Temporal leak for query {query_record_id} ({q_ts.isoformat()}): "
                f"hit {hid} submitted at {h_ts.isoformat()}."
            )
