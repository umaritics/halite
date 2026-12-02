"""Fleet insights: descriptive counts over every service record. Reads only; no model call, no write.

Nothing here predicts anything. The page that shows it says so, and so does the "label" field.
"""
from __future__ import annotations

from bisect import bisect_left
from datetime import date, timedelta

from integrity import apply
from integrity.retriage import _all_records, _before
from integrity.timeutil import parse_occurred

LABEL = "descriptive, not a prediction"
# From guide 4.12: a repeat fault is the same part failing at least REPEAT_MIN times on one aircraft
# within any REPEAT_WINDOW_DAYS days.
REPEAT_MIN = 3
REPEAT_WINDOW_DAYS = 365
REPEAT_CAP = 50
UNKNOWN_CHAPTER = "unknown"


def _day(value) -> date | None:
    """The occurrence date; also accepts an ISO date-time by its date part."""
    parsed = parse_occurred(value)
    if parsed is None and isinstance(value, str) and len(value.strip()) > 10:
        parsed = parse_occurred(value.strip()[:10])
    return parsed


def _chapter(code) -> str:
    """The two-digit ATA chapter from a JASC code, or "unknown" when the code has no usable two digits."""
    text = str(code or "").strip()
    return text[:2] if len(text) >= 2 and text[:2].isdigit() else UNKNOWN_CHAPTER


def _part_key(name) -> str:
    return " ".join(str(name or "").split()).casefold()


def _month_series(days: list[date]) -> list[dict]:
    if not days:
        return []
    counts: dict[tuple[int, int], int] = {}
    for day in days:
        counts[(day.year, day.month)] = counts.get((day.year, day.month), 0) + 1
    year, month = min(counts)
    last = max(counts)
    series = []
    while (year, month) <= last:
        series.append({"month": f"{year:04d}-{month:02d}", "count": counts.get((year, month), 0)})
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return series


def _best_window(days: list[date]) -> tuple[int, date, date] | None:
    """The largest number of dates inside one window, and that window's first and last date; None below REPEAT_MIN."""
    days = sorted(days)
    span = timedelta(days=REPEAT_WINDOW_DAYS)
    best = None
    for start, first in enumerate(days):
        end = bisect_left(days, first + span + timedelta(days=1))
        size = end - start
        if size >= REPEAT_MIN and (best is None or size > best[0]):
            best = (size, first, days[end - 1])
    return best


def _repeat_faults(records: list[tuple[dict, date]]) -> list[dict]:
    groups: dict[tuple[str, str], list] = {}
    for record, day in records:
        part = _part_key(record.get("part_name"))
        aircraft = record.get("asset_id") or record.get("tail_number")
        if part and aircraft:
            groups.setdefault((str(aircraft), part), []).append((record, day))
    found = []
    for members in groups.values():
        best = _best_window([day for _, day in members])
        if best:
            sample = members[0][0]
            found.append({
                "tail_number": sample.get("tail_number") or "", "asset_id": sample.get("asset_id"),
                "part_name": " ".join(str(sample.get("part_name") or "").split()),
                "count": best[0], "first": best[1].isoformat(), "last": best[2].isoformat(),
            })
    found.sort(key=lambda row: (-row["count"], row["tail_number"], row["part_name"].casefold(), row["first"]))
    return found


def _corrections(records: list[dict]) -> dict:
    """The same definitions integrity.dashboard.summary uses: citation and automatic from the stored outcome,
    reviewer from apply.is_human_decided. total_corrected is the records that a newer record supersedes."""
    citation = automatic = reviewer = corrected = 0
    for record in records:
        if record.get("corrected_by"):
            corrected += 1
        if apply.is_human_decided(record):
            reviewer += 1
            continue
        outcome = _before(record)
        if outcome == "explicit_links":
            citation += 1
        elif outcome == "auto_accepted":
            automatic += 1
    return {
        "linked_by_citation": citation, "linked_automatically": automatic,
        "decided_by_reviewer": reviewer, "total_corrected": corrected,
    }


def summarize(records, *, today=None) -> dict:
    """Descriptive counts over the given record views. `today` is accepted for a fixed clock and is not used:
    no figure here depends on the current date."""
    records = list(records)
    dated = [(record, day) for record in records if (day := _day(record.get("occurred_at"))) is not None]
    days = [day for _, day in dated]
    chapters: dict[str, int] = {}
    for record in records:
        chapter = _chapter(record.get("jasc_code"))
        chapters[chapter] = chapters.get(chapter, 0) + 1
    aircraft = {record.get("asset_id") or record.get("tail_number") for record in records}
    aircraft.discard(None)
    aircraft.discard("")
    repeats = _repeat_faults(dated)
    return {
        "label": LABEL,
        "n_records": len(records),
        "n_aircraft": len(aircraft),
        "date_range": {
            "from": min(days).isoformat() if days else None,
            "to": max(days).isoformat() if days else None,
        },
        "by_month": _month_series(days),
        "by_ata_chapter": [
            {"chapter": chapter, "count": count}
            for chapter, count in sorted(chapters.items(), key=lambda item: (-item[1], item[0]))
        ],
        "repeat_faults": repeats[:REPEAT_CAP],
        "repeat_faults_total": len(repeats),
        "corrections": _corrections(records),
        "records_without_date": len(records) - len(dated),
    }


def fleet_insights(graph_repo) -> dict:
    return summarize(_all_records(graph_repo))
