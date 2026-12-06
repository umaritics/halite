"""Conservative part-name canonicalization (v2).

Preserves ``common.faa_text.normalise_part_name`` semantics while folding
mechanical formatting/plural/synonym variants without merging genuinely
different parts (for instance ``SIGN`` != ``LIGHT`` and ``BULB`` != ``LIGHT``).
"""
from __future__ import annotations

import json
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Iterable

from common.faa_text import normalise_part_name

PLURALS_PATH = Path(__file__).resolve().with_name("part_canon_plurals.json")

_TRAILING_PUNCT_RE = re.compile(r"[\s.,;:/\-]+$")
_TRAILING_ASSY_RE = re.compile(r"(?:\s+(?:ASSY|ASSEMBLY))+$")

# Curated conservative synonym pairs (<= 30 pairs). Always map variants toward
# the dominant canonical FAA PartName; never merge semantically distinct physical
# parts such as SIGN vs LIGHT or BULB vs LIGHT.
SYNONYMS: dict[str, str] = {
    "TUBING": "TUBE",                # Identical fluid/pneumatic conduit family
    "WIRING": "WIRE",                # Bulk wire vs single wire conductor label
    "WIRE HARNESS": "HARNESS",       # Alternate naming for bundled wiring harness
    "WIRING HARNESS": "HARNESS",     # Alternate naming for bundled wiring harness
    "FLOOR BEAM": "FLOORBEAM",       # Spacing variant of airframe floorbeam
    "FLOOR BOARD": "FLOORBOARD",     # Spacing variant of cabin floorboard
    "WINDSCREEN": "WINDSHIELD",      # UK/US FAA terminology for cockpit glass
    "ORING": "O-RING",               # Missing hyphen variant of elastomer ring
    "O RING": "O-RING",              # Space variant of elastomer ring
    "DOORSEAL": "DOOR SEAL",         # Concatenated spacing variant
    "SEATTRACK": "SEAT TRACK",       # Concatenated spacing variant
    "GIRTBAR": "GIRT BAR",           # Concatenated spacing variant
    "SHEARTIE": "SHEAR TIE",         # Concatenated spacing variant
    "SCUFFPLATE": "SCUFF PLATE",     # Concatenated spacing variant
    "FIRE WALL": "FIREWALL",         # Spaced variant of firewall
    "TAIL PIPE": "TAILPIPE",         # Spaced variant of tailpipe
    "HYD LINE": "HYDRAULIC LINE",    # Abbreviated part prefix variant
    "BREAKER": "CIRCUIT BREAKER",    # Short vs full FAA breaker label
    "BATT": "BATTERY",               # Abbreviated part label
    "BATT PACK": "BATTERY PACK",     # Abbreviated battery pack label
    "BAT PACK": "BATTERY PACK",      # Abbreviated battery pack label
    "SOLENOID VALVE": "SOLENOID",    # Paired solenoid actuator naming
    "SOV": "SHUTOFF VALVE",          # Abbreviation vs dominant FAA PartName
    "SHUT OFF VALVE": "SHUTOFF VALVE", # Space variant of shutoff valve
    "VALV": "VALVE",                 # Truncated valve spelling
}


def build_plural_map(part_names: Iterable[str], *, min_singular_support: int = 3) -> dict[str, str]:
    """Return 2023-supported ``{plural: singular}`` plus singular lexicon for ``XS``/``XES`` folding."""
    counts: Counter[str] = Counter()
    for raw in part_names:
        norm = _strip_assy_and_punct(normalise_part_name(raw))
        if norm:
            counts[norm] += 1

    mapping: dict[str, str] = {}
    for name in sorted(counts):
        if name.endswith("ES") and len(name) > 4:
            cand = name[:-2]
            if counts.get(cand, 0) >= min_singular_support and cand != name:
                mapping[name] = cand
                continue
        if name.endswith("S") and not name.endswith("SS") and len(name) > 3:
            cand = name[:-1]
            if counts.get(cand, 0) >= min_singular_support and cand != name:
                mapping[name] = cand
    return mapping


def build_supported_singulars(part_names: Iterable[str], *, min_singular_support: int = 3) -> list[str]:
    """Return sorted singulars occurring >= ``min_singular_support`` times in 2023."""
    counts: Counter[str] = Counter()
    for raw in part_names:
        norm = _strip_assy_and_punct(normalise_part_name(raw))
        if norm:
            counts[norm] += 1
    return sorted(name for name, c in counts.items() if c >= min_singular_support)


def _strip_assy_and_punct(text: str) -> str:
    if not text:
        return ""
    cleaned = _TRAILING_PUNCT_RE.sub("", text).strip()
    cleaned = _TRAILING_ASSY_RE.sub("", cleaned).strip()
    return _TRAILING_PUNCT_RE.sub("", cleaned).strip()


@lru_cache(maxsize=1)
def load_plural_data(path: Path = PLURALS_PATH) -> tuple[dict[str, str], frozenset[str]]:
    if not path.is_file():
        return {}, frozenset()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, dict) and ("plurals" in payload or "singulars" in payload):
            plurals = {str(k): str(v) for k, v in (payload.get("plurals") or {}).items()}
            singulars = frozenset(str(s) for s in (payload.get("singulars") or []))
            return plurals, singulars
        if isinstance(payload, dict):
            return {str(k): str(v) for k, v in payload.items()}, frozenset()
    except Exception:
        pass
    return {}, frozenset()


def load_plural_map(path: Path = PLURALS_PATH) -> dict[str, str]:
    plurals, _ = load_plural_data(path)
    return plurals


def canonical_part(
    name: str,
    *,
    plural_map: dict[str, str] | None = None,
    supported_singulars: Iterable[str] | None = None,
) -> str:
    """Conservatively canonicalize a part name without merging distinct concepts."""
    norm = normalise_part_name(name)
    if not norm:
        return ""
    cleaned = _strip_assy_and_punct(norm)
    if not cleaned:
        return ""
    cleaned = SYNONYMS.get(cleaned, cleaned)
    if plural_map is None and supported_singulars is None:
        pmap, sset = load_plural_data()
    else:
        pmap = plural_map or {}
        sset = frozenset(supported_singulars or ())
    if cleaned in pmap:
        cleaned = pmap[cleaned]
    elif sset:
        if cleaned.endswith("ES") and len(cleaned) > 4 and cleaned[:-2] in sset:
            cleaned = cleaned[:-2]
        elif cleaned.endswith("S") and not cleaned.endswith("SS") and len(cleaned) > 3 and cleaned[:-1] in sset:
            cleaned = cleaned[:-1]
    return SYNONYMS.get(cleaned, cleaned)
