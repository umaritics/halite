"""Tests for leakage-safe PrefixBM25 equivalence and temporal prefix isolation."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))

from evaluation.bm25 import BM25Index
from evaluation.bm25_prefix import PrefixBM25


def test_prefix_bm25_matches_bm25_index_exactly():
    docs = [
        "HYDRAULIC PUMP LEAK NEAR LEFT ENGINE",
        "MAIN LANDING GEAR VALVE SEAL WORN",
        "BATTERY PACK VOLTAGE LOW",
        "PUMP PRESSURE SENSOR FAULT",
        "CARGO DOOR LATCH BROKEN",
    ]
    ref = BM25Index(docs)
    pref = PrefixBM25(docs, expand=False)

    for query in ("hydraulic pump leak", "VALVE SEAL", "pump pump"):
        expected = np.asarray(ref.score(query), dtype=np.float64)
        actual = pref.score_prefix(query, len(docs))
        assert np.allclose(actual, expected, atol=1e-9, rtol=1e-12)


def test_prefix_bm25_has_zero_future_leakage_and_respects_exclusions():
    past_docs = [
        "VALVE LEAK IN HYDRAULIC SYSTEM",
        "PUMP SEAL FAILURE",
        "SWITCH CONTACT OPEN",
    ]
    future_a = ["VALVE VALVE VALVE FUTURE RECORD", "SENSOR DEFECT"]
    future_b = ["COMPLETELY UNRELATED FUTURE RECORD", "OTHER"]

    pref_a = PrefixBM25(past_docs + future_a, expand=False)
    pref_b = PrefixBM25(past_docs + future_b, expand=False)

    s_a = pref_a.score_prefix("valve leak", end=3)
    s_b = pref_b.score_prefix("valve leak", end=3)
    assert len(s_a) == 3
    assert np.allclose(s_a, s_b, atol=1e-12)

    s_excl = pref_a.score_prefix("valve leak", end=3, exclude_positions={0})
    assert s_excl[0] == 0.0
    assert math.isfinite(float(s_excl[1]))


def test_prefix_bm25_windowed_and_expanded():
    docs = [
        "HYDRAULIC LINE LEAKING",
        "DOOR SEAL CRACKED",
        "HYD PUMP OVERHEAT",
    ]
    pref = PrefixBM25(docs, expand=True)
    scores = pref.score_prefix("HYD LEAKING", end=3, start=1)
    assert scores[0] == 0.0  # outside [start, end)
    assert scores[2] > 0.0   # matched HYD directly

    full_scores = pref.score_prefix("HYD", end=3)
    assert full_scores[0] > 0.0  # HYD expanded to HYDRAULIC matches doc 0
