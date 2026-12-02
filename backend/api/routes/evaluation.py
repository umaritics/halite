"""Evaluation Lab API — serves committed Suite B / RQ3 / latency artifacts and case replay."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from api.deps import get_graph_repo

router = APIRouter(prefix="/evaluation", tags=["evaluation"])

_BACKEND_ROOT = Path(__file__).resolve().parents[2]
_REPO_ROOT = Path(__file__).resolve().parents[3]

# Prefer packaged docs/mid1/logs (committed), then backend data/evaluation.
_CANDIDATE_DIRS = (
    _REPO_ROOT / "docs" / "mid1" / "logs",
    _BACKEND_ROOT / "data" / "evaluation",
)

_PAIR_PATHS = (
    _BACKEND_ROOT / "data" / "processed" / "correction_pairs.csv",
    _BACKEND_ROOT / "data" / "evaluation" / "correction_pairs.csv",
    _BACKEND_ROOT / "data" / "processed" / "ground_truth_pairs.csv",
)

_POC_CORPUS_PATH = _BACKEND_ROOT / "data" / "processed" / "sdr_poc_corpus.csv"

_RANKER_LABELS = {
    "b0": "B0 · Mid heuristic (frozen)",
    "b1": "B1 · Mid fixed (D1–D3)",
    "b2": "B2 · BM25 lexical",
    "b3": "B3 · Dense embeddings",
    "b4": "B4 · Graph scope only",
    "b5": "B5 · Hybrid RRF (B2+B3)",
    "b5_triple": "B5 · Hybrid RRF (B2+B3+B4)",
    "b6": "B6 · Fitted hybrid (2024 fit)",
}


def _result_dirs() -> list[Path]:
    return [p for p in _CANDIDATE_DIRS if p.is_dir()]


def _list_run_files() -> list[Path]:
    files: list[Path] = []
    for folder in _result_dirs():
        files.extend(sorted(folder.glob("suite_b_*.json"), reverse=True))
        files.extend(sorted(folder.glob("rq3_*.json"), reverse=True))
        files.extend(sorted(folder.glob("b6_weights*.json"), reverse=True))
        files.extend(sorted(folder.glob("latency_*.json"), reverse=True))
    # de-dupe by name, prefer first root (docs)
    seen: set[str] = set()
    out: list[Path] = []
    for path in files:
        if path.name in seen:
            continue
        seen.add(path.name)
        out.append(path)
    return out


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _resolve_pairs_path() -> Path | None:
    for path in _PAIR_PATHS:
        if path.is_file():
            return path
    return None


def _split_year_label(split: str | None) -> int | None:
    return {"train": 2023, "tune": 2024, "test": 2025}.get(str(split or "").lower())


def _canonical_suite_b_test() -> list[dict[str, Any]]:
    """Assemble committed 2025 Suite B runs without inventing numbers."""
    files = {p.name: p for p in _list_run_files()}
    by_key: dict[str, dict[str, Any]] = {}

    def _add_from(filename: str, *, variant_override: str | None = None) -> None:
        path = files.get(filename)
        if not path:
            return
        data = _read_json(path)
        if not data:
            return
        for run in data.get("runs") or []:
            ranker = str(run.get("ranker") or "").lower()
            if not ranker:
                continue
            key = variant_override if (variant_override and ranker == "b5") else ranker
            by_key[key] = {
                **run,
                "method_key": key,
                "label": _RANKER_LABELS.get(key, key.upper()),
                "split_year": _split_year_label(run.get("split")) or 2025,
                "source_file": path.name,
                "generated_at": data.get("generated_at") or run.get("generated_at"),
            }

    # Older -> newer canonical artifacts so each method reflects its latest committed 2025 run.
    _add_from("suite_b_test_2025.json")
    _add_from("suite_b_test_2025_with_b2.json")
    _add_from("suite_b_test_2025_all_rankers.json")
    _add_from("suite_b_test_2025_b4.json")
    _add_from("suite_b_test_2025_b5_triple.json", variant_override="b5_triple")
    _add_from("suite_b_test_2025_b6.json")

    order = ("b0", "b1", "b2", "b3", "b4", "b5", "b5_triple", "b6")
    return [by_key[k] for k in order if k in by_key]


def _canonical_suite_b_tune() -> list[dict[str, Any]]:
    files = {p.name: p for p in _list_run_files()}
    path = files.get("suite_b_tune_2024_all.json") or files.get("suite_b_tune_2024_b5.json")
    if not path:
        return []
    data = _read_json(path)
    if not data:
        return []
    out = []
    for run in data.get("runs") or []:
        ranker = str(run.get("ranker") or "").lower()
        out.append(
            {
                **run,
                "method_key": ranker,
                "label": _RANKER_LABELS.get(ranker, ranker.upper()),
                "split_year": _split_year_label(run.get("split")) or 2024,
                "source_file": path.name,
                "generated_at": data.get("generated_at") or run.get("generated_at"),
            }
        )
    return out


def _collect_flat_runs(suite: str | None = None, split: str | None = None) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for path in _list_run_files():
        data = _read_json(path)
        if not data:
            continue
        runs = data.get("runs") or ([data] if data.get("suite") else [])
        for run in runs:
            run_suite = str(run.get("suite") or data.get("suite") or "")
            run_split = str(run.get("split") or (data.get("config") or {}).get("split") or "")
            if suite and run_suite.lower() != suite.lower() and suite.lower() not in path.name.lower():
                continue
            if split and run_split != split:
                continue
            items.append(
                {
                    "id": path.stem,
                    "path": path.name,
                    "suite": run_suite,
                    "ranker": run.get("ranker"),
                    "split": run_split,
                    "split_year": _split_year_label(run_split),
                    "pairs_evaluated": run.get("pairs_evaluated"),
                    "pairs_skipped": run.get("pairs_skipped"),
                    "top1_accuracy": run.get("top1_accuracy"),
                    "top3_accuracy": run.get("top3_accuracy"),
                    "top5_accuracy": run.get("top5_accuracy"),
                    "top1_ci_95": run.get("top1_ci_95"),
                    "embedding_model": run.get("embedding_model"),
                    "weights": run.get("weights"),
                    "unaware": run.get("unaware"),
                    "aware": run.get("aware"),
                    "lambda_aware": run.get("lambda_aware"),
                    "generated_at": data.get("generated_at") or run.get("generated_at"),
                }
            )
    items.sort(key=lambda r: r.get("generated_at") or "", reverse=True)
    return items


@router.get("/summary")
def summary():
    files = _list_run_files()
    test_runs = _canonical_suite_b_test()
    stats = []
    if test_runs:
        best = max(test_runs, key=lambda r: float(r.get("top1_accuracy") or 0.0))
        top1 = best.get("top1_accuracy")
        top5 = best.get("top5_accuracy")
        pairs_n = best.get("pairs_evaluated")
        if top1 is not None:
            stats.append(
                {
                    "label": "Best 2025 Top-1",
                    "value": f"{top1 * 100:.1f}%",
                    "hint": f"{best.get('label', best.get('ranker'))} · n={pairs_n}",
                }
            )
        if top5 is not None:
            stats.append(
                {
                    "label": "Best 2025 Top-5",
                    "value": f"{top5 * 100:.1f}%",
                    "hint": f"{best.get('source_file', 'committed')} · 2025 test",
                }
            )
        stats.append(
            {
                "label": "Committed artifacts",
                "value": len(files),
                "hint": "Suite B, RQ3, B6 weights, latency",
            }
        )
    return {
        "title": "Retrieval evaluation",
        "link": "/app/evaluation",
        "committed_runs": len(files),
        "stats": stats,
    }


@router.get("/runs")
def list_runs(suite: str | None = None, split: str | None = None):
    items = _collect_flat_runs(suite=suite, split=split)
    return {"runs": items, "count": len(items)}


@router.get("/overview")
def evaluation_overview():
    """Consolidated read-only research artifacts for the Evaluation Lab."""
    files = {p.name: p for p in _list_run_files()}

    def _named(name: str) -> dict[str, Any] | None:
        path = files.get(name)
        if not path:
            return None
        data = _read_json(path)
        if not data:
            return None
        return {**data, "source_file": path.name}

    suite_b_test = _canonical_suite_b_test()
    suite_b_tune = _canonical_suite_b_tune()
    runs = _collect_flat_runs()

    return {
        "suite_b_test": suite_b_test,
        "suite_b_tune": suite_b_tune,
        "rq3": {
            "test": _named("rq3_test_2025.json"),
            "tune": _named("rq3_tune_2024.json"),
        },
        "b6_weights": _named("b6_weights_2024.json"),
        "latency": _named("latency_mid_heuristic.json"),
        "artifacts": [
            {"id": p.stem, "path": p.name}
            for p in files.values()
        ],
        "runs": runs,
        "pairs_available": _resolve_pairs_path() is not None,
    }


@router.get("/runs/{run_id}")
def get_run(run_id: str):
    for path in _list_run_files():
        if path.stem == run_id or path.name == run_id:
            data = _read_json(path)
            if data is not None:
                return data
    raise HTTPException(404, f"Unknown evaluation run id={run_id}")


@router.get("/pairs")
def list_pairs(
    split: str | None = Query(default="test"),
    limit: int = Query(default=40, ge=1, le=200),
):
    """List correction pairs available for case replay."""
    pairs_path = _resolve_pairs_path()
    if pairs_path is None:
        return {"available": False, "source": None, "total": 0, "pairs": []}

    import pandas as pd

    df = pd.read_csv(pairs_path, dtype=str).fillna("")
    if split and split != "all" and "source_year" in df.columns:
        year = _split_year_label(split)
        if year is not None:
            df = df[df["source_year"] == str(year)]

    # Prioritise pairs where the part changed between two named parts (best for demonstrating replay).
    if "superseded_part" in df.columns and "superseding_part" in df.columns:
        changed = (
            df["superseded_part"].str.strip().str.upper()
            != df["superseding_part"].str.strip().str.upper()
        )
        non_unknown = ~df["superseding_part"].str.strip().str.upper().isin(["", "UNKNOWN", "NONE"])
        df = df.assign(_prio=(changed & non_unknown).astype(int)).sort_values(
            "_prio", ascending=False
        )

    total = len(df)
    items = []
    for _, row in df.head(limit).iterrows():
        items.append(
            {
                "pair_id": row.get("superseded_record_id", ""),
                "superseded_record_id": row.get("superseded_record_id", ""),
                "superseding_record_id": row.get("superseding_record_id", ""),
                "tail_number": row.get("tail_number", ""),
                "superseded_part": row.get("superseded_part", ""),
                "superseding_part": row.get("superseding_part", ""),
                "source_year": row.get("source_year", ""),
                "submission_date": row.get("submission_date", ""),
            }
        )
    return {
        "available": True,
        "source": pairs_path.name,
        "total": total,
        "pairs": items,
    }


def _find_record_details(record_id: str, poc_df, graph_repo) -> dict[str, Any] | None:
    if not record_id:
        return None
    if poc_df is not None:
        hit = poc_df[poc_df["OperatorControlNumber"] == record_id]
        if not hit.empty:
            row = hit.iloc[0]
            return {
                "record_id": record_id,
                "tail_number": row.get("RegistryNNumber", ""),
                "occurred_at": row.get("DifficultyDate", ""),
                "submitted_at": row.get("SubmissionDate", ""),
                "part_name": row.get("PartName", ""),
                "jasc_code": row.get("JASCCode", ""),
                "text": row.get("Discrepancy", ""),
                "source": "sdr_poc_corpus",
            }
    if graph_repo is not None and hasattr(graph_repo, "get_service_records_by_ids"):
        recs = graph_repo.get_service_records_by_ids([record_id])
        if recs:
            rec = recs[0]
            return {
                "record_id": record_id,
                "tail_number": rec.get("asset_key", ""),
                "occurred_at": rec.get("occurred_at", ""),
                "submitted_at": rec.get("submitted_at", ""),
                "part_name": rec.get("part_name", ""),
                "jasc_code": rec.get("jasc_code", ""),
                "text": rec.get("text", ""),
                "source": "graph",
            }
    return None


@router.get("/replay/{pair_id}")
def replay_pair(
    pair_id: str,
    methods: str = "b1,b2,b5",
    graph_repo=Depends(get_graph_repo),
):
    """Return original/correction narratives and before/after ranking for a pair id."""
    pairs_path = _resolve_pairs_path()
    if pairs_path is None:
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

    poc_df = None
    if _POC_CORPUS_PATH.is_file():
        poc_df = pd.read_csv(_POC_CORPUS_PATH, dtype=str).fillna("")

    old_id = pair.get("superseded_record_id", "")
    new_id = pair.get("superseding_record_id", "")
    original_record = _find_record_details(old_id, poc_df, graph_repo)
    correcting_record = _find_record_details(new_id, poc_df, graph_repo)

    target_part = (
        pair.get("superseding_part")
        or (correcting_record or {}).get("part_name")
        or ""
    ).strip().upper()
    old_part = (
        pair.get("superseded_part")
        or (original_record or {}).get("part_name")
        or ""
    ).strip().upper()

    comparisons: list[dict[str, Any]] = []
    note = "Full method replay needs the offline SDR corpus on the API host."

    if poc_df is not None and original_record and correcting_record:
        from evaluation.corpus import _normalise_part, _parse_submission
        from evaluation.bm25 import BM25Index
        from services.diagnostic_retrieval import RANK_SUPERSEDED_PENALTY

        work = poc_df.copy()
        work["_submitted_dt"] = work["SubmissionDate"].map(_parse_submission)
        work = work[work["_submitted_dt"].notna()].sort_values("_submitted_dt")
        q_dt = _parse_submission(correcting_record.get("submitted_at", ""))
        if q_dt is not None:
            visible = work[work["_submitted_dt"] <= q_dt]
        else:
            visible = work

        query_text = original_record.get("text", "")
        docs = [f"{r.get('PartName', '')} {r.get('Discrepancy', '')}" for _, r in visible.iterrows()]
        bm25_scores = BM25Index(docs).score(query_text) if docs else []

        def _score_with_penalty(lambda_penalty: float) -> list[dict[str, Any]]:
            buckets: dict[str, dict[str, Any]] = {}
            for idx, (_, rec) in enumerate(visible.iterrows()):
                part = _normalise_part(rec.get("PartName", ""))
                if not part:
                    continue
                rid = str(rec["OperatorControlNumber"])
                base = float(bm25_scores[idx]) if idx < len(bm25_scores) else 0.0
                if base <= 0:
                    continue
                weight = base * (lambda_penalty if rid == old_id else 1.0)
                bucket = buckets.setdefault(
                    part,
                    {"part_name": part, "score": 0.0, "evidence_count": 0, "is_target": part == target_part},
                )
                bucket["score"] += weight
                bucket["evidence_count"] += 1
            ranked = sorted(buckets.values(), key=lambda x: (-x["score"], -x["evidence_count"], x["part_name"]))
            for rank_i, item in enumerate(ranked[:5], start=1):
                item["rank"] = rank_i
                item["score"] = round(item["score"], 4)
            return ranked[:5]

        comparisons = [
            {
                "id": "unaware",
                "label": "Correction-unaware (λ = 1.0)",
                "lambda": 1.0,
                "top5": _score_with_penalty(1.0),
            },
            {
                "id": "aware",
                "label": f"Correction-aware (λ = {RANK_SUPERSEDED_PENALTY})",
                "lambda": RANK_SUPERSEDED_PENALTY,
                "top5": _score_with_penalty(RANK_SUPERSEDED_PENALTY),
            },
        ]
        note = "Computed on the committed 2025 SDR POC slice with BM25 + correction demotion."

    return {
        "pair": pair,
        "original": original_record,
        "correction": correcting_record,
        "old_part": old_part,
        "target_part": target_part,
        "comparisons": comparisons,
        "methods_requested": [m.strip() for m in methods.split(",") if m.strip()],
        "note": note,
    }
