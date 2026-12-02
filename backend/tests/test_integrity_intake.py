"""Free-text and PDF intake: validators, parser, the extract route (writes nothing) and the round-trip evaluation."""
import io
import json

import pytest

from integrity import intake, intake_eval

TEXT = (
    "Report DAL123. Difficulty on 2024-03-01, submitted 2024-03-05. Aircraft 895FD, BOEING 777, serial 41749. "
    "Part Hydraulic Pump, left wing, leaking. JASC 2910. Discrepancy: pump leaking fluid at the fitting."
)
GOOD = {
    "OperatorControlNumber": "DAL123", "DifficultyDate": "2024-03-01", "SubmissionDate": "2024-03-05",
    "RegistryNNumber": "895FD", "AircraftMake": "BOEING", "AircraftModel": "777", "AircraftSerialNumber": "41749",
    "PartName": "Hydraulic Pump", "PartCondition": "leaking", "PartLocation": "left wing", "JASCCode": "2910",
    "Discrepancy": "pump leaking fluid at the fitting",
}


class FakeModel:
    is_live = True

    def __init__(self, reply):
        self.reply = reply
        self.calls = 0

    def extract_json(self, prompt, system_prompt=None, **_):
        self.calls += 1
        return self.reply(prompt) if callable(self.reply) else self.reply


def _fields(values=None, **kw):
    return intake.validate_fields({**GOOD, **(values or {})}, TEXT, **kw)


# ---- validators --------------------------------------------------------------------------------

def test_all_good_is_extracted():
    fields = _fields(known_jasc={"2910"}, known_parts={"hydraulic pump"})
    assert list(fields) == list(intake.FIELDS)
    assert {f["status"] for f in fields.values()} == {"extracted"}


@pytest.mark.parametrize("value", [None, "", "  ", "null", "N/A"])
def test_missing(value):
    assert intake.validate_field("PartName", value, TEXT)["status"] == "missing"


def test_non_text_value_is_missing_with_reason():
    out = intake.validate_field("PartName", ["a"], TEXT)
    assert out["status"] == "missing" and "not text" in out["reason"]


@pytest.mark.parametrize("tail,ok", [("N895FD", True), ("895FD", True), ("n12345", True), ("N1", True),
                                      ("NABC", False), ("N123456", False), ("HELLO", False)])
def test_tail_pattern(tail, ok):
    assert (intake.check_tail(tail) == "") is ok


def test_tail_with_n_found_when_text_omits_it():
    out = intake.validate_field("RegistryNNumber", "N895FD", TEXT)
    assert out["status"] == "extracted"


def test_bad_tail_is_ambiguous():
    out = intake.validate_field("RegistryNNumber", "HELLO", "tail HELLO")
    assert out["status"] == "ambiguous" and "tail" in out["reason"]


def test_dates_parse_both_formats():
    assert intake.check_date("2024-03-01") == "" and intake.check_date("03/01/2024") == ""
    assert intake.check_date("March 1st") != ""
    assert _fields({"DifficultyDate": "03/01/2024"})["DifficultyDate"]["status"] == "extracted"
    bad = _fields({"DifficultyDate": "last week"})["DifficultyDate"]
    assert bad["status"] == "ambiguous"


def test_submission_before_difficulty_is_ambiguous():
    out = _fields({"SubmissionDate": "2024-02-01"})["SubmissionDate"]
    assert out["status"] == "ambiguous" and "before" in out["reason"]
    assert intake.check_submission_order("garbage", "2024-02-01") == ""


def test_jasc_four_digits_and_known():
    assert intake.validate_field("JASCCode", "29", "JASC 29")["status"] == "ambiguous"
    unknown = intake.validate_field("JASCCode", "2910", TEXT, known_jasc={"3241"})
    assert unknown["status"] == "ambiguous" and "corpus" in unknown["reason"]
    assert intake.validate_field("JASCCode", "2910", TEXT, known_jasc={"2910"})["status"] == "extracted"
    assert intake.validate_field("JASCCode", "2910", TEXT, known_jasc=None)["status"] == "extracted"


