"""Evaluation Lab API — serves committed Suite B / RQ artifacts (no live retuning)."""
from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/evaluation", tags=["evaluation"])

# Prefer packaged docs/mid1/logs (committed), then backend data/evaluation.
_CANDIDATE_DIRS = (
    Path(__file__).resolve().parents[3] / "docs" / "mid1" / "logs",
    Path(__file__).resolve().parents[2] / "data" / "evaluation",
)


def _result_dirs() -> list[Path]:
    return [p for p in _CANDIDATE_DIRS if p.is_dir()]


def _list_run_files() -> list[Path]:
    files: list[Path] = []
    for folder in _result_dirs():
        files.extend(sorted(folder.glob("suite_b_*.json"), reverse=True))
        files.extend(sorted(folder.glob("rq3_*.json"), reverse=True))
        files.extend(sorted(folder.glob("b6_weights*.json"), reverse=True))
    # de-dupe by name, prefer first root (docs)
    seen: set[str] = set()
    out: list[Path] = []
    for path in files:
        if path.name in seen:
            continue
        seen.add(path.name)
        out.append(path)
    return out


@router.get("/summary")
def summary():
    runs = _list_run_files()
    return {
        "title": "Retrieval evaluation",
        "link": "/app/evaluation",
        "committed_runs": len(runs),
        "stats": [],
    }


@router.get("/runs")
def list_runs(suite: str | None = None, split: str | None = None):
    items = []
    for path in _list_run_files():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        runs = data.get("runs") or ([data] if data.get("suite") else [])
        for run in runs:
            if suite and str(run.get("suite") or data.get("suite") or "").lower() != suite.lower():
                # also allow filename filter
                if suite.lower() not in path.name.lower():
                    continue
            if split and str(run.get("split") or data.get("config", {}).get("split") or "") != split:
                continue
            items.append(
                {
                    "id": path.stem,
                    "path": path.name,
                    "suite": run.get("suite") or data.get("suite"),
                    "ranker": run.get("ranker"),
                    "split": run.get("split") or (data.get("config") or {}).get("split"),
                    "pairs_evaluated": run.get("pairs_evaluated"),
                    "top1_accuracy": run.get("top1_accuracy"),
                    "top3_accuracy": run.get("top3_accuracy"),
                    "top5_accuracy": run.get("top5_accuracy"),
                    "top1_ci_95": run.get("top1_ci_95"),
                    "generated_at": data.get("generated_at") or run.get("generated_at"),
                }
            )
    items.sort(key=lambda r: r.get("generated_at") or "", reverse=True)
    return {"runs": items, "count": len(items)}


@router.get("/runs/{run_id}")
def get_run(run_id: str):
    for path in _list_run_files():
        if path.stem == run_id or path.name == run_id:
            return json.loads(path.read_text(encoding="utf-8"))
    raise HTTPException(404, f"Unknown evaluation run id={run_id}")


@router.get("/replay/{pair_id}")
def replay_pair(pair_id: str, methods: str = "b1,b2,b5"):
    """Return original/correction narratives for a pair id; rankings if corpus present."""
    pairs_path = Path(__file__).resolve().parents[2] / "data" / "processed" / "correction_pairs.csv"
    # Also try VM-style mount under data/
    if not pairs_path.is_file():
        raise HTTPException(
            503,
            "correction_pairs.csv not packaged in this image; use Evaluation Lab committed metrics.",
        )
    import pandas as pd

    df = pd.read_csv(pairs_path, dtype=str).fillna("")
    row = df[
        (df["superseded_record_id"] == pair_id) | (df["superseding_record_id"] == pair_id)
    ]
    if row.empty:
        raise HTTPException(404, f"No correction pair for id={pair_id}")
    pair = row.iloc[0].to_dict()
    return {
        "pair": pair,
        "methods_requested": [m.strip() for m in methods.split(",") if m.strip()],
        "note": "Full method replay needs the offline SDR corpus on the API host.",
    }
