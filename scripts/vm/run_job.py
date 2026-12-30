#!/usr/bin/env python3
"""VM Compute Steward runner: parse QUEUE.md job cards, run capped containers, write receipts."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path, PurePosixPath
from typing import Iterable

PKT = timezone(timedelta(hours=5))
DEFAULT_CPUS = 1.5
DEFAULT_MEMORY_MB = 2560
MIN_FREE_DISK_GB = 15.0
DEFAULT_NETWORK = "halite_halite_app"
_SHA_RE = re.compile(r"^[0-9a-f]{40}$")
_CARD_HEADER_RE = re.compile(r"^###\s+([A-Za-z0-9_.-]+)\s*$")
_KNOWN_KEYS = (
    "Requester",
    "Work package",
    "Purpose",
    "Commit to run",
    "Command",
    "Inputs",
    "Split touched",
    "Writes to staging",
    "Needs Ollama",
    "Expected peak RAM outside Ollama",
    "Expected runtime",
    "Checkpointing",
    "Success check",
    "Abort if",
    "Outputs",
    "Pre-registration",
    "Test unlock reason",
)
_KEY_PATTERN = re.compile(
    r"(?:^-\s*|\s{2,})(" + "|".join(re.escape(k) for k in _KNOWN_KEYS) + r"):\s*"
)


@dataclass(frozen=True)
class JobCard:
    job_id: str
    requester: str
    work_package: str
    purpose: str
    commit: str
    command: str
    inputs: list[str] = field(default_factory=list)
    split_touched: str = ""
    writes_to_staging: bool = False
    needs_ollama: bool = False
    expected_ram: str = ""
    expected_runtime: str = ""
    checkpointing: str = ""
    success_check: str = ""
    abort_if: str = ""
    outputs: list[str] = field(default_factory=list)
    pre_registration: str = ""
    test_unlock_reason: str = ""
    raw_fields: dict[str, str] = field(default_factory=dict)


def _parse_bool(raw: str) -> bool:
    return raw.strip().lower() in {"yes", "true", "1", "y"}


def _split_csv_items(raw: str) -> list[str]:
    text = (raw or "").strip()
    if not text or text.lower() in {"none", "n/a", "-"}:
        return []
    return [part.strip() for part in text.split(",") if part.strip()]


def parse_queue_cards(markdown_text: str) -> dict[str, JobCard]:
    """Parse ``### <job_id>`` sections from ``docs/compute/QUEUE.md``."""
    cards: dict[str, JobCard] = {}
    current_id: str | None = None
    current_lines: list[str] = []

    def flush() -> None:
        if current_id is None:
            return
        fields: dict[str, str] = {}
        for line in current_lines:
            stripped = line.strip()
            if not stripped.startswith("- "):
                continue
            matches = list(_KEY_PATTERN.finditer(stripped))
            for idx, m in enumerate(matches):
                key = m.group(1)
                start = m.end()
                end = matches[idx + 1].start() if idx + 1 < len(matches) else len(stripped)
                fields[key] = stripped[start:end].strip()

        cards[current_id] = JobCard(
            job_id=current_id,
            requester=fields.get("Requester", ""),
            work_package=fields.get("Work package", ""),
            purpose=fields.get("Purpose", ""),
            commit=fields.get("Commit to run", "").strip(),
            command=fields.get("Command", "").strip(),
            inputs=_split_csv_items(fields.get("Inputs", "")),
            split_touched=fields.get("Split touched", ""),
            writes_to_staging=_parse_bool(fields.get("Writes to staging", "no")),
            needs_ollama=_parse_bool(fields.get("Needs Ollama", "no")),
            expected_ram=fields.get("Expected peak RAM outside Ollama", ""),
            expected_runtime=fields.get("Expected runtime", ""),
            checkpointing=fields.get("Checkpointing", ""),
            success_check=fields.get("Success check", ""),
            abort_if=fields.get("Abort if", ""),
            outputs=_split_csv_items(fields.get("Outputs", "")),
            pre_registration=fields.get("Pre-registration", ""),
            test_unlock_reason=fields.get("Test unlock reason", ""),
            raw_fields=fields,
        )

    for raw_line in markdown_text.splitlines():
        header_match = _CARD_HEADER_RE.match(raw_line)
        if header_match:
            flush()
            current_id = header_match.group(1)
            current_lines = []
        elif current_id is not None:
            current_lines.append(raw_line)
    flush()
    return cards


