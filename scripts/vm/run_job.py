#!/usr/bin/env python3
"""VM Compute Steward runner: execute QUEUE.md jobs in capped containers (foreground or --detach)."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Iterable

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from queue_lib import (  # noqa: E402
    DEFAULT_CPUS,
    DEFAULT_MEMORY_MB,
    LONG_JOB_THRESHOLD_MINUTES,
    MIN_FREE_DISK_GB,
    PKT,
    JobCard,
    build_checkout_commands,
    build_docker_command,
    build_receipt,
    compute_checkback_time,
    compute_sha256,
    parse_expected_runtime_minutes,
    parse_queue_cards,
    validate_job_card,
)

__all__ = [
    "JobCard",
    "parse_queue_cards",
    "validate_job_card",
    "parse_expected_runtime_minutes",
    "compute_checkback_time",
    "compute_sha256",
    "build_checkout_commands",
    "build_docker_command",
    "build_receipt",
    "run_from_card",
    "main",
]


def _resolve_input_hashes(
    input_names: Iterable[str],
    search_dirs: Iterable[Path],
) -> dict[str, str]:
    resolved: dict[str, str] = {}
    dirs = [Path(d) for d in search_dirs]
    for name in input_names:
        found: Path | None = None
        for base in dirs:
            candidate = base / name
            if candidate.is_file():
                found = candidate
                break
        resolved[name] = compute_sha256(found) if found is not None else "missing"
    return resolved


def _check_free_disk_gb(path: Path, min_gb: float = MIN_FREE_DISK_GB) -> float:
    target = path if path.exists() else path.parent
    usage = shutil.disk_usage(target)
    free_gb = usage.free / (1024 ** 3)
    if free_gb < min_gb:
        raise RuntimeError(
            f"Insufficient free disk under {target}: {free_gb:.2f} GB < {min_gb:.1f} GB"
        )
    return free_gb


def _read_peak_memory_mb(output_dir: Path) -> float | None:
    peak_file = output_dir / ".peak_memory_bytes"
    if not peak_file.is_file():
        return None
    try:
        return int(peak_file.read_text(encoding="utf-8").strip()) / (1024 * 1024)
    except Exception:
        return None


def _ensure_clean_checkout(repo_url: str, src_dir: Path, commit: str) -> None:
    if not (src_dir / ".git").exists():
        src_dir.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", repo_url, str(src_dir)], check=True)
    for cmd in build_checkout_commands(repo_url=repo_url, src_dir=src_dir, commit=commit):
        subprocess.run(cmd, check=True)


def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _print_status(card: JobCard, compute_root: Path, receipt_dir: Path) -> int:
    pid_file = compute_root / "logs" / f"{card.job_id}.pid"
    log_path = compute_root / "logs" / f"{card.job_id}.log"
    receipt_path = receipt_dir / f"{card.job_id}.json"
    pid = int(pid_file.read_text(encoding="utf-8").strip()) if pid_file.is_file() else None
    running = _pid_alive(pid) if pid is not None else False
    status = {
        "job_id": card.job_id,
        "pid": pid,
        "running": running,
        "receipt_exists": receipt_path.is_file(),
        "log_path": str(log_path),
    }
    if receipt_path.is_file():
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        status["exit_code"] = receipt.get("exit_code")
        status["duration_seconds"] = receipt.get("duration_seconds")
        status["peak_rss_mb"] = receipt.get("peak_rss_mb")
    print(json.dumps(status, indent=2))
    if log_path.is_file():
        tail = log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-15:]
        print("--- log tail ---")
        print("\n".join(tail))
    return 0


def _launch_detached(args: argparse.Namespace, card: JobCard, compute_root: Path) -> int:
    log_dir = compute_root / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    pid_file = log_dir / f"{card.job_id}.pid"
    runner_log = log_dir / f"{card.job_id}.runner.log"

    child_cmd = [
        sys.executable,
        str(Path(__file__).resolve()),
        "--job-id",
        args.job_id,
        "--queue-file",
        str(Path(args.queue_file).resolve()),
        "--receipt-dir",
        str(Path(args.receipt_dir).resolve()),
        "--compute-root",
        str(compute_root),
        "--repo-url",
        args.repo_url,
        "--corpus-dir",
        args.corpus_dir,
        "--image",
        args.image,
        "--cpus",
        str(args.cpus),
        "--memory-mb",
        str(args.memory_mb),
        "--steward",
        args.steward,
        "--foreground",
    ]
    if args.notes:
        child_cmd.extend(["--notes", args.notes])
    if args.skip_checkout:
        child_cmd.append("--skip-checkout")
    if args.allow_unpinned:
        child_cmd.append("--allow-unpinned")

    with runner_log.open("a", encoding="utf-8") as rfh:
        proc = subprocess.Popen(
            child_cmd,
            stdin=subprocess.DEVNULL,
            stdout=rfh,
            stderr=subprocess.STDOUT,
            start_new_session=True,
            close_fds=True,
        )
    pid_file.write_text(f"{proc.pid}\n", encoding="utf-8")

    mins, checkback = compute_checkback_time(card.expected_runtime)
    payload = {
        "job_id": card.job_id,
        "pid": proc.pid,
        "detached": True,
        "expected_runtime": card.expected_runtime or "unspecified",
        "estimated_minutes": mins,
        "checkback_at": checkback.isoformat() if checkback else None,
        "log_path": str(log_dir / f"{card.job_id}.log"),
        "runner_log": str(runner_log),
        "receipt_path": str(Path(args.receipt_dir) / f"{card.job_id}.json"),
    }
    print(json.dumps(payload, indent=2))
    if checkback is not None:
        print(
            f"Detached with nohup semantics (PID {proc.pid}). "
            f"You may close this session and check back at {checkback.strftime('%Y-%m-%d %H:%M %Z')}."
        )
    else:
        print(f"Detached with nohup semantics (PID {proc.pid}). You may close this session.")
    return 0


def run_from_card(args: argparse.Namespace) -> int:
    queue_path = Path(args.queue_file)
    cards = parse_queue_cards(queue_path.read_text(encoding="utf-8"))
    if args.job_id not in cards:
        raise KeyError(f"Job ID {args.job_id!r} not found in {queue_path}")
    card = cards[args.job_id]
    validate_job_card(card, allow_unpinned=args.allow_unpinned)

    compute_root = Path(args.compute_root)
    receipt_dir = Path(args.receipt_dir)
    if args.status:
        return _print_status(card, compute_root, receipt_dir)

    src_dir = compute_root / "src"
    corpus_dir = Path(args.corpus_dir)
    output_dir = compute_root / "outputs" / card.job_id
    cache_dir = compute_root / "cache"
    log_path = compute_root / "logs" / f"{card.job_id}.log"

    docker_cmd = build_docker_command(
        job_id=card.job_id,
        command=card.command,
        needs_ollama=card.needs_ollama,
        src_dir=src_dir,
        corpus_dir=corpus_dir,
        output_dir=output_dir,
        cache_dir=cache_dir,
        cpus=args.cpus,
        memory_mb=args.memory_mb,
        image=args.image,
    )

    if args.dry_run:
        now = datetime.now(PKT)
        preview = build_receipt(
            job_id=card.job_id,
            requester=card.requester,
            steward=args.steward,
            commit=card.commit,
            command=card.command,
            input_hashes={name: "sha256:<dry-run>" for name in card.inputs},
            output_notes={name: "sha256:<dry-run>" for name in card.outputs},
            split=card.split_touched,
            started_at=now,
            finished_at=now,
            exit_code=0,
            peak_rss_mb=0.0,
            cpu_limit=args.cpus,
            memory_limit_mb=args.memory_mb,
            notes=args.notes or "dry-run preview",
        )
        print("Checkout commands:")
        for c in build_checkout_commands(repo_url=args.repo_url, src_dir=src_dir, commit=card.commit):
            print("  " + " ".join(c))
        print("Container command:")
        print("  " + " ".join(docker_cmd))
        print("Receipt preview:")
        print(json.dumps(preview, indent=2))
        return 0

    expected_mins, checkback = compute_checkback_time(card.expected_runtime)
    if (
        not args.detach
        and not args.foreground
        and (expected_mins is None or expected_mins > LONG_JOB_THRESHOLD_MINUTES)
    ):
        hint = (
            f" (expected {card.expected_runtime}; checkback ~{checkback.strftime('%H:%M PKT')})"
            if checkback
            else " (expected runtime >30 min or unspecified)"
        )
        print(
            f"Refusing foreground run for {card.job_id}{hint}. Pass --detach (nohup) so the job survives session closure.",
            file=sys.stderr,
        )
        return 2

    free_gb = _check_free_disk_gb(compute_root)
    if args.detach:
        return _launch_detached(args, card, compute_root)

    output_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    for sub in ("fastembed", "huggingface", "pip"):
        (cache_dir / sub).mkdir(parents=True, exist_ok=True)

    if not args.skip_checkout:
        _ensure_clean_checkout(args.repo_url, src_dir, card.commit)

    input_hashes = _resolve_input_hashes(
        card.inputs,
        [corpus_dir, corpus_dir / "raw", corpus_dir / "processed", corpus_dir / "evaluation"],
    )

    started_at = datetime.now(PKT)
    with log_path.open("w", encoding="utf-8") as log_fh:
        log_fh.write(f"# job_id={card.job_id} commit={card.commit} free_disk_gb={free_gb:.2f}\n")
        log_fh.write(f"# cmd={' '.join(docker_cmd)}\n")
        log_fh.flush()
        proc = subprocess.run(docker_cmd, stdout=log_fh, stderr=subprocess.STDOUT, check=False)
    finished_at = datetime.now(PKT)

    peak_mb = _read_peak_memory_mb(output_dir)
    out_notes: dict[str, str] = {}
    for out_name in card.outputs:
        out_path = output_dir / out_name
        if out_path.is_file():
            size_mb = out_path.stat().st_size / (1024 * 1024)
            out_notes[out_name] = (
                compute_sha256(out_path)
                if size_mb <= 5.0
                else f"stored on VM: {out_path} ({compute_sha256(out_path)})"
            )
        else:
            out_notes[out_name] = "missing"

    receipt = build_receipt(
        job_id=card.job_id,
        requester=card.requester,
        steward=args.steward,
        commit=card.commit,
        command=card.command,
        input_hashes=input_hashes,
        output_notes=out_notes,
        split=card.split_touched,
        started_at=started_at,
        finished_at=finished_at,
        exit_code=proc.returncode,
        peak_rss_mb=peak_mb,
        cpu_limit=args.cpus,
        memory_limit_mb=args.memory_mb,
        notes=args.notes or f"log: {log_path}",
    )

    receipt_dir.mkdir(parents=True, exist_ok=True)
    receipt_path = receipt_dir / f"{card.job_id}.json"
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote receipt: {receipt_path} (exit_code={proc.returncode}, peak_rss_mb={peak_mb})")
    return int(proc.returncode)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run a queued Halite compute job in a capped container")
    parser.add_argument("--job-id", required=True)
    parser.add_argument("--queue-file", default="docs/compute/QUEUE.md")
    parser.add_argument("--receipt-dir", default="docs/compute/receipts")
    parser.add_argument("--compute-root", default="/home/umar/halite-compute")
    parser.add_argument("--repo-url", default="/home/umar/halite")
    parser.add_argument("--corpus-dir", default="/home/umar/halite/corpus_data")
    parser.add_argument("--image", default="halite-api:latest")
    parser.add_argument("--cpus", type=float, default=DEFAULT_CPUS)
    parser.add_argument("--memory-mb", type=int, default=DEFAULT_MEMORY_MB)
    parser.add_argument("--steward", default="Umar")
    parser.add_argument("--notes", default="")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--detach", action="store_true", help="Launch detached with nohup semantics")
    parser.add_argument("--foreground", action="store_true", help="Allow blocking foreground run >30m")
    parser.add_argument("--status", action="store_true", help="Show PID/receipt/tail status for job")
    parser.add_argument("--skip-checkout", action="store_true")
    parser.add_argument("--allow-unpinned", action="store_true")
    args = parser.parse_args(argv)
    return run_from_card(args)


if __name__ == "__main__":
    raise SystemExit(main())