def test_part_name_seen_before():
    new = intake.validate_field("PartName", "Hydraulic Pump", TEXT, known_parts={"valve"})
    assert new["status"] == "ambiguous" and new["reason"] == "new part name"
    seen = intake.validate_field("PartName", "HYDRAULIC  pump", TEXT, known_parts={"hydraulic pump"})
    assert seen["status"] == "extracted"


def test_invented_value_is_ambiguous_not_found():
    out = intake.validate_field("AircraftMake", "AIRBUS", TEXT)
    assert out["status"] == "ambiguous" and out["reason"] == "not found in the text"
    spaced = intake.validate_field("PartLocation", "LEFT   WING", TEXT)
    assert spaced["status"] == "extracted"


def test_normalize_value():
    assert intake.normalize_value("RegistryNNumber", "N895fd") == "895FD"
    assert intake.normalize_value("DifficultyDate", "03/01/2024") == "2024-03-01"
    assert intake.normalize_value("SubmissionDate", "2024-03-05T09:45:26.140-05:00") == "2024-03-05"
    assert intake.normalize_value("PartName", "  Pump  X ") == "pump x"
    assert intake.normalize_value("PartName", None) == ""


# ---- parser --------------------------------------------------------------------------------------

def test_parser_fenced_and_trailing_text():
    reply = "Sure!\n```json\n" + json.dumps(GOOD) + "\n```\nHope that helps {not json}"
    assert intake.parse_model_json(reply) == GOOD


def test_parser_garbled_returns_none():
    assert intake.parse_model_json("no braces") is None
    assert intake.parse_model_json('{"a": 1') is None
    assert intake.parse_model_json(None) is None


def test_garbled_output_gives_every_field_missing():
    out = intake.extract_fields(TEXT, FakeModel("I cannot do that"))
    assert out["raw"] == "I cannot do that"
    assert {f["status"] for f in out["fields"].values()} == {"missing"}
    assert all(f["reason"] for f in out["fields"].values())


def test_extract_fields_one_call_and_prompt_lists_keys():
    seen = []
    model = FakeModel(lambda prompt: seen.append(prompt) or json.dumps(GOOD))
    out = intake.extract_fields(TEXT, model)
    assert model.calls == 1 and all(name in seen[0] for name in intake.FIELDS)
    assert out["fields"]["JASCCode"]["value"] == "2910"


# ---- PDF -------------------------------------------------------------------------------------------

def _blank_pdf():
    pytest.importorskip("pypdf")
    from pypdf import PdfWriter
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def test_pdf_without_text_layer():
    with pytest.raises(intake.ScannedPdfError):
        intake.pdf_text(_blank_pdf())


def test_unreadable_pdf():
    pytest.importorskip("pypdf")
    with pytest.raises(ValueError):
        intake.pdf_text(b"%PDF-1.4 garbage")


# ---- route -----------------------------------------------------------------------------------------

def _record(repo, rid="R1"):
    repo.create_service_record({
        "record_id": rid, "asset_key": "895FD", "occurred_at": "2024-01-01", "submitted_at": "2024-01-02T00:00:00+00:00",
        "part_name": "Hydraulic Pump", "jasc_code": "2910", "part_location": "Left", "part_condition": "Worn", "text": "earlier",
    })


def test_route_extracts_and_writes_nothing(client):
    app = client.app
    model = FakeModel(json.dumps(GOOD))
    app.state.groq_service = model
    repo = app.state.graph_repo
    _record(repo)
    before = repo.count_service_records()
    resp = client.post("/api/maintenance/intake/extract", data={"text": TEXT})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["fields"]["JASCCode"]["status"] == "extracted"
    assert body["fields"]["PartName"]["status"] == "extracted"
    assert body["fields"]["RegistryNNumber"]["value"] == "895FD"
    assert body["source"] == "text" and "PartName" in body["stored_by_form"]
    assert "OperatorControlNumber" not in body["stored_by_form"]
    assert model.calls == 1
    assert repo.count_service_records() == before


