"""Unit tests for scripts/vm/run_job.py (queue parsing, caps, dry-run, receipt checksums)."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
RUNNER_PATH = REPO_ROOT / "scripts" / "vm" / "run_job.py"


def _load_runner():
    if not RUNNER_PATH.is_file():
        pytest.fail(f"Runner script missing: {RUNNER_PATH}")
    spec = importlib.util.spec_from_file_location("vm_run_job", RUNNER_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


SAMPLE_QUEUE_MD = """# Compute Queue

### J01-20261230-calibration
- Requester: Umar           Work package: UM-E1
- Purpose: calibration night on 2024 tune split
- Commit to run: 9f8a5faa9c7eecf61cb889a0b353eafdd0594c0b
- Command: python scripts/vm/j01_calibration.py --out /outputs/j01_summary.json
- Inputs: SDR-2023.csv, SDR-2024.csv, correction_pairs.csv
- Split touched: 2024 only (2025 locked)        Writes to staging: no
- Needs Ollama: yes            Expected peak RAM outside Ollama: 900 MB      Expected runtime: 15 min
- Checkpointing: writes summary incrementally after each phase
- Success check: summary JSON written with timings for all 4 calibration tasks
- Abort if: provider error rate above 5% or free disk below 15 GB
- Outputs: j01_summary.json

