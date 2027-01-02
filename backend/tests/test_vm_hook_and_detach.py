"""Tests for >30m VM runtime parsing, --detach enforcement, and .agents/hooks/vm_long_job_guard.py."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
RUNNER_PATH = REPO_ROOT / "scripts" / "vm" / "run_job.py"
GUARD_PATH = REPO_ROOT / ".agents" / "hooks" / "vm_long_job_guard.py"

PKT = timezone(timedelta(hours=5))


def _load(name: str, path: Path):
    if not path.is_file():
        pytest.fail(f"Missing module: {path}")
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


QUEUE_WITH_RUNTIMES = """# Queue

### J03-dense-cache
- Requester: Umar           Work package: UM-E3
- Purpose: build 196k embedding cache
- Commit to run: 954081cba24bc3b4e03158be80197a61b85d6bfb
- Command: python -m evaluation.embeddings
- Inputs: SDR-2023.csv
- Split touched: 2023+2024        Writes to staging: no
- Needs Ollama: no
- Expected runtime: ~3.5 h
- Success check: cache written
- Abort if: free disk below 15 GB
- Outputs: embeddings.npy

### J-short-job
- Requester: Umar           Work package: UM-E2
- Purpose: quick BM25 check
- Commit to run: 954081cba24bc3b4e03158be80197a61b85d6bfb
- Command: python -m evaluation.suite_a --max-queries 50
- Inputs: SDR-2024.csv
- Split touched: 2024 only        Writes to staging: no
- Needs Ollama: no
- Expected runtime: 5 min
- Success check: done
- Abort if: error
- Outputs: out.json
"""


def test_parse_expected_runtime_minutes():
    mod = _load("vm_run_job", RUNNER_PATH)
    assert mod.parse_expected_runtime_minutes("~3.5 h") == pytest.approx(210.0)
    assert mod.parse_expected_runtime_minutes("15 to 45 min") == pytest.approx(45.0)
    assert mod.parse_expected_runtime_minutes("1 to 2 h") == pytest.approx(120.0)
    assert mod.parse_expected_runtime_minutes("20 min") == pytest.approx(20.0)
    assert mod.parse_expected_runtime_minutes("1 h 30 min") == pytest.approx(90.0)
    assert mod.parse_expected_runtime_minutes("") is None


def test_checkback_time_calculation():
    mod = _load("vm_run_job", RUNNER_PATH)
    now = datetime(2026, 12, 30, 22, 0, 0, tzinfo=PKT)
    mins, checkback = mod.compute_checkback_time("~3.5 h", now=now)
    assert mins == pytest.approx(210.0)
    assert checkback == datetime(2026, 12, 31, 1, 30, 0, tzinfo=PKT)


def test_long_job_without_detach_is_rejected_by_runner(tmp_path: Path):
    _load("vm_run_job", RUNNER_PATH)
    qfile = tmp_path / "QUEUE.md"
    qfile.write_text(QUEUE_WITH_RUNTIMES, encoding="utf-8")

    proc = subprocess.run(
        [
            sys.executable,
            str(RUNNER_PATH),
            "--queue-file",
            str(qfile),
            "--job-id",
            "J03-dense-cache",
            "--receipt-dir",
            str(tmp_path / "receipts"),
            "--compute-root",
            str(tmp_path / "compute"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode != 0
    assert "--detach" in (proc.stderr + proc.stdout)


def test_hook_allows_short_vm_checks_and_non_vm_commands(tmp_path: Path):
    guard = _load("vm_long_job_guard", GUARD_PATH)
    qfile = tmp_path / "QUEUE.md"
    qfile.write_text(QUEUE_WITH_RUNTIMES, encoding="utf-8")

    res_local = guard.evaluate_vm_command("pytest tests/test_ops.py", queue_path=qfile)
    assert res_local["decision"] == "allow"

    res_health = guard.evaluate_vm_command(
        'ssh umar@dev1.corp.curatech.pk "nproc; free -h; curl -s http://127.0.0.1:8002/health"',
        queue_path=qfile,
    )
    assert res_health["decision"] == "allow"

    res_short_job = guard.evaluate_vm_command(
        'ssh umar@dev1.corp.curatech.pk "python3 run_job.py --job-id J-short-job"',
        queue_path=qfile,
    )
    assert res_short_job["decision"] == "allow"


def test_hook_denies_long_vm_job_without_nohup_and_gives_checkback(tmp_path: Path):
    guard = _load("vm_long_job_guard", GUARD_PATH)
    qfile = tmp_path / "QUEUE.md"
    qfile.write_text(QUEUE_WITH_RUNTIMES, encoding="utf-8")
    now = datetime(2026, 12, 30, 22, 0, 0, tzinfo=PKT)

    res = guard.evaluate_vm_command(
        'ssh umar@dev1.corp.curatech.pk "python3 /home/umar/halite-compute/run_job.py --job-id J03-dense-cache"',
        queue_path=qfile,
        now=now,
    )
    assert res["decision"] == "deny"
    assert "nohup" in res["reason"].lower()
    assert "--detach" in res["reason"]
    assert "01:30" in res["reason"]


def test_hook_allows_long_vm_job_when_nohup_or_detach_used(tmp_path: Path):
    guard = _load("vm_long_job_guard", GUARD_PATH)
    qfile = tmp_path / "QUEUE.md"
    qfile.write_text(QUEUE_WITH_RUNTIMES, encoding="utf-8")

    res_detach = guard.evaluate_vm_command(
        'ssh umar@dev1.corp.curatech.pk "python3 /home/umar/halite-compute/run_job.py --job-id J03-dense-cache --detach"',
        queue_path=qfile,
    )
    assert res_detach["decision"] == "allow"

    res_nohup = guard.evaluate_vm_command(
        'ssh umar@dev1.corp.curatech.pk "nohup python3 -m evaluation.embeddings > emb.log 2>&1 </dev/null &"',
        queue_path=qfile,
    )
    assert res_nohup["decision"] == "allow"


def test_hook_stdin_stdout_contract(tmp_path: Path):
    _load("vm_long_job_guard", GUARD_PATH)
    payload = {
        "hookEventName": "PreToolUse",
        "cwd": str(REPO_ROOT),
        "toolCall": {
            "id": "call_1",
            "name": "run_command",
            "args": {
                "CommandLine": 'ssh umar@dev1.corp.curatech.pk "docker run --rm halite-api:latest python -m evaluation.run_suite_b"'
            },
        },
    }
    proc = subprocess.run(
        [sys.executable, str(GUARD_PATH)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert out["decision"] == "deny"
    assert "nohup" in out["reason"].lower()
