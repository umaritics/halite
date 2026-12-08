"""Evaluation Lab API — serves committed Suite B / RQ3 / latency artifacts and case replay."""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from api.deps import get_graph_repo

router = APIRouter(prefix="/evaluation", tags=["evaluation"])

_BACKEND_ROOT = Path(__file__).resolve().parents[2]
_REPO_ROOT = Path(__file__).resolve().parents[3]

# Prefer packaged docs/mid1/logs & retrieval_v2 (committed), then packaged backend artifacts, then data/evaluation.
_CANDIDATE_DIRS = (
    _REPO_ROOT / "docs" / "mid1" / "logs",
    _REPO_ROOT / "docs" / "work" / "umar" / "retrieval_v2",
    _BACKEND_ROOT / "evaluation" / "artifacts",
    _BACKEND_ROOT / "data" / "evaluation",
)

_CSV_CACHE_LOCK = threading.Lock()
_CSV_CACHE: dict[tuple[str, int, int], Any] = {}
_BM25_CACHE_LOCK = threading.Lock()
_BM25_CACHE: dict[tuple[str, int, str], Any] = {}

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
    "b7_lite": "B7-lite · Retrieval v2 (abbrev + BM25)",
    "b7_full": "B7 · Retrieval v2 (+ reranker)",
    "b7": "B7 · Retrieval v2 (hybrid_v2)",
}


def _result_dirs() -> list[Path]:
    return [p for p in _CANDIDATE_DIRS if p.is_dir()]


def _list_run_files() -> list[Path]:
    files: list[Path] = []
    for folder in _result_dirs():
        files.extend(sorted(folder.glob("suite_b_*.json"), reverse=True))
        files.extend(sorted(folder.glob("b7_*.json"), reverse=True))
        files.extend(sorted(folder.glob("live_smoke.json"), reverse=True))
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

    def _add_from(filename: str, *, variant_override: str | None = None, by_label: bool = False) -> None:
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
            label_key = str(run.get("label") or "").lower()
            if by_label and label_key in {"b7_lite", "b7_full"}:
                key = label_key
            elif by_label:
                # Skip duplicate b2 reference row in b7_test_2025.json so suite_b_test_2025_with_b2 remains canonical.
                continue
            else:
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
    _add_from("b7_test_2025.json", by_label=True)

    order = ("b0", "b1", "b2", "b3", "b4", "b5", "b5_triple", "b6", "b7_lite", "b7_full")
    return [by_key[k] for k in order if k in by_key]