### J-test-locked-2025
- Requester: Umar           Work package: UM-E2
- Purpose: run suite A on 2025
- Commit to run: 9f8a5faa9c7eecf61cb889a0b353eafdd0594c0b
- Command: python -m evaluation.suite_a --split test
- Inputs: SDR-2025.csv
- Split touched: 2025 (test)        Writes to staging: no
- Needs Ollama: no
- Success check: metrics JSON written
- Abort if: free disk below 15 GB
- Outputs: suite_a_2025.json
"""


def test_parse_queue_cards_reads_required_fields(tmp_path: Path):
    mod = _load_runner()
    qfile = tmp_path / "QUEUE.md"
    qfile.write_text(SAMPLE_QUEUE_MD, encoding="utf-8")

    cards = mod.parse_queue_cards(qfile.read_text(encoding="utf-8"))
    assert "J01-20261230-calibration" in cards
    card = cards["J01-20261230-calibration"]
    assert card.requester == "Umar"
    assert card.work_package == "UM-E1"
    assert card.commit == "9f8a5faa9c7eecf61cb889a0b353eafdd0594c0b"
    assert card.needs_ollama is True
    assert card.writes_to_staging is False
    assert "2024" in card.split_touched
    assert card.inputs == ["SDR-2023.csv", "SDR-2024.csv", "correction_pairs.csv"]


def test_2025_split_requires_unlock_reason(tmp_path: Path):
    mod = _load_runner()
    qfile = tmp_path / "QUEUE.md"
    qfile.write_text(SAMPLE_QUEUE_MD, encoding="utf-8")
    cards = mod.parse_queue_cards(qfile.read_text(encoding="utf-8"))

    with pytest.raises(ValueError, match="2025|unlock|pre-registration"):
        mod.validate_job_card(cards["J-test-locked-2025"])


def test_build_docker_command_applies_caps_and_conditional_ollama_network():
    mod = _load_runner()
    cards = mod.parse_queue_cards(SAMPLE_QUEUE_MD)
    card = cards["J01-20261230-calibration"]

    cmd_with_ollama = mod.build_docker_command(
        job_id=card.job_id,
        command=card.command,
        needs_ollama=True,
        src_dir=Path("/home/umar/halite-compute/src"),
        corpus_dir=Path("/home/umar/halite/corpus_data"),
        output_dir=Path("/home/umar/halite-compute/outputs/J01"),
        cache_dir=Path("/home/umar/halite-compute/cache"),
        cpus=1.5,
        memory_mb=2560,
        image="halite-api:latest",
    )
    joined = " ".join(cmd_with_ollama)
    assert "--cpus 1.5" in joined
    assert "--memory 2560m" in joined
    assert "/home/umar/halite-compute/src:/app:ro" in joined
    assert "/home/umar/halite/corpus_data:/app/data:ro" in joined
    assert "--network halite_halite_app" in joined

    cmd_no_ollama = mod.build_docker_command(
        job_id=card.job_id,
        command=card.command,
        needs_ollama=False,
        src_dir=Path("/home/umar/halite-compute/src"),
        corpus_dir=Path("/home/umar/halite/corpus_data"),
        output_dir=Path("/home/umar/halite-compute/outputs/J01"),
        cache_dir=Path("/home/umar/halite-compute/cache"),
        cpus=1.5,
        memory_mb=2560,
        image="halite-api:latest",
    )
    assert "halite_halite_app" not in " ".join(cmd_no_ollama)


def test_receipt_builder_computes_sha256_and_timezone_aware_timestamps(tmp_path: Path):
    mod = _load_runner()
    in_file = tmp_path / "input.csv"
    in_file.write_bytes(b"col1,col2\n1,2\n")
    out_file = tmp_path / "summary.json"
    out_file.write_text('{"ok": true}\n', encoding="utf-8")

    expected_in_sha = hashlib.sha256(in_file.read_bytes()).hexdigest()
    expected_out_sha = hashlib.sha256(out_file.read_bytes()).hexdigest()

    pkt = timezone(timedelta(hours=5))
    started = datetime(2026, 12, 30, 20, 0, 0, tzinfo=pkt)
    finished = datetime(2026, 12, 30, 20, 12, 30, tzinfo=pkt)

    receipt = mod.build_receipt(
        job_id="J01-20261230-calibration",
        requester="Umar",
        steward="Umar",
        commit="9f8a5faa9c7eecf61cb889a0b353eafdd0594c0b",
        command="python scripts/vm/j01_calibration.py",
        input_paths=[in_file],
        output_paths=[out_file],
        split="tune",
        started_at=started,
        finished_at=finished,
        exit_code=0,
        peak_rss_mb=742.5,
        cpu_limit=1.5,
        memory_limit_mb=2560,
        notes="calibration run",
    )

    required_keys = {
        "job_id",
        "requester",
        "steward",
        "commit",
        "command",
        "inputs",
        "split",
        "started_at",
        "finished_at",
        "exit_code",
        "peak_rss_mb",
        "cpu_limit",
        "memory_limit_mb",
        "outputs",
        "notes",
    }
    assert required_keys.issubset(receipt.keys())
    assert receipt["inputs"]["input.csv"] == f"sha256:{expected_in_sha}"
    assert receipt["outputs"]["summary.json"] == f"sha256:{expected_out_sha}"

    parsed_start = datetime.fromisoformat(receipt["started_at"])
    parsed_end = datetime.fromisoformat(receipt["finished_at"])
    assert parsed_start.tzinfo is not None
    assert parsed_end.tzinfo is not None
    assert parsed_end > parsed_start


def test_dry_run_prints_container_command_and_receipt_without_side_effects(tmp_path: Path):
    _load_runner()
    qfile = tmp_path / "QUEUE.md"
    qfile.write_text(SAMPLE_QUEUE_MD, encoding="utf-8")
    receipt_dir = tmp_path / "receipts"

    proc = subprocess.run(
        [
            sys.executable,
            str(RUNNER_PATH),
            "--queue-file",
            str(qfile),
            "--job-id",
            "J01-20261230-calibration",
            "--receipt-dir",
            str(receipt_dir),
            "--dry-run",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "docker run" in proc.stdout
    assert "--cpus 1.5" in proc.stdout
    assert "--memory 2560m" in proc.stdout
    assert '"job_id": "J01-20261230-calibration"' in proc.stdout
    assert '"started_at":' in proc.stdout
    assert not receipt_dir.exists()
