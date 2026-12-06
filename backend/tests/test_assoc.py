"""Tests for SymptomPartAssociation ("RESOLVED_BY" symptom->part prior)."""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from evaluation.assoc import MODEL_VERSION, SymptomPartAssociation


def test_assoc_fit_score_pruning_and_roundtrip(tmp_path):
    discrepancies = [
        "HYD LEAK ON ACTUATOR ROD",
        "HYDRAULIC FLUID LEAKING FROM RAM",
        "HYD SEEPAGE AT CYLINDER",
        "OIL DRIPPING UNDER ENGINE COWL",
        "INOP EMERGENCY EXIT FLOOR SIGN",
        "PASSENGER DOOR HANDLE STUCK",
        "APU EXHAUST TEMP HIGH FAULT",
        "AUXILIARY POWER UNIT EGT WARNING",
        "APU START INOP EGT LIMIT",
    ]
    parts = [
        "ACTUATOR",
        "ACTUATOR",
        "ACTUATOR",
        "PUMP",
        "SIGN",
        "HANDLE",
        "SENSOR",
        "SENSOR",
        "SENSOR",
    ]
    model = SymptomPartAssociation.fit(
        discrepancies,
        parts,
        fit_years=[2023],
        min_part_support=3,
        min_token_df=2,
        max_token_df_ratio=0.80,
        beta=0.1,
        top_parts_per_token=1,
    )
    assert model.parts == ["ACTUATOR", "SENSOR"]
    ranked = model.score("HYD LEAK", assoc_lambda=0.5, top_k=10)
    assert ranked
    assert ranked[0]["part_name"] == "ACTUATOR"
    assert ranked[0]["sources"] == ["assoc"]

    # Unknown query tokens return empty list cleanly
    assert model.score("XYZQWERTY UNKNOWNTOKEN") == []

    # Save & load gzip JSON round-trip
    out = model.save(tmp_path / "assoc_test.json.gz")
    loaded = SymptomPartAssociation.load(out)
    meta = loaded.metadata()
    assert meta["model_version"] == MODEL_VERSION
    assert meta["fit_years"] == [2023]
    ranked_loaded = loaded.score("APU EGT", assoc_lambda=0.5, top_k=10)
    ranked_orig = model.score("APU EGT", assoc_lambda=0.5, top_k=10)
    assert [r["part_name"] for r in ranked_loaded] == [r["part_name"] for r in ranked_orig]
    assert math.isclose(ranked_loaded[0]["score"], ranked_orig[0]["score"], rel_tol=1e-6, abs_tol=1e-5)
