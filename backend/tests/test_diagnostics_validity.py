"""Verify diagnostics and prose read SUPERSEDES links via integrity.validity."""
from __future__ import annotations

from fastapi.testclient import TestClient

from investigation.prose import build_reply_prompt
from tests.conftest import _build_test_app


class _LiveDiagnoseLLM:
    demo_mode = False
    is_live = True
    model = "fake-test-model"

    def chat(self, messages, system_prompt="", max_tokens=512, json_mode=False):
        if json_mode:
            return '{"explanation": "Check pump [SWIA2024050100001] and [SWIA2024050300002].", "rare_cases": [], "warnings": []}'
        return '{"symptoms": ["hydraulic leak"], "observations": [], "checks_done": [], "ruled_out": [], "open_questions": []}'


class _DeadLLM:
    demo_mode = True
    is_live = False
    model = "none"


def _make_linked_app(llm=None):
    app = _build_test_app()
    repo = app.state.graph_repo
    asset = repo.find_or_create_asset("N813VALID", {"make": "Boeing", "model": "737"})
    for rid, part_name, text, submitted_at in [
        ("SWIA2024050100001", "PUMP", "Hydraulic pump leak observed at ramp.", "2024-05-01T10:00:00Z"),
        ("SWIA2024050300002", "SEAL", "Hydraulic pump seal leak isolated to main O-ring.", "2024-05-03T10:00:00Z"),
    ]:
        repo.create_service_record({
            "record_id": rid,
            "asset_key": asset["tail_number"],
            "part_name": part_name,
            "text": text,
            "status": "analyzed",  # Non-superseded status; truth lives on SUPERSEDES edge.
            "occurred_at": "2024-05-01",
            "submitted_at": submitted_at,
        })
        repo.link_record_about_asset(rid, asset["id"])
    repo.link_record_supersedes(
        "SWIA2024050300002",
        "SWIA2024050100001",
        "full",
        1.0,
        "Explicit supersession test",
        method="explicit_citation",
    )
    app.state.groq_service = llm or _DeadLLM()
    return app, asset["id"]


def test_degraded_diagnose_reads_supersedes_links_even_when_status_is_analyzed():
    app, asset_id = _make_linked_app(_DeadLLM())
    with TestClient(app) as client:
        resp = client.post(
            "/api/maintenance/diagnose",
            json={"asset_id": asset_id, "symptom_text": "hydraulic pump leak", "allow_degraded": True},
        )
    assert resp.status_code == 200, resp.text
    by_id = {row["record_id"]: row for row in resp.json()["evidence"]}
    assert by_id["SWIA2024050100001"]["is_superseded"] is True
    assert by_id["SWIA2024050300002"]["is_superseded"] is False


def test_live_diagnose_reads_supersedes_links_even_when_status_is_analyzed():
    app, asset_id = _make_linked_app(_LiveDiagnoseLLM())
    with TestClient(app) as client:
        resp = client.post(
            "/api/maintenance/diagnose",
            json={"asset_id": asset_id, "symptom_text": "hydraulic pump leak", "allow_degraded": False},
        )
    assert resp.status_code == 200, resp.text
    by_id = {row["record_id"]: row for row in resp.json()["evidence"]}
    assert by_id["SWIA2024050100001"]["is_superseded"] is True
    assert by_id["SWIA2024050300002"]["is_superseded"] is False


def test_copilot_turn_evidence_reads_supersedes_links_from_validity():
    app, asset_id = _make_linked_app(_DeadLLM())
    with TestClient(app) as client:
        resp = client.post(
            "/api/maintenance/copilot/turn",
            json={"asset_id": asset_id, "message": "hydraulic leak on landing gear"},
        )
    assert resp.status_code == 200, resp.text
    by_id = {row["record_id"]: row for row in resp.json()["evidence"]}
    assert by_id["SWIA2024050100001"]["is_superseded"] is True
    assert by_id["SWIA2024050300002"]["is_superseded"] is False


def test_prose_respects_explicit_is_superseded_false_over_stale_status():
    _, context = build_reply_prompt(
        message="hydraulic leak",
        ranked=[{"part_name": "PUMP", "evidence_record_ids": ["REC1"]}],
        delta={"moved_up": [], "moved_down": [], "new": [], "dropped": []},
        evidence=[
            {
                "record_id": "REC1",
                "asset_id": "N813VALID",
                "occurred_at": "2024-05-01",
                "part_name": "PUMP",
                "status": "superseded",
                "is_superseded": False,
                "text": "Hydraulic leak checked.",
            }
        ],
    )
    assert context["evidence_record_ids"] == ["REC1"]
