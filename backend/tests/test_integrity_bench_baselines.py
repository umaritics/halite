"""The two baselines the new method is compared with: the deployed hand-weighted score, and rules with no model."""
import json

import pytest

from config import settings
from domains.maintenance import MaintenanceDomainAdapter
from graph.memory import MemoryGraphStore
from graph.repo import GraphRepository
from integrity.bench.run import (
    BASELINE_RULES, baseline_report, classify_one, handweighted_outcome, handweighted_report, main, run_baselines,
)
from services.conflict_engine import process_record, score_confidence
from services.conflict_screen import text_overlap_features
from tests.test_integrity_bench_run import benches, bench_file  # noqa: F401  (fixture)


class Model:
    is_live, demo_mode, fallback_invocations, model = True, False, 0, "stub"

    def __init__(self, labels):
        self.labels, self.calls = list(labels), 0

    def extract_json(self, prompt, system_prompt=None, **_):
        label = self.labels[self.calls % len(self.labels)]
        self.calls += 1
        return json.dumps({"label": label, "rationale": "r"})


PRIOR = {"record_id": "PRIOR0001", "asset_key": "N1", "occurred_at": "2024-03-01", "submitted_at": "2024-03-01T10:00:00+00:00",
         "part_name": "UNKNOWN", "part_condition": "", "part_location": "LEFT", "jasc_code": "2913",
         "text": "HYDRAULIC PUMP PRESSURE LOW ON LEFT SYSTEM DURING TAXI CHECK"}


def _repo(new):
    repo = GraphRepository(MemoryGraphStore())
    asset = repo.find_or_create_asset("N1", {})
    for record in (PRIOR, new):
        repo.create_service_record(dict(record))
        repo.link_record_about_asset(record["record_id"], asset["id"])
    return repo


CASES = [
    # same date, same part: the true-correction shape, where recency and proximity never fire (defect D2)
    ({"occurred_at": "2024-03-01", "part_name": "UNKNOWN"}, ["supersedes"]),
    # ten days later, same part and JASC: recency and proximity fire
    ({"occurred_at": "2024-03-11", "part_name": "UNKNOWN"}, ["supersedes"]),
    ({"occurred_at": "2024-03-01", "part_name": "HYDRAULIC PUMP"}, ["supersedes"]),
    ({"occurred_at": "2024-03-01", "part_name": "UNKNOWN"}, ["partial_supersedes"]),
    ({"occurred_at": "2024-03-01", "part_name": "UNKNOWN"}, ["no_conflict"]),
    ({"occurred_at": "2024-03-01", "part_name": "UNKNOWN"}, ["supersedes", "no_conflict", "contradicts", "contradicts", "supersedes"]),
]


@pytest.mark.parametrize("changes,labels", CASES)
def test_handweighted_baseline_routes_a_pair_exactly_as_process_record_does(changes, labels, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "MAINT_DATA_DIR", str(tmp_path))
    new = {**PRIOR, "record_id": "NEWREC001", "submitted_at": "2024-03-06T10:00:00+00:00",
           "text": PRIOR["text"] + " FOUND PUMP FAILED, REPLACED PUMP, OPS CHECK GOOD", **changes}
    staged = process_record(_repo(new), Model(labels), MaintenanceDomainAdapter(), "NEWREC001",
                            threshold=0.50, allow_stub=True, dry_run=True, analysis_mode="cascade")
    row = {"pair_id": "NEWREC001|PRIOR0001", "kind": "positive", "label": 1, "new": new, "prior": PRIOR,
           "screen": text_overlap_features(new, PRIOR), "ranks": {"containment": 1}, "rank": None}
    record = classify_one(Model(labels), row, mode="cascade", prompt="v1", passes=5)
    assert score_confidence(record["handweighted_signals"]) == pytest.approx(staged["confidence"])
    assert handweighted_outcome(record, mode="cascade", threshold=0.50, top_candidate_only=True) == staged["status_applied"]


def _record(label, kind, outcome_label="supersedes", rank=1, screen=1.0, recency=False, split=False, parse_failed=False):
    signals = {"explicit_supersession_language": False, "classification_supersedes": outcome_label in ("supersedes", "partial_supersedes"),
               "recency_advantage": recency, "authority_advantage": True, "part_agreement": True,
               "proximity_bonus": recency, "classification_vote_agreement": 1.0}
    return {"pair_id": f"{kind}{label}{outcome_label}{rank}{recency}|p", "label": label, "kind": kind,
            "predicted_label": outcome_label, "parse_failed": parse_failed, "vote_split": split,
            "containment_rank": rank, "screen": {"screen_score": screen}, "handweighted_signals": signals}


