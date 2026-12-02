import csv
import json

import pytest

from graph.memory_store import MemoryGraphStore
from graph.repo import GraphRepository
from integrity import agreement
from integrity.agreement import adjudication_sheet, cohens_kappa, export_items, main, read_labels, write_export

NEW_FIELDS = {"classification_label": "supersedes", "classification_rationale": "r", "analysis_method": "llm",
              "status": "needs_review", "analysis_state": "needs_review", "confidence": 0.77, "integrity_p": 0.61}


def waiting_repo(count, *, extra=()):
    repo = GraphRepository(MemoryGraphStore())
    asset = repo.find_or_create_asset("N1", {})
    repo.create_service_record({"record_id": "PRIOR0001", "asset_key": "N1", "occurred_at": "2024-01-01",
                                "submitted_at": "2024-01-01T10:00:00+00:00", "part_name": "Pump", "jasc_code": "2910",
                                "part_location": "Left", "part_condition": "Leaking", "text": "prior text"})
    repo.link_record_about_asset("PRIOR0001", asset["id"])
    for number in range(count):
        record_id = f"REC{number:05d}"
        repo.create_service_record({"record_id": record_id, "asset_key": "N1", "occurred_at": "2024-03-01",
                                    "submitted_at": f"2024-03-{1 + number % 28:02d}T10:00:00+00:00", "part_name": "Valve",
                                    "jasc_code": "2910", "part_location": "Right", "part_condition": "Leaking",
                                    "text": f"text {number}"})
        repo.update_service_record(record_id, {**NEW_FIELDS, "proposed_prior_id": "PRIOR0001", "integrity_p": 0.5 + number / 1000})
        repo.link_record_about_asset(record_id, asset["id"])
    return repo


def labels(pairs):
    a = {f"Q{i:02d}": x for i, (x, _) in enumerate(pairs)}
    b = {f"Q{i:02d}": y for i, (_, y) in enumerate(pairs)}
    return a, b


def test_the_sample_is_seeded_and_not_the_priority_order():
    repo = waiting_repo(70)
    first = export_items(repo, seed=1)
    assert len(first) == 60 and [i["item"] for i in first][:2] == ["Q01", "Q02"]
    assert [i["record_id"] for i in first] == [i["record_id"] for i in export_items(repo, seed=1)]
    assert [i["record_id"] for i in first] != [i["record_id"] for i in export_items(repo, seed=2)]
    from integrity import dashboard
    queue = [r["record_id"] for r in sorted(agreement.waiting_records(repo), key=dashboard._priority)][:60]
    assert [i["record_id"] for i in first] != queue
    assert first[0]["prior_record_id"] == "PRIOR0001" and "part_name: Pump -> Valve" in first[0]["changed_fields"]


def test_fewer_waiting_than_n_gives_all_of_them():
    assert len(export_items(waiting_repo(5))) == 5


def test_the_reviewers_csv_is_blind_and_the_key_holds_the_stored_answer(tmp_path):
    repo = waiting_repo(3)
    items = export_items(repo)
    key = write_export(items, tmp_path / "a.csv", tmp_path / "k.json", waiting_total=3)
    header = next(csv.reader((tmp_path / "a.csv").open()))
    assert header[-1] == "label" and not any(w in column for column in header for w in ("score", "confidence", "stored", "record_id"))
    assert "0.77" not in (tmp_path / "a.csv").read_text() and "supersedes" not in (tmp_path / "a.csv").read_text()
    stored = json.loads((tmp_path / "k.json").read_text())
    assert stored == key and stored["meta"]["n"] == 3
    entry = stored["items"][items[0]["item"]]
    assert entry["stored_label"] == "supersedes" and entry["stored_method"] == "llm" and entry["record_id"].startswith("REC")


def write_labels(path, rows):
    path.write_text("item,label\n" + "\n".join(f"{i},{l}" for i, l in rows) + "\n")
    return path


def test_read_labels_trims_and_ignores_case(tmp_path):
    assert read_labels(write_labels(tmp_path / "l.csv", [("Q01", " Accept "), ("Q02", "REJECT"), ("Q03", "unsure")])) == {
        "Q01": "accept", "Q02": "reject", "Q03": "unsure"}


@pytest.mark.parametrize("rows,named", [([("Q01", "maybe")], "Q01"), ([("Q01", "accept"), ("Q01", "reject")], "Q01"), ([("Q07", "")], "Q07")])
def test_read_labels_rejects_bad_duplicate_and_missing_labels(tmp_path, rows, named):
    with pytest.raises(ValueError, match=named):
        read_labels(write_labels(tmp_path / "l.csv", rows))


def test_the_textbook_kappa():
    a, b = labels([("accept", "accept")] * 20 + [("accept", "reject")] * 5 + [("reject", "accept")] * 10 + [("reject", "reject")] * 15)
    result = cohens_kappa(a, b)
    assert result["n"] == 50
    assert result["observed_agreement"] == pytest.approx(0.70) and result["expected_agreement"] == pytest.approx(0.50)
    assert result["kappa"] == pytest.approx(0.40)
    low, high = result["kappa_ci95"]
    assert low < 0.40 < high
    assert cohens_kappa(a, b) == result  # seeded