def test_route_flags_new_part_and_unknown_jasc(client):
    client.app.state.groq_service = FakeModel(json.dumps(GOOD))
    resp = client.post("/api/maintenance/intake/extract", data={"text": TEXT}).json()
    assert resp["fields"]["PartName"]["reason"] == "new part name" or resp["fields"]["PartName"]["status"] == "extracted"
    repo = client.app.state.graph_repo
    known = {r.get("jasc_code") for r in repo.list_service_records()}
    if "2910" not in known:
        assert resp["fields"]["JASCCode"]["status"] == "ambiguous"


def test_route_txt_file(client):
    client.app.state.groq_service = FakeModel(json.dumps(GOOD))
    resp = client.post("/api/maintenance/intake/extract", files={"file": ("r.txt", TEXT.encode(), "text/plain")})
    assert resp.status_code == 200 and resp.json()["source"] == "txt"


def test_missing_pypdf_is_a_503_not_a_crash(client, monkeypatch):
    monkeypatch.setitem(__import__("sys").modules, "pypdf", None)
    client.app.state.groq_service = FakeModel(json.dumps(GOOD))
    with pytest.raises(intake.PdfSupportMissing):
        intake.pdf_text(b"%PDF-1.4")
    resp = client.post("/api/maintenance/intake/extract", files={"file": ("r.pdf", b"%PDF-1.4", "application/pdf")})
    assert resp.status_code == 503


def test_route_text_pdf(client):
    pytest.importorskip("pypdf")
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
    writer = PdfWriter()
    page = writer.add_blank_page(width=600, height=200)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)})})
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 20 100 Td (Tail 895FD pump leaking) Tj ET")
    page[NameObject("/Contents")] = writer._add_object(stream)
    buf = io.BytesIO()
    writer.write(buf)
    client.app.state.groq_service = FakeModel(json.dumps({"RegistryNNumber": "895FD"}))
    resp = client.post("/api/maintenance/intake/extract", files={"file": ("r.pdf", buf.getvalue(), "application/pdf")})
    assert resp.status_code == 200 and resp.json()["source"] == "pdf"
    assert resp.json()["fields"]["RegistryNNumber"]["status"] == "extracted"


def test_route_scanned_pdf_is_422(client):
    model = FakeModel(json.dumps(GOOD))
    client.app.state.groq_service = model
    resp = client.post("/api/maintenance/intake/extract", files={"file": ("scan.pdf", _blank_pdf(), "application/pdf")})
    assert resp.status_code == 422 and resp.json()["detail"] == "scanned PDF: no text layer"
    assert model.calls == 0


@pytest.mark.parametrize("kwargs,code", [
    ({"data": {}}, 422),
    ({"data": {"text": "   "}}, 422),
    ({"files": {"file": ("a.docx", b"x", "application/octet-stream")}}, 415),
    ({"files": {"file": ("big.txt", b"x" * (2 * 1024 * 1024 + 1), "text/plain")}}, 413),
])
def test_route_rejects(client, kwargs, code):
    client.app.state.groq_service = FakeModel(json.dumps(GOOD))
    assert client.post("/api/maintenance/intake/extract", **kwargs).status_code == code


def test_route_without_live_model_is_503(client):
    assert client.post("/api/maintenance/intake/extract", data={"text": TEXT}).status_code == 503


def test_route_model_error_is_503(client):
    class Boom(FakeModel):
        def extract_json(self, *a, **k):
            raise RuntimeError("model down")
    client.app.state.groq_service = Boom("")
    assert client.post("/api/maintenance/intake/extract", data={"text": TEXT}).status_code == 503


# ---- round-trip evaluation -----------------------------------------------------------------------------

CSV_HEADER = "OperatorControlNumber,DifficultyDate,SubmissionDate,RegistryNNumber,AircraftMake,AircraftModel,AircraftSerialNumber," \
             "PartName,PartCondition,PartLocation,JASCCode,Discrepancy,StageOfOperationCode,HowDiscoveredCode,NatureOfConditionA,PrecautionaryProcedureA\n"


def _faa_file(tmp_path, name="SDR-2024.csv", rows=12):
    lines = [CSV_HEADER]
    for i in range(rows):
        lines.append(
            f'ID{i:03d},03/{i + 1:02d}/2024,"2024-03-{i + 1:02d}T10:00:00.000-05:00",{800 + i}AB,BOEING,B{i},SER{i},'
            f'PUMP{i % 3},LEAKING,LEFT,29{i % 10}0,"pump {i} leaking at fitting",,,,\n'
        )
    path = tmp_path / name
    path.write_text("".join(lines), encoding="utf-8")
    return path