def validate_job_card(card: JobCard, *, allow_unpinned: bool = False) -> None:
    """Validate required fields, commit pin, and 2025 split lock."""
    missing = [
        name
        for name, val in (
            ("Requester", card.requester),
            ("Commit to run", card.commit),
            ("Command", card.command),
            ("Split touched", card.split_touched),
            ("Success check", card.success_check),
            ("Abort if", card.abort_if),
        )
        if not val
    ]
    if missing:
        raise ValueError(f"Job {card.job_id} missing required fields: {', '.join(missing)}")

    if not allow_unpinned and not _SHA_RE.match(card.commit):
        raise ValueError(
            f"Job {card.job_id} must pin a 40-char commit SHA (got {card.commit!r})"
        )

    if card.writes_to_staging:
        raise ValueError(
            f"Job {card.job_id} sets 'Writes to staging: yes'; batch runner refuses staging writes."
        )

    split_low = card.split_touched.lower()
    touches_2025 = (
        ("2025" in split_low and "2025 locked" not in split_low and "no 2025" not in split_low)
        or "test" in re.findall(r"[a-z0-9]+", split_low)
    )
    if touches_2025 and not (card.pre_registration or card.test_unlock_reason):
        raise ValueError(
            f"Job {card.job_id} touches 2025/test split without Pre-registration or Test unlock reason."
        )