def test_perfect_agreement_is_one_and_the_matrix_sums_to_n():
    a, b = labels([("accept", "accept")] * 6 + [("reject", "reject")] * 4 + [("unsure", "unsure")] * 2)
    result = cohens_kappa(a, b)
    assert result["kappa"] == pytest.approx(1.0)
    assert sum(map(sum, result["confusion_matrix"])) == result["n"] == 12
    a, b = labels([("accept", "reject"), ("reject", "unsure"), ("unsure", "accept"), ("accept", "accept")])
    assert sum(map(sum, cohens_kappa(a, b)["confusion_matrix"])) == 4


def test_kappa_is_none_with_a_reason_when_everyone_says_the_same_thing():
    a, b = labels([("accept", "accept")] * 5)
    result = cohens_kappa(a, b)
    assert result["kappa"] is None and "undefined" in result["kappa_reason"] and result["kappa_ci95"] is None


def test_only_items_both_files_label_count():
    result = cohens_kappa({"Q01": "accept", "Q02": "reject"}, {"Q01": "accept", "Q03": "reject"})
    assert result["n"] == 1 and result["items_only_in_a"] == ["Q02"] and result["items_only_in_b"] == ["Q03"]
    with pytest.raises(ValueError):
        cohens_kappa({"Q01": "accept"}, {"Q02": "accept"})


def test_the_adjudication_sheet_lists_exactly_the_disagreements():
    a = {"Q01": "accept", "Q02": "reject", "Q03": "unsure"}
    b = {"Q01": "accept", "Q02": "accept", "Q03": "reject"}
    key = {"items": {"Q02": {"record_id": "R2", "prior_record_id": "P2", "stored_label": "x"}, "Q03": {"record_id": "R3", "prior_record_id": ""}}}
    rows = adjudication_sheet(a, b, key)
    assert [r["item"] for r in rows] == ["Q02", "Q03"] and rows[0]["record_id"] == "R2"
    assert "stored_label" not in rows[0]


def test_cli_export_names_the_graph_first_and_writes_both_files(tmp_path, capsys):
    argv = ["export", "--out-csv", str(tmp_path / "a.csv"), "--key", str(tmp_path / "k.json"), "--n", "10"]
    assert main(argv, graph_repo=waiting_repo(4)) == 0
    out = capsys.readouterr().out
    assert out.startswith("reading from the in-memory graph") and "exported 4 of 4" in out and "fewer than the 10" in out
    assert (tmp_path / "a.csv").exists() and (tmp_path / "k.json").exists()


def test_cli_export_refuses_with_neo4j_configured_and_no_flag(tmp_path, capsys, monkeypatch):
    def opened(_use_neo4j):
        raise AssertionError("the graph must not be opened")
    monkeypatch.setattr("integrity.agreement._neo4j_configured", lambda: True)
    monkeypatch.setattr("integrity.agreement._open_graph", opened)
    assert main(["export", "--out-csv", str(tmp_path / "a.csv"), "--key", str(tmp_path / "k.json")]) == 2
    captured = capsys.readouterr()
    assert "refused" in captured.err and "--allow-neo4j" in captured.err and not (tmp_path / "a.csv").exists()


def test_cli_kappa_writes_the_result_the_sheet_and_refuses_bad_input(tmp_path, capsys):
    a = write_labels(tmp_path / "a.csv", [("Q01", "accept"), ("Q02", "reject"), ("Q03", "accept"), ("Q04", "reject")])
    b = write_labels(tmp_path / "b.csv", [("Q01", "accept"), ("Q02", "reject"), ("Q03", "reject"), ("Q04", "reject")])
    key = tmp_path / "k.json"
    key.write_text(json.dumps({"meta": {"seed": 5}, "items": {"Q03": {"record_id": "R3", "prior_record_id": "P3"}}}))
    out = tmp_path / "res.json"
    assert main(["kappa", "--a", str(a), "--b", str(b), "--out", str(out), "--key", str(key)]) == 0
    result = json.loads(out.read_text())
    assert result["n"] == 4 and result["kappa"] == pytest.approx(0.5)
    assert len(result["meta"]["a_sha256"]) == 64 and result["meta"]["key_seed"] == 5 and "git_commit" in result["meta"]
    assert "kappa=0.500" in capsys.readouterr().out
    assert len(list(csv.DictReader((tmp_path / "res_adjudication.csv").open()))) == 1
    bad = write_labels(tmp_path / "bad.csv", [("Q01", "yes")])
    assert main(["kappa", "--a", str(bad), "--b", str(b), "--out", str(tmp_path / "x.json")]) == 2
    assert "refused:" in capsys.readouterr().err and not (tmp_path / "x.json").exists()
