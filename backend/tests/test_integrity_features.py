import hashlib
import json
import math

import pytest

from integrity.bench.run import LeakageError
from integrity.features import (
    CLOSURE_WORDS, FEATURES, MODEL_FEATURES, bench_feature_rows, feature_names, pair_features, vector,
)
from services.conflict_engine import score_confidence

PRIOR = {
    "record_id": "P1", "text": "SEAL LEAKING AT HYDRAULIC PUMP FLANGE. SUPPLEMENTAL REPORT WILL BE SUBMITTED.",
    "part_name": "PUMP", "jasc_code": "2910", "part_location": "LH", "occurred_at": "2024-03-01",
    "submitted_at": "2024-03-02T10:00:00+00:00",
}
NEW = {
    "record_id": "N1", "text": "HYDRAULIC PUMP FLANGE SEAL LEAKING. FOUND SEAL WORN. REPLACED SEAL.",
    "part_name": "pump", "jasc_code": "2915", "part_location": "RH", "occurred_at": "03/01/2024",
    "submitted_at": "2024-03-05T10:00:00+00:00",
}
NO_MODEL = {"label": None, "vote_agreement": None, "parse_failed": False}


def feats(new=NEW, prior=PRIOR, masking="M1", classification=NO_MODEL, rank=2, n=5):
    return pair_features(new, prior, candidate_rank=rank, n_candidates=n, classification=classification, masking=masking)


def test_structured_flags_and_gap_features():
    f = feats()
    assert f["same_part"] == 1.0 and f["same_jasc"] == 0.0 and f["same_location"] == 0.0
    assert f["same_ata_chapter"] == 1.0
    assert f["occurrence_gap_zero"] == 1.0
    assert f["submission_gap_log"] == pytest.approx(math.log1p(3.0))
    assert f["candidate_rank"] == 2.0 and f["n_candidates_log"] == pytest.approx(math.log1p(5))
    assert all(isinstance(v, float) for v in f.values())


def test_text_overlap_features_come_from_the_screen():
    f = feats()
    assert 0.0 < f["containment"] <= 1.0 and 0.0 < f["jaccard"] <= 1.0
    assert f["shared_tokens_log"] > 0.0


def test_chapter_needs_both_codes():
    assert feats(new={**NEW, "jasc_code": None})["same_ata_chapter"] == 0.0
    assert feats(new={**NEW, "jasc_code": "3210"})["same_ata_chapter"] == 0.0


@pytest.mark.parametrize("part,flag", [("", 1.0), (" unknown ", 1.0), ("None", 1.0), (None, 1.0), ("PUMP", 0.0)])
def test_unknown_part(part, flag):
    assert feats(new={**NEW, "part_name": part})["new_part_unknown"] == flag
    assert feats(prior={**PRIOR, "part_name": part})["prior_part_unknown"] == flag


def test_missing_gap_is_zero_and_negative_is_clamped():
    assert feats(new={**NEW, "submitted_at": None})["submission_gap_log"] == 0.0
    assert feats(new={**NEW, "submitted_at": "2024-03-01T00:00:00+00:00"})["submission_gap_log"] == 0.0


def test_closure_words_whole_phrase_case_insensitive():
    assert CLOSURE_WORDS[0] == "FOUND"
    assert feats()["new_closure_words"] == 1.0
    assert feats(new={**NEW, "text": "pump seal removed  and replaced"})["new_closure_words"] == 1.0
    assert feats(new={**NEW, "text": "PUMP SEAL LEAKING. PROFOUND CONCERN"})["new_closure_words"] == 0.0


def test_label_is_one_hot_and_parse_failure_zeroes_it():
    f = feats(classification={"label": "partial_supersedes", "vote_agreement": 2 / 3, "parse_failed": False})
    assert f["llm_partial"] == 1.0 and sum(f[n] for n in MODEL_FEATURES[:5]) == 1.0
    assert f["llm_vote_agreement"] == pytest.approx(2 / 3) and f["llm_parse_failed"] == 0.0
    failed = feats(classification={"label": "supersedes", "vote_agreement": None, "parse_failed": True})
    assert sum(failed[n] for n in MODEL_FEATURES[:5]) == 0.0
    assert failed["llm_parse_failed"] == 1.0 and failed["llm_vote_agreement"] == 0.0
    assert sum(feats()[n] for n in MODEL_FEATURES[:5]) == 0.0


def test_prior_open_marker_under_m1_only():
    assert feats(masking="M1")["prior_open_marker"] == 1.0
    assert feats(prior={**PRIOR, "text": "SEAL LEAKING"}, masking="M1")["prior_open_marker"] == 0.0
    clean = {**PRIOR, "text": "SEAL LEAKING AT HYDRAULIC PUMP FLANGE."}
    assert "prior_open_marker" not in feats(prior=clean, masking="M2")


