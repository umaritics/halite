#!/usr/bin/env python3
"""Antigravity PreToolUse hook: require nohup/--detach for >30m VM computations."""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
VM_SCRIPTS_DIR = REPO_ROOT / "scripts" / "vm"
if str(VM_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(VM_SCRIPTS_DIR))

from queue_lib import (  # noqa: E402
    LONG_JOB_THRESHOLD_MINUTES,
    compute_checkback_time,
    parse_queue_cards,
)

_VM_SSH_RE = re.compile(r"\bssh\b[^\n]*(?:dev1\.corp\.curatech\.pk|umar@dev1)", re.IGNORECASE)
_DETACHED_RE = re.compile(r"(?:\bnohup\b|--detach\b|\btmux\b|\bsetsid\b|--dry-run\b|--status\b)", re.IGNORECASE)
_HEAVY_COMPUTE_RE = re.compile(
    r"(?:run_job\.py|j01_calibration|suite_a|run_suite_b|suite_b|"
    r"build_embedding_cache|tune_b7|\bfit\.py\b|integrity\.bench\.run|"
    r"retriage|backfill|run_suite_b_offline|run_rq3_offline|run_analysis_backfill|"
    r"docker\s+run\b)",
    re.IGNORECASE,
)
_JOB_ID_RE = re.compile(r"--job-id(?:=|\s+)([A-Za-z0-9_.-]+)")


def evaluate_vm_command(
    command_line: str,
    *,
    queue_path: Path | None = None,
    now: datetime | None = None,
) -> dict:
    """Return ``{'decision': 'allow'}`` or ``{'decision': 'deny', 'reason': ...}``."""
    cmd = command_line or ""
    if not _VM_SSH_RE.search(cmd):
        return {"decision": "allow"}
    if _DETACHED_RE.search(cmd):
        return {"decision": "allow"}
    if not _HEAVY_COMPUTE_RE.search(cmd):
        return {"decision": "allow"}

    qfile = queue_path or (REPO_ROOT / "docs" / "compute" / "QUEUE.md")
    job_match = _JOB_ID_RE.search(cmd)
    runtime_desc = "expected >30 min or unmeasured"
    checkback_hint = "computed checkback time"

    if job_match and qfile.is_file():
        job_id = job_match.group(1)
        cards = parse_queue_cards(qfile.read_text(encoding="utf-8"))
        card = cards.get(job_id)
        if card is not None and card.expected_runtime:
            mins, checkback = compute_checkback_time(card.expected_runtime, now=now)
            if mins is not None and mins <= LONG_JOB_THRESHOLD_MINUTES:
                return {"decision": "allow"}
            runtime_desc = card.expected_runtime
            if checkback is not None:
                checkback_hint = f"{checkback.strftime('%Y-%m-%d %H:%M PKT')} ({checkback.isoformat()})"

    return {
        "decision": "deny",
        "reason": (
            f"VM computation may exceed ~30 minutes ({runtime_desc}). "
            f"Run it detached on the VM with `nohup` (or `run_job.py --detach`) so it survives "
            f"session closure, then inform the user they can close the session and check back at {checkback_hint}."
        ),
    }


def main() -> int:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        print(json.dumps({"decision": "allow"}))
        return 0

    tool_call = payload.get("toolCall") or {}
    if tool_call.get("name") != "run_command":
        print(json.dumps({"decision": "allow"}))
        return 0

    args = tool_call.get("args") or {}
    command_line = str(args.get("CommandLine") or "")
    result = evaluate_vm_command(command_line)
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
