"""Pure helpers for VM compute job cards, runtime parsing, container commands, and receipts."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path, PurePosixPath
from typing import Iterable

PKT = timezone(timedelta(hours=5))
DEFAULT_CPUS = 1.5
DEFAULT_MEMORY_MB = 2560
MIN_FREE_DISK_GB = 15.0
DEFAULT_NETWORK = "halite_halite_app"
LONG_JOB_THRESHOLD_MINUTES = 30.0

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
_HM_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:h|hr|hrs|hour|hours)\b", re.IGNORECASE)
_MIN_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:m|min|mins|minute|minutes)\b", re.IGNORECASE)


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


def parse_expected_runtime_minutes(raw: str) -> float | None:
    """Parse ``Expected runtime`` into conservative upper-bound minutes.

    Examples: ``"~3.5 h"`` -> 210.0, ``"15 to 45 min"`` -> 45.0, ``"1 h 30 min"`` -> 90.0.
    """
    text = (raw or "").strip()
    if not text:
        return None
    # Split ranges like "15 to 45 min" or "1-2 h" and evaluate the upper bound.
    range_parts = re.split(r"\bto\b|–|—|-", text, flags=re.IGNORECASE)
    if len(range_parts) >= 2:
        tail = range_parts[-1].strip()
        tail_mins = parse_expected_runtime_minutes(tail)
        if tail_mins is not None:
            return tail_mins

    hours = [float(m.group(1)) for m in _HM_RE.finditer(text)]
    mins = [float(m.group(1)) for m in _MIN_RE.finditer(text)]
    if not hours and not mins:
        return None
    return round(sum(hours) * 60.0 + sum(mins), 2)


def compute_checkback_time(
    expected_runtime: str,
    *,
    now: datetime | None = None,
) -> tuple[float | None, datetime | None]:
    """Return ``(minutes, checkback_dt_pkt)`` for an expected runtime string."""
    mins = parse_expected_runtime_minutes(expected_runtime)
    if mins is None:
        return None, None
    base = now if now is not None else datetime.now(PKT)
    if base.tzinfo is None:
        base = base.replace(tzinfo=PKT)
    return mins, base + timedelta(minutes=mins)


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
    _ = repo_url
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
        f"export PYTHONPATH=/src/backend; "
        f"export FASTEMBED_CACHE_PATH=/cache/fastembed; "
        f"export HF_HOME=/cache/huggingface; "
        f"export PIP_CACHE_DIR=/cache/pip; "
        f"export OLLAMA_BASE_URL=http://halite-ollama:11434/v1; "
        f"cd /src/backend; "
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
        f"{src_p}:/src:ro",
        "-v",
        f"{corpus_p}:/data:ro",
        "-v",
        f"{out_p}:/outputs:rw",
        "-v",
        f"{cache_p}:/cache:rw",
    ]
    if needs_ollama:
        cmd.extend(["--network", ollama_network])
    cmd.extend([image, "sh", "-c", inner_script])
    return cmd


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
