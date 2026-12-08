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


def test_rich_copilot_dossier_and_gemini_compat_payload(monkeypatch):
    from investigation.prose import build_rich_reply_prompt
    from services.groq_service import GroqService

    ranked = [
        {
            "part_name": "INTERCOSTAL",
            "score": 0.92,
            "evidence_count": 3,
            "sources": ["asset_history", "bm25"],
            "evidence_record_ids": ["SWIA2025010100001"],
        }
    ]
    evidence = [
        {
            "record_id": "SWIA2025010100001",
            "asset_id": "813SK",
            "occurred_at": "2025-02-01",
            "part_name": "INTERCOSTAL",
            "status": "accepted",
            "is_superseded": False,
            "text": "Corrosion found on aft cargo floor intercostal flange.",
        },
        {
            "record_id": "SWIA2024010100002",
            "asset_id": "813SK",
            "occurred_at": "2024-05-01",
            "part_name": "FLOOR PANEL",
            "status": "superseded",
            "is_superseded": True,
            "text": "Initial report blamed floor panel before intercostal inspection.",
        },
    ]
    prompt, meta = build_rich_reply_prompt(
        message="Corrosion found in aft cargo floor",
        ranked=ranked,
        delta={"moved_up": [], "moved_down": [], "new": [], "dropped": []},
        evidence=evidence,
        case_state={"symptoms": ["corrosion"], "observations": [], "checks_done": [], "ruled_out": [], "open_questions": []},
    )
    assert "Superseded / False-Lead Alerts" in prompt
    assert "SWIA2025010100001" in meta["evidence_record_ids"]
    assert "SWIA2024010100002" in meta["evidence_record_ids"]

    captured = {}

    class _FakeResp:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "choices": [{"message": {"content": "Check intercostal SWIA2025010100001."}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5},
            }

    class _FakeClient:
        def __init__(self, timeout=None):
            self.timeout = timeout

        def post(self, url, json=None, headers=None):
            captured["url"] = url
            captured["payload"] = json
            return _FakeResp()

        def close(self):
            return None

    import services.groq_service as gs_mod

    monkeypatch.setattr(gs_mod.httpx, "Client", _FakeClient)
    svc = GroqService(
        "test-gemini-key",
        "gemini-2.5-flash",
        demo_mode=False,
        provider="openai_compatible",
        openai_compat_base_url="https://generativelanguage.googleapis.com/v1beta/openai",
        is_rich_chat=True,
    )
    out = svc.chat([{"role": "user", "content": "hi"}])
    assert "SWIA2025010100001" in out
    assert captured["payload"]["reasoning_effort"] == "low"
    assert captured["url"].endswith("/chat/completions")

    svc.chat([{"role": "user", "content": "extract"}], json_mode=True)
    assert captured["payload"]["reasoning_effort"] == "low"
    assert "response_format" not in captured["payload"]


def test_gemini_404_auto_discovers_live_flash_model(monkeypatch):
    """When a configured Gemini model returns 404, GroqService discovers a live Flash model and retries."""
    from services.groq_service import GroqService, select_best_gemini_model

    assert select_best_gemini_model(
        ["models/text-embedding-004", "models/gemini-2.5-flash", "models/gemini-3.5-flash-lite"],
        current_model="gemini-2.5-flash",
    ) == "gemini-3.5-flash-lite"

    calls = []

    class _Resp:
        def __init__(self, status_code, body, text=""):
            self.status_code = status_code
            self._body = body
            self.text = text

        def raise_for_status(self):
            if self.status_code >= 400:
                raise RuntimeError(f"HTTP {self.status_code}")

        def json(self):
            return self._body

    class _FakeClient:
        def __init__(self, timeout=None):
            self.timeout = timeout

        def post(self, url, json=None, headers=None):
            calls.append(("POST", url, json["model"]))
            if json["model"] == "gemini-2.5-flash":
                return _Resp(404, {"error": {"message": "model not found"}}, text="model not found")
            return _Resp(
                200,
                {
                    "choices": [{"message": {"content": "Auto-switched OK."}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 8, "completion_tokens": 4},
                },
            )

        def get(self, url, headers=None):
            calls.append(("GET", url, None))
            return _Resp(
                200,
                {
                    "data": [
                        {"id": "models/gemini-embedding-001"},
                        {"id": "models/gemini-3.8-flash"},
                        {"id": "models/gemini-3.5-flash-lite"},
                    ]
                },
            )

        def close(self):
            return None

    import services.groq_service as gs_mod

    monkeypatch.setattr(gs_mod.httpx, "Client", _FakeClient)
    svc = GroqService(
        "test-gemini-key",
        "gemini-2.5-flash",
        demo_mode=False,
        provider="openai_compatible",
        openai_compat_base_url="https://generativelanguage.googleapis.com/v1beta/openai",
        is_rich_chat=True,
    )
    out = svc.chat([{"role": "user", "content": "diagnose"}])
    assert out == "Auto-switched OK."
    assert svc.model == "gemini-3.5-flash-lite"
    assert calls[0] == ("POST", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "gemini-2.5-flash")
    assert calls[1][0] == "GET"
    assert calls[2] == ("POST", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "gemini-3.5-flash-lite")


def test_gemini_retries_on_503_and_fails_over_cleanly(monkeypatch):
    """Transient Gemini 503 blips retry automatically and fail over to a sibling Flash model."""
    from services.groq_service import GroqService

    models_called = []

    class _Resp:
        def __init__(self, status_code, body, text=""):
            self.status_code = status_code
            self._body = body
            self.text = text

        def raise_for_status(self):
            if self.status_code >= 400:
                raise RuntimeError(f"HTTP {self.status_code}")

        def json(self):
            return self._body

    class _FakeClient:
        def __init__(self, timeout=None):
            self.timeout = timeout

        def post(self, url, json=None, headers=None):
            models_called.append(json["model"])
            if len(models_called) < 3:
                return _Resp(503, {"error": {"message": "overloaded"}}, text="overloaded")
            return _Resp(
                200,
                {
                    "choices": [{"message": {"content": "Final verdict confirmed."}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 12, "completion_tokens": 5},
                },
            )

        def close(self):
            return None

    import services.groq_service as gs_mod

    monkeypatch.setattr(gs_mod.httpx, "Client", _FakeClient)
    svc = GroqService(
        "test-gemini-key",
        "gemini-3.5-flash-lite",
        demo_mode=False,
        provider="openai_compatible",
        openai_compat_base_url="https://generativelanguage.googleapis.com/v1beta/openai",
        is_rich_chat=True,
    )
    out = svc.chat([{"role": "user", "content": "final verdict?"}])
    assert out == "Final verdict confirmed."
    assert models_called == [
        "gemini-3.5-flash-lite",
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
    ]