def test_handweighted_report_counts_links_reviews_and_drops():
    records = [
        _record(1, "positive"),                                   # 0.35 + 0.15 + 0.15 = 0.65 -> link
        _record(1, "positive", "partial_supersedes"),             # partial -> review
        _record(1, "positive", rank=2),                           # never classified -> dropped
        _record(1, "positive", screen=0.5),                       # screened out -> dropped
        _record(0, "hard_negative"),                              # wrong link
        _record(0, "presumed_negative", "no_conflict"),           # no action
    ]
    deployed = handweighted_report(records, mode="cascade", threshold=0.5, top_candidate_only=True, seed=1)
    assert deployed["positives_auto_linked"]["value"] == 1 / 4
    assert deployed["positives_sent_to_review"]["value"] == 1 / 4
    assert deployed["positives_dismissed"]["value"] == 2 / 4
    assert deployed["false_link_rate"]["value"] == 1 / 2
    assert deployed["false_link_rate_hard_negatives"]["value"] == 1.0
    assert deployed["wrong_among_auto_links"]["value"] == 1 / 2
    every = handweighted_report(records, mode="cascade", threshold=0.5, top_candidate_only=False, seed=1)
    assert every["positives_auto_linked"]["value"] == 2 / 4  # the rank-2 prior now reaches the model


def test_without_a_vote_agreement_a_supersedes_label_alone_reaches_the_threshold():
    # Defect D4: in legacy mode 0.35 (label) + 0.15 (authority, always true) = 0.50, so the threshold never filters.
    record = _record(0, "presumed_negative")
    record["handweighted_signals"].update(part_agreement=False, classification_vote_agreement=None)
    assert score_confidence(record["handweighted_signals"]) == pytest.approx(0.50)
    assert handweighted_outcome(record, mode="legacy", threshold=0.5, top_candidate_only=True) == "auto_accepted"


def test_rule_baselines_score_every_pair_and_the_top_candidate_only():
    def row(label, kind, containment, same_date, rank, new_len=60, prior_len=30):
        return {"pair_id": f"{kind}{label}{containment}{rank}|p", "label": label, "kind": kind,
                "new": {"occurred_at": "2024-01-01", "text": "N" * new_len},
                "prior": {"occurred_at": "2024-01-01" if same_date else "2023-12-01", "text": "P" * prior_len},
                "screen": {"containment": containment, "screen_score": containment}, "ranks": None, "rank": rank}
    rows = [row(1, "positive", 1.0, True, 1), row(1, "positive", 1.0, True, 2),
            row(0, "hard_negative", 0.96, True, 1, new_len=30), row(0, "presumed_negative", 0.5, False, 1)]
    for r in rows[:2]:
        r["ranks"] = {"containment": r["rank"]}
    report = baseline_report(rows, seed=1)["rules"]
    best = report["same_date_containment_0.95_new_longer"]
    assert best["every_pair"]["confusion"] == {"tp": 2, "fp": 0, "fn": 0, "tn": 2}
    assert best["top_candidate_only"]["confusion"] == {"tp": 1, "fp": 0, "fn": 1, "tn": 2}
    assert report["same_date_and_containment_0.95"]["every_pair"]["confusion"]["fp"] == 1
    assert set(report) == set(BASELINE_RULES)


def test_baselines_command_writes_results_without_report_text(benches, tmp_path, capsys):  # noqa: F811
    out = tmp_path / "baselines.json"
    assert main(["baselines", "--bench", str(bench_file(benches)), "--out", str(out)]) == 0
    result = json.loads(out.read_text())
    assert result["meta"]["split"] == "select" and set(result["rules"]) == set(BASELINE_RULES)
    assert "SUPPLEMENTAL" not in out.read_text().upper()
    assert "pairs:" in capsys.readouterr().out
    assert run_baselines(bench_file(benches), out, seed=3)["meta"]["seed"] == 3


def test_baselines_on_the_test_split_need_a_reason_and_are_logged(benches, tmp_path):  # noqa: F811
    import shutil
    from integrity.bench.run import TestSplitLockedError
    manifest = json.loads(bench_file(benches).with_suffix(".manifest.json").read_text())
    locked = tmp_path / "locked"
    locked.mkdir()
    shutil.copy(bench_file(benches), locked / "bench_2025_M2.jsonl")
    (locked / "bench_2025_M2.manifest.json").write_text(json.dumps({**manifest, "split": "test"}))
    log = tmp_path / "log.jsonl"
    with pytest.raises(TestSplitLockedError):
        run_baselines(locked / "bench_2025_M2.jsonl", tmp_path / "x.json", seed=1, test_log_path=log)
    assert not log.exists() and not (tmp_path / "x.json").exists()
    run_baselines(locked / "bench_2025_M2.jsonl", tmp_path / "x.json", seed=1, unlock_test="frozen rules", test_log_path=log)
    assert json.loads(log.read_text())["stage"] == "baselines"