def compute_sha256(path: Path) -> str:
    """Return ``sha256:<hex>`` for ``path`` using bounded 1 MiB streaming reads."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(1024 * 1024):
            digest.update(chunk)
    return f"sha256:{digest.hexdigest()}"


def build_checkout_commands(
    *,
    repo_url: Path | str,
    src_dir: Path | str,
    commit: str,
) -> list[list[str]]:
    """Return git commands for an isolated detached checkout under ``src_dir``."""
    repo_str = str(repo_url)
    src_posix = PurePosixPath(str(src_dir).replace("\\", "/")).as_posix()
    return [
        ["git", "-C", src_posix, "fetch", "--all", "--tags"],
        ["git", "-C", src_posix, "checkout", "--detach", commit],
        ["git", "-C", src_posix, "clean", "-fd"],
    ]


def build_docker_command(
    *,
    job_id: str,
    command: str,
    needs_ollama: bool,
    src_dir: Path,
    corpus_dir: Path,
    output_dir: Path,
    cache_dir: Path,
    cpus: float = DEFAULT_CPUS,
    memory_mb: int = DEFAULT_MEMORY_MB,
    image: str = "halite-api:latest",
    ollama_network: str = DEFAULT_NETWORK,
) -> list[str]:
    """Construct the capped throw-away ``docker run`` command."""
    src_p = PurePosixPath(str(src_dir).replace("\\", "/")).as_posix()
    corpus_p = PurePosixPath(str(corpus_dir).replace("\\", "/")).as_posix()
    out_p = PurePosixPath(str(output_dir).replace("\\", "/")).as_posix()
    cache_p = PurePosixPath(str(cache_dir).replace("\\", "/")).as_posix()

    inner_script = (
        f"set -e; "
        f"export PYTHONPATH=/app/backend; "
        f"export FASTEMBED_CACHE_PATH=/cache/fastembed; "
        f"export HF_HOME=/cache/huggingface; "
        f"export PIP_CACHE_DIR=/cache/pip; "
        f"export OLLAMA_BASE_URL=http://halite-ollama:11434/v1; "
        f"cd /app/backend; "
        f"set +e; ({command}); rc=$?; set -e; "
        f"if [ -f /sys/fs/cgroup/memory.peak ]; then "
        f"  cp /sys/fs/cgroup/memory.peak /outputs/.peak_memory_bytes; "
        f"elif [ -f /sys/fs/cgroup/memory/memory.max_usage_in_bytes ]; then "
        f"  cp /sys/fs/cgroup/memory/memory.max_usage_in_bytes /outputs/.peak_memory_bytes; "
        f"fi; "
        f"exit $rc"
    )

    cmd = [
        "docker",
        "run",
        "--rm",
        "--name",
        f"halite-job-{re.sub(r'[^a-zA-Z0-9_.-]', '-', job_id)[:48]}",
        "--user",
        "0:0",
        "--cpus",
        str(cpus),
        "--memory",
        f"{int(memory_mb)}m",
        "-e",
        "PYTHONUNBUFFERED=1",
        "-v",
        f"{src_p}:/app:ro",
        "-v",
        f"{corpus_p}:/app/data:ro",
        "-v",
        f"{out_p}:/outputs:rw",
        "-v",
        f"{cache_p}:/cache:rw",
    ]
    if needs_ollama:
        cmd.extend(["--network", ollama_network])
    cmd.extend([image, "sh", "-c", inner_script])
    return cmd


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
        if found is not None:
            resolved[name] = compute_sha256(found)
        else:
            resolved[name] = "missing"
    return resolved


def build_receipt(
    *,
    job_id: str,
    requester: str,
    steward: str,
    commit: str,
    command: str,
    input_paths: Iterable[Path] = (),
    input_hashes: dict[str, str] | None = None,
    output_paths: Iterable[Path] = (),
    output_notes: dict[str, str] | None = None,
    split: str,
    started_at: datetime,
    finished_at: datetime,
    exit_code: int,
    peak_rss_mb: float | None,
    cpu_limit: float,
    memory_limit_mb: int,
    notes: str = "",
) -> dict:
    """Build the receipt dictionary matching ``COMPUTE_RUNBOOK.md`` section 4."""
    if started_at.tzinfo is None or finished_at.tzinfo is None:
        raise ValueError("started_at and finished_at must be timezone-aware")

    inputs_map = dict(input_hashes or {})
    for p in input_paths:
        path = Path(p)
        inputs_map[path.name] = compute_sha256(path) if path.is_file() else "missing"

    outputs_map = dict(output_notes or {})
    for p in output_paths:
        path = Path(p)
        outputs_map[path.name] = compute_sha256(path) if path.is_file() else "missing"

    return {
        "job_id": job_id,
        "requester": requester,
        "steward": steward,
        "commit": commit,
        "command": command,
        "inputs": inputs_map,
        "split": split,
        "started_at": started_at.isoformat(),
        "finished_at": finished_at.isoformat(),
        "duration_seconds": round((finished_at - started_at).total_seconds(), 2),
        "exit_code": int(exit_code),
        "peak_rss_mb": round(float(peak_rss_mb), 2) if peak_rss_mb is not None else None,
        "cpu_limit": float(cpu_limit),
        "memory_limit_mb": int(memory_limit_mb),
        "outputs": outputs_map,
        "notes": notes,
    }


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
        raw_bytes = int(peak_file.read_text(encoding="utf-8").strip())
        return raw_bytes / (1024 * 1024)
    except Exception:
        return None


def _ensure_clean_checkout(repo_url: str, src_dir: Path, commit: str) -> None:
    if not (src_dir / ".git").exists():
        src_dir.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", repo_url, str(src_dir)], check=True)
    for cmd in build_checkout_commands(repo_url=repo_url, src_dir=src_dir, commit=commit):
        subprocess.run(cmd, check=True)


def run_from_card(args: argparse.Namespace) -> int:
    queue_path = Path(args.queue_file)
    cards = parse_queue_cards(queue_path.read_text(encoding="utf-8"))
    if args.job_id not in cards:
        raise KeyError(f"Job ID {args.job_id!r} not found in {queue_path}")
    card = cards[args.job_id]
    validate_job_card(card, allow_unpinned=args.allow_unpinned)

    compute_root = Path(args.compute_root)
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

    free_gb = _check_free_disk_gb(compute_root)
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
            if size_mb <= 5.0:
                out_notes[out_name] = compute_sha256(out_path)
            else:
                out_notes[out_name] = f"stored on VM: {out_path} ({compute_sha256(out_path)})"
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

    receipt_dir = Path(args.receipt_dir)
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
    parser.add_argument("--skip-checkout", action="store_true")
    parser.add_argument("--allow-unpinned", action="store_true")
    args = parser.parse_args(argv)
    return run_from_card(args)


if __name__ == "__main__":
    raise SystemExit(main())
