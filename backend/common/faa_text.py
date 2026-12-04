"""Shared FAA SDR narrative regexes and boilerplate stripping (WP-U0 / WP-U2)."""
from __future__ import annotations

import re

CITATION_RE = re.compile(
    r"SUPPLEMENTAL\s+REPORT\s+FOR\s*\(?\s*([A-Z0-9]{6,})\s*\)?",
    re.IGNORECASE,
)
OPEN_MARKER_RE = re.compile(
    r"SUPPLEMENTAL\s+REPORT\s+WILL\s+BE\s+SUBMITTED",
    re.IGNORECASE,
)
_BOILERPLATE_RE = re.compile(
    r"AIRCRAFT\s+WAS\s+GROUNDED\s*:"
    r"|SUPPLEMENTAL\s+REPORT\s+WILL\s+BE\s+SUBMITTED"
    r"|\(\s*OPEN\s*\)"
    r"|\(\s*CLOSED\s*\)",
    re.IGNORECASE,
)
_MANUAL_REF_RE = re.compile(r"\b(\d{2})-\d{2}-\d{2}\b")
_UNKNOWN_PARTS = frozenset({"", "UNKNOWN", "NONE", "NA", "N/A", "NOTREPORTED", "NOT REPORTED", "NOT ENTERED"})


def extract_cited_record_ids(text: str) -> list[str]:
    """Return distinct uppercased record IDs referenced in supplemental citations."""
    seen: list[str] = []
    for match in CITATION_RE.finditer(text or ""):
        cid = match.group(1).strip().upper()
        if cid and cid not in seen:
            seen.append(cid)
    return seen


def split_symptom_and_finding(text: str) -> tuple[str, str]:
    """Split a report at its citation phrase into (symptom_text, finding_text)."""
    raw = (text or "").strip()
    match = CITATION_RE.search(raw)
    if not match:
        return raw, ""
    symptom = raw[: match.start()].rstrip(" *-:\t\n")
    finding = raw[match.end() :].lstrip(" ):*-\t\n")
    return symptom, finding


def strip_boilerplate(text: str) -> str:
    """Remove standard FAA open/closed markers and asterisks without inventing words."""
    cleaned = _BOILERPLATE_RE.sub(" ", text or "")
    cleaned = cleaned.replace("**", " ")
    return re.sub(r"\s+", " ", cleaned).strip()


def normalise_part_name(name: str) -> str:
    """Normalise part names consistently across evaluation and serving."""
    collapsed = re.sub(r"\s+", " ", (name or "").strip().upper())
    if collapsed in _UNKNOWN_PARTS:
        return ""
    return collapsed


def classify_part_change(old_part: str, new_part: str) -> str:
    """Classify correction pair part transitions per CONTRACTS.md §4.4."""
    old_n = normalise_part_name(old_part)
    new_n = normalise_part_name(new_part)
    if not new_n:
        return "named_to_unknown" if old_n else "unknown_to_unknown"
    if not old_n:
        return "unknown_to_named"
    return "same" if old_n == new_n else "named_to_named"


def tokenize_faa(text: str, abbreviations: dict[str, str] | None = None) -> list[str]:
    """Tokenize FAA narrative text, keeping manual codes like ``33-51-00`` and emitting ``ATA33``."""
    cleaned = strip_boilerplate(text).upper()
    manual_tokens: list[str] = []
    for m in _MANUAL_REF_RE.finditer(cleaned):
        manual_tokens.append(m.group(0))
        manual_tokens.append(f"ATA{m.group(1)}")
    words = re.findall(r"[A-Z0-9]+", cleaned)
    abbr = abbreviations or {}
    out: list[str] = []
    for word in words:
        expanded = abbr.get(word, word)
        for part in expanded.split():
            if len(part) >= 2:
                out.append(part)
    for tok in manual_tokens:
        if tok not in out:
            out.append(tok)
    return out
