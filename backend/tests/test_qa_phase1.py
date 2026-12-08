"""Regression & contract tests for Phase 1 QA fixes (skip_llm, retrieval forwarding, B7 eval overview)."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tests.test_api_diagnostics import _seed_faa_asset
from tests.test_investigation_sessions import create, environment


class _StrictNoCallGroq:
    demo_mode = False
    model = "no-call-stub"
    fallback_invocations = 0

    @property
    def is_live(self) -> bool:
        return True

    def chat(self, *args, **kwargs):
        raise AssertionError("groq_service.chat must not be called when skip_llm=True")


def test_diagnose_skip_llm_bypasses_model_and_returns_rich_template(client):
    asset = _seed_faa_asset(client.app)
    client.app.state.groq_service = _StrictNoCallGroq()
    client.app.state.settings.RETRIEVAL_MODE = "hybrid_v2"
    resp = client.post(
        "/api/maintenance/diagnose",
        json={
            "asset_id": asset,
            "symptom_text": "hydraulic pump leak at seal",
            "allow_degraded": True,
            "skip_llm": True,
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["explanation"] is None
    assert body["llm_status"] == "unavailable"
    assert body["ranker_mode"] == "hybrid_v2"
    assert body["ranked_checks"]
    fb = body["fallback_explanation"]
    assert "not written by a model" in fb
    assert "Prior report note:" in fb


def test_session_turn_skip_llm_and_hybrid_v2_forwarding(environment):
    client, app, settings, _, headers, asset = environment
    settings.RETRIEVAL_MODE = "hybrid_v2"
    app.state.groq_service = _StrictNoCallGroq()
    row = create(client, headers["owner"], asset)
    path = f"/api/sessions/{row['id']}"
    resp = client.post(
        path + "/turns",
        json={"message": "hydraulic pump leak", "skip_llm": True},
        headers=headers["owner"],
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["llm_status"] == "unavailable"
    assert body["ranker_mode"] == "hybrid_v2"
    assert "not written by a model" in body["reply"]
    assert body["ranked_checks"]
    assert body["evidence"]


def test_evaluation_overview_exposes_b7_and_live_smoke(client):
    overview_resp = client.get("/api/evaluation/overview")
    assert overview_resp.status_code == 200
    overview = overview_resp.json()
    test_keys = {r["method_key"] for r in overview["suite_b_test"]}
    tune_keys = {r["method_key"] for r in overview["suite_b_tune"]}
    assert {"b7_lite", "b7_full"}.issubset(test_keys)
    assert {"b7_lite", "b7_full"}.issubset(tune_keys)
    assert overview["live_smoke"]["modes"]["hybrid_v2"]["empty_hypotheses_count"] == 0

    pairs_resp = client.get("/api/evaluation/pairs?split=test&limit=10")
    assert pairs_resp.status_code == 200
    pairs_payload = pairs_resp.json()
    if pairs_payload["available"] and pairs_payload["pairs"]:
        pid = pairs_payload["pairs"][0]["pair_id"]
        replay = client.get(f"/api/evaluation/replay/{pid}?methods=b1,b2,b5,b7")
        assert replay.status_code == 200
        method_ids = [m["id"] for m in replay.json()["method_comparisons"]]
        assert method_ids == ["b1", "b2", "b5", "b7"]
