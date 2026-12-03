"""Performance, bounded-cache, and payload-budget checks for Investigation V3."""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient

from api.routes import diagnostics
from investigation.grounding import GroundingParameters, check_reply, fitted_part_tokens
from investigation.research_results import (
    FILES,
    ROOT,
    ResultsUnavailable,
    load_results,
    load_results_json_bytes,
)
from tests.conftest import _build_test_app
from tests.test_api_copilot import seed_case
from tests.test_api_diagnostics import _LiveGroq, _seed_faa_asset
from tests.test_auth_rbac import ADMIN_EMAIL, ADMIN_PASS, _auth_settings, _login


def test_experiments_summary_view_is_compact_and_tamper_checked(tmp_path):
    app = _build_test_app(_auth_settings(tmp_path, RATE_LIMIT_ENABLED=False))
    with TestClient(app) as client:
        admin = _login(client, ADMIN_EMAIL, ADMIN_PASS)
        headers = {'Authorization': f"Bearer {admin['access_token']}"}
        full_resp = client.get('/api/sessions/experiments', headers=headers)
        summary_resp = client.get('/api/sessions/experiments?view=summary', headers=headers)
        assert full_resp.status_code == 200
        assert summary_resp.status_code == 200
        assert summary_resp.headers['cache-control'] == 'private, no-store'
        assert len(summary_resp.content) < 10_000
        assert len(summary_resp.content) * 50 < len(full_resp.content)
        summary = summary_resp.json()
        assert summary['state'] == 'available'
        assert summary['view'] == 'summary'
        assert summary['held_out']['year'] == 2025
        assert len(summary['held_out']['stopping']) == 1
        assert summary['held_out']['stopping'][0]['strategy'] == 'information_gain'

    copy_root = tmp_path / 'results'
    shutil.copytree(ROOT, copy_root, ignore=shutil.ignore_patterns('*.png', '*.csv'))
    assert json.loads(load_results_json_bytes(copy_root, view='full')) == load_results(copy_root)
    target = copy_root / FILES['held_out']
    target.write_bytes(target.read_bytes() + b' ')
    try:
        load_results_json_bytes(copy_root, view='summary')
        raise AssertionError('Expected ResultsUnavailable after tampering cached results')
    except ResultsUnavailable:
        pass


def test_session_summary_single_query_returns_exact_counts(tmp_path):
    app = _build_test_app(_auth_settings(tmp_path, RATE_LIMIT_ENABLED=False))
    with TestClient(app) as client:
        admin = _login(client, ADMIN_EMAIL, ADMIN_PASS)
        headers = {'Authorization': f"Bearer {admin['access_token']}"}
        asset_id = seed_case(app)
        s1 = client.post('/api/sessions', json={'title': 'One', 'asset_id': asset_id}, headers=headers).json()
        client.post(f"/api/sessions/{s1['id']}/turns", json={'message': 'hydraulic leak'}, headers=headers)
        client.post('/api/sessions', json={'title': 'Two', 'asset_id': asset_id}, headers=headers)
        s3 = client.post('/api/sessions', json={'title': 'Three', 'asset_id': asset_id}, headers=headers).json()
        client.post(
            f"/api/sessions/{s3['id']}/close",
            json={'outcome_note': 'Replaced pump.', 'outcome_part': 'PUMP'},
            headers=headers,
        )
        summary = client.get('/api/sessions/summary', headers=headers).json()
        assert summary['stats'] == [
            {'label': 'Open investigations', 'value': 2},
            {'label': 'Closed investigations', 'value': 1},
        ]
        assert summary['detail'] == {'open': 2, 'closed': 1, 'turns': 1, 'with_outcome': 1}


def test_grounding_fitted_part_tokens_cache_preserves_missing_part_guard():
    tokens, _ = fitted_part_tokens()
    assert 'valve' in tokens
    params = GroundingParameters(0.2, 0.5, 1.0, provenance='test-cache')
    result = check_reply(
        'Valve assembly failed in [REC123456].',
        [{'record_id': 'REC123456', 'part_name': 'PUMP', 'text': 'Hydraulic pump leaked at seal.'}],
        parameters=params,
    )
    sentence = result['sentences'][0]
    assert sentence['level'] in ('weak', 'unsupported')
    assert 'valve' in sentence['candidates'][0]['guards']['missing_parts']


def test_diag_cache_bounds_entries_and_diagnose_avoids_n_plus_1(tmp_path, monkeypatch):
    monkeypatch.setattr('config.settings.MAINT_DATA_DIR', str(tmp_path))
    oversized = {f'k{i}': {'ok': i} for i in range(diagnostics.MAX_DIAG_CACHE_ENTRIES + 12)}
    diagnostics._save_cache(oversized)
    loaded = diagnostics._load_cache()
    assert len(loaded) == diagnostics.MAX_DIAG_CACHE_ENTRIES
    assert 'k0' not in loaded
    assert f'k{diagnostics.MAX_DIAG_CACHE_ENTRIES + 11}' in loaded

    app = _build_test_app(_auth_settings(tmp_path, RATE_LIMIT_ENABLED=False))
    with TestClient(app) as client:
        asset_id = _seed_faa_asset(app)
        app.state.groq_service = _LiveGroq('Hydraulic pump leak reported in SWIA2025091876593.')
        calls = []
        original_get = app.state.graph_repo.get_service_record

        def spy(rid):
            calls.append(rid)
            return original_get(rid)

        monkeypatch.setattr(app.state.graph_repo, 'get_service_record', spy)
        admin = _login(client, ADMIN_EMAIL, ADMIN_PASS)
        resp = client.post(
            '/api/maintenance/diagnose',
            json={'asset_id': asset_id, 'symptom_text': 'Hydraulic pump leak'},
            headers={'Authorization': f"Bearer {admin['access_token']}"},
        )
        assert resp.status_code == 200, resp.text
        assert calls == []
        assert resp.json()['evidence'][0]['record_id'] == 'SWIA2025091876593'