def test_candidate_rank_is_left_out_unless_asked_for():
    # PROPOSAL: it leaks the benchmark's construction (hard negatives are never rank 1), so it is opt-in.
    for use in ("features", "both"):
        assert "candidate_rank" not in feature_names("M1", use)
        assert "candidate_rank" in feature_names("M1", use, include_rank=True)
    assert feature_names("M1", "both") == [n for n in FEATURES if n != "candidate_rank"]
    assert feature_names("M2", "both", include_rank=True).count("candidate_rank") == 1
    assert "candidate_rank" not in feature_names("M1", "model", include_rank=True)
    assert feats()["candidate_rank"] == 2.0  # the row still carries it for the ablation


def test_feature_names():
    assert "prior_open_marker" not in feature_names("M2", "both")
    assert "prior_open_marker" in feature_names("M1", "both")
    assert feature_names("M1", "both", include_rank=True) == list(FEATURES)
    assert feature_names("M1", "model") == list(MODEL_FEATURES)
    assert not set(feature_names("M2", "features")) & set(MODEL_FEATURES)
    for bad in (("M3", "both"), ("M1", "all")):
        with pytest.raises(ValueError):
            feature_names(*bad)


def test_features_refuse_unmasked_text():
    cited = {**NEW, "text": "REPLACED SEAL. SUPPLEMENTAL REPORT FOR ABCD20240101: DONE"}
    with pytest.raises(LeakageError):
        feats(new=cited)
    with pytest.raises(LeakageError):
        feats(new={**NEW, "text": "SUPPLEMENTAL REPORT FOR ENGINE FAILURE"})


def test_m2_pair_with_open_marker_raises():
    with pytest.raises(LeakageError):
        feats(masking="M2")
    with pytest.raises(LeakageError):
        feats(new={**NEW, "text": NEW["text"] + " SUPPLEMENTAL REPORT WILL BE SUBMITTED"}, prior={**PRIOR, "text": "SEAL"}, masking="M2")


def test_vector_follows_names():
    assert vector({"a": 1.0, "b": 2.0}, ["b", "a"]) == [2.0, 1.0]


SIGNALS = {"classification_supersedes": True, "classification_vote_agreement": 1.0}


def write_bench(tmp_path):
    rows = []
    for i, label in enumerate(["supersedes", "no_conflict", "supersedes"]):
        new = {**NEW, "record_id": f"N{i}"}
        prior = {**PRIOR, "text": "HYDRAULIC PUMP FLANGE SEAL LEAKING"}
        rows.append({
            "pair_id": f"pair{i}", "kind": "true", "label": label, "masking": "M2", "n_candidates": 3,
            "new": new, "prior": prior, "ranks": {"containment": i + 1} if i else None, "rank": 7,
        })
    bench = tmp_path / "bench_2024_M2.jsonl"
    bench.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return bench


def write_predictions(tmp_path, bench, sha=None):
    preds = tmp_path / "bench_2024_M2__m__p__full.jsonl"
    lines = [
        {"pair_id": pid, "predicted_label": "supersedes", "vote_agreement": 1.0, "parse_failed": False,
         "handweighted_signals": SIGNALS}
        for pid in ("pair2", "pair0")
    ]
    preds.write_text("".join(json.dumps(r) + "\n" for r in lines), encoding="utf-8")
    sha = sha or hashlib.sha256(bench.read_bytes()).hexdigest()
    (tmp_path / (preds.name + ".config.json")).write_text(json.dumps({"bench_sha256": sha}), encoding="utf-8")
    return preds


def test_bench_feature_rows_join_skip_and_confidence(tmp_path):
    bench = write_bench(tmp_path)
    rows, skipped = bench_feature_rows(bench, write_predictions(tmp_path, bench))
    assert [r["pair_id"] for r in rows] == ["pair0", "pair2"] and skipped == 1
    first = rows[0]
    assert first["new_record_id"] == "N0" and first["label"] == "supersedes" and first["masking"] == "M2"
    assert first["features"]["candidate_rank"] == 7.0 and rows[1]["features"]["candidate_rank"] == 3.0
    assert first["features"]["llm_supersedes"] == 1.0
    assert first["handweighted_confidence"] == score_confidence(SIGNALS)


def test_bench_feature_rows_refuse_another_bench(tmp_path):
    bench = write_bench(tmp_path)
    with pytest.raises(ValueError):
        bench_feature_rows(bench, write_predictions(tmp_path, bench, sha="0" * 64))