def _canonical_suite_b_tune() -> list[dict[str, Any]]:
    files = {p.name: p for p in _list_run_files()}
    path = files.get("suite_b_tune_2024_all.json") or files.get("suite_b_tune_2024_b5.json")
    out = []
    if path:
        data = _read_json(path)
        if data:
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
    b7_tune_path = files.get("b7_tune_2024.json")
    if b7_tune_path:
        b7_data = _read_json(b7_tune_path)
        if b7_data:
            for field, mkey in (("b7_lite_best", "b7_lite"), ("b7_best", "b7_full")):
                best = b7_data.get(field)
                if isinstance(best, dict) and best.get("top1_accuracy") is not None:
                    out.append(
                        {
                            "suite": "B",
                            "ranker": "b7",
                            "split": "tune",
                            "pairs_evaluated": best.get("n"),
                            "pairs_skipped": 0,
                            "top1_accuracy": best.get("top1_accuracy"),
                            "top3_accuracy": best.get("top3_accuracy"),
                            "top5_accuracy": best.get("top5_accuracy"),
                            "top1_ci_95": best.get("top1_ci_95"),
                            "canonical_top1_accuracy": best.get("canonical_top1_accuracy"),
                            "canonical_top3_accuracy": best.get("canonical_top3_accuracy"),
                            "canonical_top5_accuracy": best.get("canonical_top5_accuracy"),
                            "method_key": mkey,
                            "label": _RANKER_LABELS.get(mkey, mkey.upper()),
                            "split_year": 2024,
                            "source_file": b7_tune_path.name,
                            "generated_at": b7_data.get("generated_at"),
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


def sync_evaluation_runs_to_db(rel_store) -> int:
    """Persist committed suite runs idempotently into PostgreSQL/SQLite evaluation_runs."""
    if rel_store is None or not getattr(rel_store, "is_available", False):
        return 0
    from db.models.evaluation import EvaluationRun

    items = _collect_flat_runs()
    if not items:
        return 0
    inserted = 0
    with rel_store.session_scope() as session:
        existing = {
            (row.suite, row.ranker, row.split, row.generated_at)
            for row in session.query(
                EvaluationRun.suite,
                EvaluationRun.ranker,
                EvaluationRun.split,
                EvaluationRun.generated_at,
            ).all()
        }
        for item in items:
            ranker = str(item.get("ranker") or item.get("id") or "")
            suite = str(item.get("suite") or "")
            split = str(item.get("split") or "")
            gen_at = str(item.get("generated_at") or "")
            key = (suite, ranker, split, gen_at)
            if not ranker or key in existing:
                continue
            ci = item.get("top1_ci_95") or []
            session.add(
                EvaluationRun(
                    suite=suite or "B",
                    ranker=ranker,
                    split=split or "test",
                    pairs_evaluated=int(item.get("pairs_evaluated") or 0),
                    pairs_skipped=int(item.get("pairs_skipped") or 0),
                    top1_accuracy=item.get("top1_accuracy"),
                    top3_accuracy=item.get("top3_accuracy"),
                    top5_accuracy=item.get("top5_accuracy"),
                    top1_ci_low=float(ci[0]) if len(ci) == 2 else None,
                    top1_ci_high=float(ci[1]) if len(ci) == 2 else None,
                    metrics_json=json.dumps({k: v for k, v in item.items() if v is not None}),
                    generated_at=gen_at,
                )
            )
            existing.add(key)
            inserted += 1
    return inserted


@router.get("/runs")
def list_runs(request: Request, suite: str | None = None, split: str | None = None):
    rel_store = getattr(request.app.state, "rel_store", None)
    try:
        sync_evaluation_runs_to_db(rel_store)
    except Exception:
        pass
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
        "live_smoke": _named("live_smoke.json"),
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


def _load_csv_cached(path: Path):
    import pandas as pd

    st = path.stat()
    key = (str(path), st.st_mtime_ns, st.st_size)
    with _CSV_CACHE_LOCK:
        cached = _CSV_CACHE.get(key)
        if cached is not None:
            return cached.copy()
    df = pd.read_csv(path, dtype=str).fillna("")
    with _CSV_CACHE_LOCK:
        _CSV_CACHE[key] = df
    return df.copy()


def _get_bm25_cached(cache_tag: str, docs: list[str]):
    from evaluation.bm25 import BM25Index

    last_len = len(docs[-1]) if docs else 0
    key = (cache_tag, len(docs), f"{docs[0][:32] if docs else ''}:{last_len}")
    with _BM25_CACHE_LOCK:
        cached = _BM25_CACHE.get(key)
        if cached is not None:
            return cached
    index = BM25Index(docs)
    with _BM25_CACHE_LOCK:
        if len(_BM25_CACHE) > 8:
            _BM25_CACHE.clear()
        _BM25_CACHE[key] = index
    return index


@router.get("/pairs")
def list_pairs(
    split: str | None = Query(default="test"),
    limit: int = Query(default=40, ge=1, le=200),
):
    """List correction pairs available for case replay."""
    pairs_path = _resolve_pairs_path()
    if pairs_path is None:
        return {"available": False, "source": None, "total": 0, "pairs": []}

    df = _load_csv_cached(pairs_path)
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

    dup_counts = df["superseded_record_id"].value_counts().to_dict() if "superseded_record_id" in df.columns else {}
    total = len(df)
    items = []
    for _, row in df.head(limit).iterrows():
        old_id = row.get("superseded_record_id", "")
        new_id = row.get("superseding_record_id", "")
        pair_id = f"{old_id}__{new_id}" if (old_id and new_id and dup_counts.get(old_id, 0) > 1) else old_id
        items.append(
            {
                "pair_id": pair_id,
                "superseded_record_id": old_id,
                "superseding_record_id": new_id,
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
    """Return original/correction narratives, RQ3 awareness delta, and per-method top-5 replay."""
    pairs_path = _resolve_pairs_path()
    if pairs_path is None:
        raise HTTPException(
            503,
            "correction_pairs.csv not packaged in this image; use Evaluation Lab committed metrics.",
        )
    df = _load_csv_cached(pairs_path)
    if "__" in pair_id:
        old_key, new_key = pair_id.split("__", 1)
        row = df[
            (df["superseded_record_id"] == old_key) & (df["superseding_record_id"] == new_key)
        ]
    else:
        row = df[
            (df["superseded_record_id"] == pair_id) | (df["superseding_record_id"] == pair_id)
        ]
    if row.empty:
        raise HTTPException(404, f"No correction pair for id={pair_id}")
    pair = row.iloc[0].to_dict()

    poc_df = _load_csv_cached(_POC_CORPUS_PATH) if _POC_CORPUS_PATH.is_file() else None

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
    tail_number = (pair.get("tail_number") or (original_record or {}).get("tail_number") or "").strip().upper()

    comparisons: list[dict[str, Any]] = []
    method_comparisons: list[dict[str, Any]] = []
    requested = [m.strip().lower() for m in methods.split(",") if m.strip()]
    target_rank_before: int | None = None
    target_rank_after: int | None = None
    note = "Full method replay needs the offline SDR corpus or live graph records on the API host."

    # Build a normalised record list from the committed POC slice or live graph fallback.
    records_source: list[dict[str, Any]] = []
    source_label = ""
    if poc_df is not None and not poc_df.empty and (original_record or correcting_record):
        from evaluation.corpus import _parse_submission

        work = poc_df.copy()
        work["_submitted_dt"] = work["SubmissionDate"].map(_parse_submission)
        work = work[work["_submitted_dt"].notna()].sort_values("_submitted_dt")
        q_dt = _parse_submission((correcting_record or original_record or {}).get("submitted_at", ""))
        visible = work[work["_submitted_dt"] <= q_dt] if q_dt is not None else work
        for _, rec in visible.iterrows():
            records_source.append(
                {
                    "record_id": str(rec.get("OperatorControlNumber", "")),
                    "tail": str(rec.get("RegistryNNumber", "")).strip().upper(),
                    "part_name": str(rec.get("PartName", "")),
                    "text": str(rec.get("Discrepancy", "")),
                }
            )
        source_label = "committed 2025 SDR POC slice"
    elif graph_repo is not None and hasattr(graph_repo, "list_service_records"):
        for rec in graph_repo.list_service_records(limit=1500):
            records_source.append(
                {
                    "record_id": str(rec.get("record_id") or rec.get("id") or ""),
                    "tail": str(rec.get("asset_key") or "").strip().upper(),
                    "part_name": str(rec.get("part_name") or ""),
                    "text": str(rec.get("text") or ""),
                }
            )
        source_label = "live graph records"

    if records_source and (original_record or pair.get("superseded_record_id")):
        from common.faa_text import normalise_part_name
        from common.part_canon import canonical_part
        from evaluation.bm25_prefix import PrefixBM25
        from evaluation.rrf import reciprocal_rank_fusion
        from services.diagnostic_retrieval import RANK_SUPERSEDED_PENALTY, _text_similarity

        query_text = (original_record or {}).get("text") or f"{old_part} discrepancy"
        docs = [f"{r['part_name']} {r['text']}".strip() for r in records_source]
        bm25_scores = _get_bm25_cached(f"{source_label}:{new_id}", docs).score(query_text) if docs else []

        def _score_bm25_with_penalty(lambda_penalty: float) -> list[dict[str, Any]]:
            buckets: dict[str, dict[str, Any]] = {}
            for idx, rec in enumerate(records_source):
                part = normalise_part_name(rec["part_name"])
                if not part:
                    continue
                rid = rec["record_id"]
                base = float(bm25_scores[idx]) if idx < len(bm25_scores) else 0.0
                if base <= 0:
                    continue
                is_sup_rec = rid == old_id
                scope_bonus = 1.0 if (tail_number and rec["tail"] == tail_number) else 0.0
                weight = base * (lambda_penalty if is_sup_rec else 1.0)
                bucket = buckets.setdefault(
                    part,
                    {
                        "part_name": part,
                        "score": 0.0,
                        "evidence_count": 0,
                        "is_target": part == target_part,
                        "_bm25": 0.0,
                        "_graph": 0.0,
                        "_penalised": False,
                    },
                )
                bucket["score"] += weight
                bucket["evidence_count"] += 1
                bucket["_bm25"] += weight
                bucket["_graph"] += scope_bonus * 0.25
                if is_sup_rec and lambda_penalty < 1.0:
                    bucket["_penalised"] = True
            ranked = sorted(buckets.values(), key=lambda x: (-x["score"], -x["evidence_count"], x["part_name"]))
            out = []
            for rank_i, item in enumerate(ranked[:5], start=1):
                out.append(
                    {
                        "part_name": item["part_name"],
                        "score": round(item["score"], 4),
                        "evidence_count": item["evidence_count"],
                        "is_target": item["is_target"],
                        "rank": rank_i,
                        "breakdown": {
                            "bm25": round(item["_bm25"], 4),
                            "graph": round(item["_graph"], 4),
                            "validity_penalty": round(lambda_penalty if item["_penalised"] else 0.0, 2),
                        },
                    }
                )
            return out

        def _rank_for_method(method_id: str) -> list[dict[str, Any]]:
            if method_id == "b2":
                return _score_bm25_with_penalty(RANK_SUPERSEDED_PENALTY)
            buckets_h: dict[str, dict[str, Any]] = {}
            buckets_g: dict[str, dict[str, Any]] = {}
            for idx, rec in enumerate(records_source):
                part = normalise_part_name(rec["part_name"])
                if not part:
                    continue
                rid = rec["record_id"]
                val = RANK_SUPERSEDED_PENALTY if rid == old_id else 1.0
                own = bool(tail_number and rec["tail"] == tail_number)
                sym = max(
                    _text_similarity(query_text, rec["text"]),
                    _text_similarity(query_text, rec["part_name"]),
                )
                if sym > 0.02 or own:
                    h_score = ((0.4 if own else 0.6) * max(sym, 0.05)) * val
                    hb = buckets_h.setdefault(
                        part,
                        {"part_name": part, "score": 0.0, "evidence_count": 0, "evidence_record_ids": [], "sources": []},
                    )
                    hb["score"] += h_score
                    hb["evidence_count"] += 1
                    hb["evidence_record_ids"].append(rid)
                    hb["sources"].append("asset_history" if own else "fleet_match")
                if own:
                    gb = buckets_g.setdefault(
                        part,
                        {"part_name": part, "score": 0.0, "evidence_count": 0, "evidence_record_ids": [], "sources": []},
                    )
                    gb["score"] += 1.0 * val
                    gb["evidence_count"] += 1
                    gb["evidence_record_ids"].append(rid)
                    gb["sources"].append("same_aircraft")

            def _prep(bmap: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
                res = sorted(bmap.values(), key=lambda x: (-x["score"], -x["evidence_count"], x["part_name"]))
                for r_i, it in enumerate(res, start=1):
                    it["rank"] = r_i
                    it["score"] = round(it["score"], 4)
                    it["is_target"] = it["part_name"] == target_part
                return res

            if method_id == "b1":
                return [
                    {
                        "part_name": x["part_name"],
                        "score": x["score"],
                        "evidence_count": x["evidence_count"],
                        "is_target": x["is_target"],
                        "rank": x["rank"],
                        "breakdown": {"bm25": round(x["score"] * 0.6, 4), "graph": round(x["score"] * 0.4, 4), "validity_penalty": 0.0},
                    }
                    for x in _prep(buckets_h)[:5]
                ]
            if method_id == "b7":
                b7_scores = PrefixBM25(docs, expand=True).score_prefix(query_text, len(docs)) if docs else []
                buckets_v2: dict[str, dict[str, Any]] = {}
                target_canon = canonical_part(target_part)
                for idx, rec in enumerate(records_source):
                    part = normalise_part_name(rec["part_name"])
                    if not part:
                        continue
                    rid = rec["record_id"]
                    base = float(b7_scores[idx]) if idx < len(b7_scores) else 0.0
                    if base <= 0:
                        continue
                    is_sup_rec = rid == old_id
                    own = bool(tail_number and rec["tail"] == tail_number)
                    val = RANK_SUPERSEDED_PENALTY if is_sup_rec else 1.0
                    weight = base * val * (1.2 if own else 1.0)
                    canon = canonical_part(part)
                    b = buckets_v2.setdefault(
                        part,
                        {
                            "part_name": part,
                            "score": 0.0,
                            "evidence_count": 0,
                            "is_target": part == target_part or (bool(canon) and canon == target_canon),
                            "_bm25": 0.0,
                            "_graph": 0.0,
                            "_penalised": False,
                        },
                    )
                    b["score"] += weight
                    b["evidence_count"] += 1
                    b["_bm25"] += base * val
                    b["_graph"] += 0.25 if own else 0.0
                    if is_sup_rec:
                        b["_penalised"] = True
                ranked_v2 = sorted(buckets_v2.values(), key=lambda x: (-x["score"], -x["evidence_count"], x["part_name"]))
                return [
                    {
                        "part_name": item["part_name"],
                        "score": round(item["score"], 4),
                        "evidence_count": item["evidence_count"],
                        "is_target": item["is_target"],
                        "rank": r_i,
                        "breakdown": {
                            "bm25": round(item["_bm25"], 4),
                            "graph": round(item["_graph"], 4),
                            "validity_penalty": round(RANK_SUPERSEDED_PENALTY if item["_penalised"] else 0.0, 2),
                        },
                    }
                    for r_i, item in enumerate(ranked_v2[:5], start=1)
                ]
            if method_id == "b4":
                return [
                    {
                        "part_name": x["part_name"],
                        "score": x["score"],
                        "evidence_count": x["evidence_count"],
                        "is_target": x["is_target"],
                        "rank": x["rank"],
                        "breakdown": {"bm25": 0.0, "graph": x["score"], "validity_penalty": 0.0},
                    }
                    for x in _prep(buckets_g)[:5]
                ]
            bm25_full = [
                {
                    "part_name": x["part_name"],
                    "score": x["score"],
                    "evidence_count": x["evidence_count"],
                    "evidence_record_ids": [],
                    "sources": ["bm25"],
                    "rank": x["rank"],
                }
                for x in _score_bm25_with_penalty(RANK_SUPERSEDED_PENALTY)
            ]
            fused = reciprocal_rank_fusion([bm25_full, _prep(buckets_g)[:10]])
            return [
                {
                    "part_name": x["part_name"],
                    "score": round(x["score"], 4),
                    "evidence_count": x["evidence_count"],
                    "is_target": x["part_name"] == target_part,
                    "rank": x["rank"],
                    "breakdown": {
                        "bm25": round(x["score"] * 0.5, 4),
                        "graph": round(x["score"] * 0.5, 4),
                        "validity_penalty": RANK_SUPERSEDED_PENALTY,
                    },
                }
                for x in fused[:5]
            ]

        unaware_top5 = _score_bm25_with_penalty(1.0)
        aware_top5 = _score_bm25_with_penalty(RANK_SUPERSEDED_PENALTY)
        target_rank_before = next((r["rank"] for r in unaware_top5 if r["is_target"]), None)
        target_rank_after = next((r["rank"] for r in aware_top5 if r["is_target"]), None)

        comparisons = [
            {
                "id": "unaware",
                "label": "Correction-unaware (λ = 1.0)",
                "lambda": 1.0,
                "top5": unaware_top5,
            },
            {
                "id": "aware",
                "label": f"Correction-aware (λ = {RANK_SUPERSEDED_PENALTY})",
                "lambda": RANK_SUPERSEDED_PENALTY,
                "top5": aware_top5,
            },
        ]
        for mid in requested:
            if mid in {"b1", "b2", "b4", "b5", "b7"}:
                method_comparisons.append(
                    {
                        "id": mid,
                        "label": _RANKER_LABELS.get(mid, mid.upper()),
                        "top5": _rank_for_method(mid),
                    }
                )
        note = f"Computed on the {source_label} with correction demotion and requested methods."

    rank_delta = (
        (target_rank_before - target_rank_after)
        if (target_rank_before is not None and target_rank_after is not None)
        else None
    )

    return {
        "pair": pair,
        "original": original_record,
        "correction": correcting_record,
        "old_part": old_part,
        "target_part": target_part,
        "target_rank_before": target_rank_before,
        "target_rank_after": target_rank_after,
        "rank_delta": rank_delta,
        "comparisons": comparisons,
        "method_comparisons": method_comparisons,
        "methods_requested": requested,
        "note": note,
    }