def _oracle(prompt):
    """A fake model that reads the rendered sentence back perfectly, except it always gets the serial wrong."""
    import re
    text = prompt.split('"""')[1]
    grab = lambda pat: (re.search(pat, text, re.S).group(1).strip() if re.search(pat, text, re.S) else None)
    out = {
        "OperatorControlNumber": grab(r"report (\S+)\."),
        "DifficultyDate": grab(r"occurred on (\S+) and"),
        "SubmissionDate": grab(r"submitted on (\S+?)\."),
        "RegistryNNumber": grab(r"registered as ([^;]+);"),
        "AircraftMake": grab(r"it is a (\S+) "),
        "AircraftModel": grab(r"it is a \S+ (\S+),"),
        "AircraftSerialNumber": "WRONG",
        "PartName": grab(r"part is (.+?), located"),
        "PartLocation": grab(r"located at (.+?), and its"),
        "PartCondition": grab(r"condition is (.+?)\. The JASC"),
        "JASCCode": grab(r"JASC code is (\d+)\."),
        "Discrepancy": grab(r"Discrepancy: (.*)$"),
    }
    return json.dumps(out)


def test_eval_computes_accuracy(tmp_path):
    path = _faa_file(tmp_path)
    report = intake_eval.run(2024, 10, 7, FakeModel(_oracle), faa_path=path, model="fake", base_url="http://x", n_resamples=50)
    fields = report["fields"]
    assert fields["AircraftSerialNumber"]["accuracy"] == 0.0
    assert fields["AircraftSerialNumber"]["status_mix"]["extracted"] + fields["AircraftSerialNumber"]["status_mix"]["ambiguous"] == 10
    for name in intake.FIELDS:
        if name != "AircraftSerialNumber":
            assert fields[name]["accuracy"] == 1.0, name
            assert fields[name]["ci95_low"] <= fields[name]["accuracy"] <= fields[name]["ci95_high"]
    meta = report["meta"]
    assert meta["n"] == 10 and meta["seed"] == 7 and meta["model"] == "fake" and meta["base_url"] == "http://x"
    assert {"git_commit", "git_dirty", "created_at", "template", "template_note"} <= set(meta)
    assert "easier than real free text" in meta["template_note"]
    assert report["calls_failed"] == 0


def test_eval_is_deterministic_for_a_seed(tmp_path):
    path = _faa_file(tmp_path)
    a = intake_eval.run(2024, 5, 3, FakeModel(_oracle), faa_path=path, n_resamples=20)
    b = intake_eval.run(2024, 5, 3, FakeModel(_oracle), faa_path=path, n_resamples=20)
    assert a["fields"] == b["fields"]


def test_eval_counts_failed_calls_against_the_model(tmp_path):
    class Boom(FakeModel):
        def extract_json(self, *a, **k):
            raise RuntimeError("down")
    report = intake_eval.run(2024, 4, 1, Boom(""), faa_path=_faa_file(tmp_path), n_resamples=20)
    assert report["calls_failed"] == 4
    assert report["fields"]["PartName"]["accuracy"] == 0.0


def test_eval_refuses_2025(tmp_path):
    with pytest.raises(ValueError, match="2025"):
        intake_eval.run(2025, 5, 1, FakeModel(_oracle), faa_path=_faa_file(tmp_path))
    with pytest.raises(ValueError, match="2025"):
        intake_eval.run(2024, 5, 1, FakeModel(_oracle), faa_path=_faa_file(tmp_path, name="SDR-2025.csv"))
    assert intake_eval.main(["--year", "2024", "--base-url", "x", "--model", "m", "--faa-path", str(tmp_path / "SDR-2025.csv"),
                             "--out", str(tmp_path / "o.json")]) == 2


def test_render_states_each_field():
    truth = dict(GOOD, AircraftSerialNumber="")
    text = intake_eval.render(truth)
    assert "serial number not stated" in text and "DAL123" in text and "pump leaking fluid" in text
