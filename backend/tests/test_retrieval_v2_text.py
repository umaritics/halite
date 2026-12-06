"""Tests for v2 aviation abbreviation expansion and conservative part canonicalization."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from common.faa_abbreviations import ABBREVIATIONS, expand_tokens, tokenize_expanded
from common.part_canon import SYNONYMS, build_plural_map, canonical_part


def test_abbreviations_non_empty_and_no_identity():
    assert len(ABBREVIATIONS) >= 100
    for key, val in ABBREVIATIONS.items():
        assert key == key.upper()
        assert val == val.upper()
        assert key != val


def test_expand_tokens_append_mode():
    toks = ["HYD", "VLV", "ASSY", "LEAK"]
    expanded = expand_tokens(toks)
    assert "HYD" in expanded and "HYDRAULIC" in expanded
    assert "VLV" in expanded and "VALVE" in expanded
    assert "ASSY" in expanded and "ASSEMBLY" in expanded
    # Original order comes before expansions
    assert expanded.index("HYD") < expanded.index("HYDRAULIC")


def test_tokenize_expanded_keeps_raw_and_expanded():
    toks = tokenize_expanded("APU CB TRIPPED & XMTR INOP")
    for expected in ("APU", "AUXILIARY", "POWER", "UNIT", "CB", "CIRCUIT", "BREAKER", "INOP", "INOPERATIVE"):
        assert expected in toks


def test_canonical_part_conservative_rules():
    assert canonical_part("tube assy.") == "TUBE"
    assert canonical_part("BRAKE ASSEMBLY,") == "BRAKE"
    assert canonical_part("tubing") == "TUBE"
    assert canonical_part("wiring") == "WIRE"
    assert canonical_part("windscreen") == "WINDSHIELD"
    assert canonical_part("blades", supported_singulars={"BLADE"}, plural_map={"BLADES": "BLADE"}) == "BLADE"
    # Distinct physical parts must never merge
    assert canonical_part("SIGN") == "SIGN"
    assert canonical_part("LIGHT") == "LIGHT"
    assert canonical_part("BULB") == "BULB"
    assert canonical_part("UNKNOWN") == ""
    assert len(SYNONYMS) <= 30


def test_build_plural_map_respects_min_singular_support():
    names = ["BLADE", "BLADE", "BLADE", "BLADES", "RARE", "RARES"]
    pmap = build_plural_map(names, min_singular_support=3)
    assert pmap == {"BLADES": "BLADE"}
