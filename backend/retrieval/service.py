"""
Product retrieval ranker (docs/plan/CONTRACTS.md §4.2).

``mid_heuristic`` / ``mid_fixed`` rank from the live graph.
``bm25``, ``graph``, and ``hybrid_rrf`` run natively on the offline FAA SDR corpus
when present or on the live graph (``GraphRepository``) when offline CSVs are absent.
``dense`` and ``hybrid_fitted`` use offline FastEmbed vectors when mounted and
fall back with an explicit warning otherwise.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from common.faa_text import normalise_part_name
from common.part_canon import canonical_part
from evaluation.assoc import SymptomPartAssociation
from evaluation.bm25 import BM25Index
from evaluation.bm25_prefix import PrefixBM25
from evaluation.rank_b0 import rank_diagnostic_checks_b0
from evaluation.rrf import reciprocal_rank_fusion, weighted_rrf
from integrity.validity import superseded_by as link_superseded_map
from services import diagnostic_retrieval as legacy

logger = logging.getLogger(__name__)

_RETRIEVAL_DOWNGRADE_REASON: str | None = None

_MODE_ALIASES = {
    "b0": "mid_fixed",
    "b1": "mid_heuristic",
    "b2": "bm25",
    "b3": "dense",
    "b4": "graph",
    "b5": "hybrid_rrf",
    "b6": "hybrid_fitted",
    "b7": "hybrid_v2",
}

_RANKER_VERSION = {
    "mid_heuristic": "mid_heuristic-v1-b1",
    "mid_fixed": "mid_fixed-v0-b0",
    "bm25": "bm25-v1",
    "dense": "dense-v1-fastembed",
    "hybrid_rrf": "hybrid_rrf-v1",
    "graph": "graph-v1-b4",
    "hybrid_fitted": "hybrid_fitted-v1-b6",
    "hybrid_v2": "hybrid_v2-v1",
}

_OFFLINE_MODES = frozenset({"bm25", "dense", "hybrid_rrf", "graph", "hybrid_fitted", "hybrid_v2"})
_LIVE_GRAPH_MODES = frozenset({"bm25", "graph", "hybrid_rrf", "hybrid_v2"})

_BACKEND_ROOT = Path(__file__).resolve().parents[1]
_B7_CONFIG_PATH = _BACKEND_ROOT / "evaluation" / "params" / "b7_config_v1.json"
_B7_LITE_CONFIG_PATH = _BACKEND_ROOT / "evaluation" / "params" / "b7_lite_config_v1.json"
_ASSOC_RESOURCE_PATH = _BACKEND_ROOT / "retrieval" / "resources" / "assoc_v1.json.gz"
_LIVE_ASSOC_CACHE: tuple[str, SymptomPartAssociation] | None = None


def normalize_mode(mode: str | None) -> str:
    key = (mode or "mid_heuristic").strip().lower()
    return _MODE_ALIASES.get(key, key)


def ranker_version(mode: str | None) -> str:
    return _RANKER_VERSION.get(normalize_mode(mode), _RANKER_VERSION["mid_heuristic"])


def corpus_available() -> bool:
    return _resolve_raw_dir() is not None


def retrieval_status() -> dict[str, Any]:
    return {
        "downgraded": _RETRIEVAL_DOWNGRADE_REASON is not None,
        "downgrade_reason": _RETRIEVAL_DOWNGRADE_REASON,
    }


def _set_downgrade(reason: str | None) -> None:
    global _RETRIEVAL_DOWNGRADE_REASON
    _RETRIEVAL_DOWNGRADE_REASON = reason


def rank_checks_from_context(context: dict, mode: str | None) -> list[dict]:
    """One-shot /diagnose ranking from an already-built diagnostic context."""
    if normalize_mode(mode) == "mid_fixed":
        return rank_diagnostic_checks_b0(context)
    return legacy.rank_diagnostic_checks(context)


def _resolve_raw_dir() -> Path | None:
    try:
        from config import get_settings

        settings = get_settings()
        if getattr(settings, "RETRIEVAL_RAW_DIR", "").strip():
            base = Path(settings.RETRIEVAL_RAW_DIR)
        else:
            base = Path(settings.MAINT_DATA_DIR) / "raw"
        if base.is_dir() and list(base.glob("SDR-*.csv")):
            return base
    except Exception:
        pass
    return None


def _embedding_cache_dir() -> Path:
    from config import get_settings

    settings = get_settings()
    custom = getattr(settings, "RETRIEVAL_EMBEDDING_CACHE", "").strip()
    if custom:
        return Path(custom)
    return Path(settings.MAINT_DATA_DIR) / "evaluation"


def _asset_lookup(graph_repo) -> tuple[dict[str, dict], dict[str, dict]]:
    by_id: dict[str, dict] = {}
    by_tail: dict[str, dict] = {}
    if hasattr(graph_repo, "list_assets_with_counts"):
        for asset in graph_repo.list_assets_with_counts():
            aid = str(asset.get("id") or "")
            tail = legacy._normalise(asset.get("tail_number") or "")
            if aid:
                by_id[aid] = asset
            if tail:
                by_tail[tail] = asset
    return by_id, by_tail


def _model_key(asset: dict | None) -> str:
    if not asset:
        return ""
    make = legacy._normalise(asset.get("make") or "")
    model = legacy._normalise(asset.get("model") or "")
    if not make and not model:
        return ""
    return f"{make}|{model}"


def _asset_tail(graph_repo, asset_id: str | None) -> str:
    if not asset_id:
        return ""
    by_id, by_tail = _asset_lookup(graph_repo)
    hit = by_id.get(asset_id) or by_tail.get(legacy._normalise(asset_id))
    return str((hit or {}).get("tail_number") or "").strip()


def _parse_as_of(as_of: str | datetime | None) -> datetime:
    if as_of is None:
        return datetime.now(timezone.utc)
    if isinstance(as_of, datetime):
        return as_of if as_of.tzinfo else as_of.replace(tzinfo=timezone.utc)
    return pd.to_datetime(as_of, utc=True).to_pydatetime()


def _active_copilot_context(context: dict, ruled_out: list[str]) -> dict:
    return {
        **context,
        "asset_history": [
            r for r in context.get("asset_history", []) if not r.get("is_superseded")
        ],
        "fleet_matches": [
            r for r in context.get("fleet_matches", []) if not r.get("is_superseded")
        ],
        "symptom_text": context.get("symptom_text") or "",
    }


def _filter_ruled_out(ranked: list[dict], ruled_out: list[str], *, use_canon: bool = False) -> list[dict]:
    if use_canon:
        excluded = {
            canonical_part(value) or legacy._normalise(value)
            for value in ruled_out
            if value
        }
        out = [
            dict(item)
            for item in ranked
            if (canonical_part(item.get("part_name", "")) or legacy._normalise(item.get("part_name", "")))
            not in excluded
        ]
    else:
        excluded = {legacy._normalise(value) for value in ruled_out if value}
        out = [
            dict(item)
            for item in ranked
            if legacy._normalise(item.get("part_name", "")) not in excluded
        ]
    for index, item in enumerate(out, start=1):
        item["rank"] = index
    return out


def _load_v2_config(path: Path, *, fallback_lite: bool = False):
    from evaluation.rank_b7 import V2Config

    if path.is_file():
        return V2Config.load(path)
    if fallback_lite:
        return V2Config(use_dense=False, use_rerank=False, w_dense=0.0, w_rerank=0.0)
    return V2Config()


def _load_live_assoc_model(path: Path | None = None) -> tuple[SymptomPartAssociation | None, str | None]:
    global _LIVE_ASSOC_CACHE
    target = Path(path) if path is not None else _ASSOC_RESOURCE_PATH
    key = str(target.resolve()) if target.exists() else str(target)
    if _LIVE_ASSOC_CACHE is not None and _LIVE_ASSOC_CACHE[0] == key:
        return _LIVE_ASSOC_CACHE[1], None
    if not target.is_file():
        return None, "assoc model unavailable"
    try:
        model = SymptomPartAssociation.load(target)
        _LIVE_ASSOC_CACHE = (key, model)
        return model, None
    except Exception as exc:
        logger.warning("Failed to load assoc model %s: %s", target, exc)
        return None, "assoc model unavailable"


def build_hypothesis_breakdown(
    item: dict[str, Any],
    mode: str,
    *,
    superseded_ids: set[str] | None = None,
) -> dict[str, float]:
    """Build deterministic CONTRACTS.md §4.2 signal breakdown dict for UI inspection."""
    existing = item.get("breakdown")
    if isinstance(existing, dict) and {"bm25", "dense", "graph", "validity_penalty"}.issubset(existing.keys()):
        return existing

    score = float(item.get("score") or 0.0)
    sources = {str(s).lower() for s in (item.get("sources") or [])}
    ev_ids = {str(rid) for rid in (item.get("evidence_record_ids") or [])}
    has_sup = bool(superseded_ids and (ev_ids & superseded_ids))
    nm = normalize_mode(mode)

    bm25_share = 0.0
    dense_share = 0.0
    graph_share = 0.0
    assoc_share = 0.0

    if nm == "bm25":
        bm25_share = score
    elif nm == "dense":
        dense_share = score
    elif nm == "graph":
        graph_share = score
    elif nm == "hybrid_v2":
        active_channels = []
        if any("bm25" in s or "lex" in s or "asset_history" in s for s in sources):
            active_channels.append("bm25")
        if any("dense" in s for s in sources):
            active_channels.append("dense")
        if any("assoc" in s for s in sources):
            active_channels.append("assoc")
        if any(k in s for s in sources for k in ("same_aircraft", "same_model", "graph")):
            active_channels.append("graph")
        if not active_channels:
            active_channels = ["bm25"]
        each = score / len(active_channels)
        bm25_share = each if "bm25" in active_channels else 0.0
        dense_share = each if "dense" in active_channels else 0.0
        graph_share = each if "graph" in active_channels else 0.0
        assoc_share = each if "assoc" in active_channels else 0.0
    elif nm in {"hybrid_rrf", "hybrid_fitted"}:
        active_channels = []
        if any("bm25" in s or "lex" in s for s in sources) or nm == "hybrid_rrf":
            active_channels.append("bm25")
        if any("dense" in s for s in sources):
            active_channels.append("dense")
        if any(k in s for s in sources for k in ("same_aircraft", "same_model", "asset_history", "graph")):
            active_channels.append("graph")
        if not active_channels:
            active_channels = ["bm25", "graph"]
        each = score / len(active_channels)
        bm25_share = each if "bm25" in active_channels else 0.0
        dense_share = each if "dense" in active_channels else 0.0
        graph_share = each if "graph" in active_channels else 0.0
    else:
        has_hist = "asset_history" in sources or "same_aircraft" in sources
        has_fleet = any("fleet" in s or "same_model" in s for s in sources)
        if has_hist and has_fleet:
            bm25_share = score * 0.6
            graph_share = score * 0.4
        elif has_hist:
            graph_share = score
        else:
            bm25_share = score

    out = {
        "bm25": round(bm25_share, 4),
        "dense": round(dense_share, 4),
        "graph": round(graph_share, 4),
        "validity_penalty": round(legacy.RANK_SUPERSEDED_PENALTY if has_sup else 0.0, 4),
    }
    if nm == "hybrid_v2":
        out["assoc"] = round(assoc_share, 4)
    return out


def _attach_breakdowns(
    hypotheses: list[dict],
    mode: str,
    *,
    superseded_ids: set[str] | None = None,
) -> list[dict]:
    out: list[dict] = []
    for item in hypotheses:
        copy = dict(item)
        copy["breakdown"] = build_hypothesis_breakdown(
            copy, mode, superseded_ids=superseded_ids
        )
        out.append(copy)
    return out


def _load_live_graph_context(
    graph_repo,
    asset_id: str | None,
    as_of: str | datetime | None,
) -> dict[str, Any]:
    all_records = graph_repo.list_service_records(limit=legacy.FLEET_SCAN_CAP)
    records = [
        r for r in all_records if not str(r.get("record_id", r.get("id", ""))).startswith("DEMO")
    ]
    if as_of is not None:
        cutoff = _parse_as_of(as_of)
        filtered = []
        for rec in records:
            raw_ts = rec.get("submitted_at") or rec.get("occurred_at") or ""
            if not raw_ts:
                continue
            try:
                ts = pd.to_datetime(raw_ts, utc=True).to_pydatetime()
                if ts < cutoff:
                    filtered.append(rec)
            except Exception:
                continue
        records = filtered

    record_ids = [
        str(r.get("record_id") or r.get("id") or "")
        for r in records
        if r.get("record_id") or r.get("id")
    ]
    link_sup = (
        link_superseded_map(graph_repo, record_ids)
        if record_ids and hasattr(graph_repo, "list_supersedes_links")
        else {}
    )
    superseded_ids = {
        rid for rid, target in link_sup.items() if target
    } | {
        str(r.get("record_id") or r.get("id") or "")
        for r in records
        if legacy._record_is_superseded(r)
    }

    by_id, by_tail = _asset_lookup(graph_repo)
    selected_asset = by_id.get(asset_id or "") or by_tail.get(legacy._normalise(asset_id or ""))
    selected_tail = legacy._normalise((selected_asset or {}).get("tail_number") or "")
    selected_model = _model_key(selected_asset)
    return {
        "records": records,
        "link_sup": link_sup,
        "superseded_ids": superseded_ids,
        "by_id": by_id,
        "by_tail": by_tail,
        "selected_tail": selected_tail,
        "selected_model": selected_model,
    }


def _rank_live_graph_non_heuristic(
    graph_repo,
    asset_id: str | None,
    query: str,
    mode: str,
    ruled_out: list[str],
    k: int,
    *,
    as_of: str | datetime | None = None,
) -> dict[str, Any]:
    """Run real BM25, Graph-scope, or Hybrid RRF directly over live ``graph_repo`` nodes."""
    ctx = _load_live_graph_context(graph_repo, asset_id, as_of)
    records = ctx["records"]
    link_sup = ctx["link_sup"]
    superseded_ids = ctx["superseded_ids"]
    by_id = ctx["by_id"]
    by_tail = ctx["by_tail"]
    selected_tail = ctx["selected_tail"]
    selected_model = ctx["selected_model"]

    docs = [f"{r.get('part_name', '')} {r.get('text', '')}".strip() for r in records]
    bm25_raw = BM25Index(docs).score(query) if docs else []
    max_bm25 = max(bm25_raw) if bm25_raw else 0.0

    nm = normalize_mode(mode)
    bm25_buckets: dict[str, dict[str, Any]] = {}
    graph_buckets: dict[str, dict[str, Any]] = {}
    evidence_rows: list[dict[str, Any]] = []

    for idx, rec in enumerate(records):
        rid = str(rec.get("record_id") or rec.get("id") or "")
        raw_asset_ref = str(rec.get("asset_id") or rec.get("asset_key") or "")
        hit_asset = by_id.get(raw_asset_ref) or by_tail.get(legacy._normalise(raw_asset_ref))
        hit_tail = legacy._normalise((hit_asset or {}).get("tail_number") or raw_asset_ref)

        if selected_tail and hit_tail == selected_tail:
            scope = "same_aircraft"
            graph_score = 1.0
        elif selected_model and _model_key(hit_asset) == selected_model:
            scope = "same_model"
            graph_score = 0.5
        else:
            scope = "fleet"
            graph_score = 0.0

        bm25_val = float(bm25_raw[idx]) if idx < len(bm25_raw) else 0.0
        bm25_norm = (bm25_val / max_bm25) if max_bm25 > 0 else 0.0
        is_sup = rid in superseded_ids
        val_factor = legacy.RANK_SUPERSEDED_PENALTY if is_sup else 1.0

        if nm == "bm25":
            combined = bm25_norm * val_factor
        elif nm == "graph":
            combined = graph_score * val_factor
        else:
            combined = (0.7 * bm25_norm + 0.3 * graph_score) * val_factor

        evidence_rows.append(
            {
                "record_id": rid,
                "asset_id": raw_asset_ref,
                "asset_key": (hit_asset or {}).get("tail_number") or raw_asset_ref,
                "occurred_at": rec.get("occurred_at", ""),
                "part_name": rec.get("part_name", ""),
                "jasc_code": rec.get("jasc_code", ""),
                "text": rec.get("text", ""),
                "is_superseded": is_sup,
                "superseded_by": link_sup.get(rid) or (rec.get("corrected_by") or {}).get("record_id"),
                "scope": scope,
                "score": round(combined, 4),
                "scores": {
                    "bm25": round(bm25_val, 4),
                    "dense": 0.0,
                    "graph": round(graph_score, 4),
                    "combined": round(combined, 4),
                    "validity_factor": val_factor,
                },
            }
        )

        part = normalise_part_name(rec.get("part_name", ""))
        if not part:
            continue
        if bm25_norm >= 0.05:
            bucket = bm25_buckets.setdefault(
                part,
                {"part_name": part, "score": 0.0, "evidence_count": 0, "evidence_record_ids": [], "sources": []},
            )
            bucket["score"] += bm25_norm * val_factor
            if rid not in bucket["evidence_record_ids"]:
                bucket["evidence_count"] += 1
                bucket["evidence_record_ids"].append(rid)
            src = "asset_history" if scope == "same_aircraft" else "fleet_bm25"
            if src not in bucket["sources"]:
                bucket["sources"].append(src)

        if graph_score > 0:
            gbucket = graph_buckets.setdefault(
                part,
                {"part_name": part, "score": 0.0, "evidence_count": 0, "evidence_record_ids": [], "sources": []},
            )
            gbucket["score"] += graph_score * val_factor
            if rid not in gbucket["evidence_record_ids"]:
                gbucket["evidence_count"] += 1
                gbucket["evidence_record_ids"].append(rid)
            if scope not in gbucket["sources"]:
                gbucket["sources"].append(scope)

    def _finalise(buckets: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
        ordered = sorted(buckets.values(), key=lambda x: (-x["score"], -x["evidence_count"], x["part_name"]))
        for idx, item in enumerate(ordered, start=1):
            item["rank"] = idx
            item["score"] = round(item["score"], 4)
            item["evidence_record_ids"] = sorted(item["evidence_record_ids"])
            item["sources"] = sorted(item["sources"])
        return ordered

    bm25_ranked = _finalise(bm25_buckets)
    graph_ranked = _finalise(graph_buckets)
    if nm == "bm25":
        chosen = bm25_ranked
    elif nm == "graph":
        chosen = graph_ranked
    else:
        chosen = reciprocal_rank_fusion([bm25_ranked, graph_ranked])

    filtered_hyps = _filter_ruled_out(chosen, ruled_out)[:k]
    hypotheses = _attach_breakdowns(filtered_hyps, nm, superseded_ids=superseded_ids)

    evidence_rows.sort(key=lambda h: (-h["scores"]["combined"], bool(h["is_superseded"]), h["record_id"]))
    asset_count = sum(1 for r in evidence_rows if r["scope"] == "same_aircraft")
    return {
        "mode": nm,
        "ranker_version": ranker_version(nm),
        "hypotheses": hypotheses,
        "evidence": evidence_rows[:50],
        "context_size": {"asset_records": asset_count, "candidate_records": len(records), "fleet_records": len(records) - asset_count},
        "context": {
            "asset_history": [r for r in evidence_rows if r["scope"] == "same_aircraft"][:30],
            "fleet_matches": [r for r in evidence_rows if r["scope"] != "same_aircraft"][:50],
        },
        "warnings": [],
    }


def _rank_live_graph_v2(
    graph_repo,
    asset_id: str | None,
    query: str,
    ruled_out: list[str],
    k: int,
    *,
    as_of: str | datetime | None = None,
) -> dict[str, Any]:
    """Run live-graph B7-lite: expanded BM25 + canonical parts + assoc prior + graph scope + citation rule."""
    cfg = _load_v2_config(_B7_LITE_CONFIG_PATH, fallback_lite=True)
    ctx = _load_live_graph_context(graph_repo, asset_id, as_of)
    records = ctx["records"]
    link_sup = ctx["link_sup"]
    superseded_ids = ctx["superseded_ids"]
    by_id = ctx["by_id"]
    by_tail = ctx["by_tail"]
    selected_tail = ctx["selected_tail"]
    selected_model = ctx["selected_model"]

    docs = [f"{r.get('part_name', '')} {r.get('text', '')}".strip() for r in records]
    if docs:
        bm25_arr = PrefixBM25(docs, expand=cfg.expand).score_prefix(query, len(docs))
        bm25_raw = bm25_arr.tolist()
    else:
        bm25_raw = []
    max_bm25 = max(bm25_raw) if bm25_raw else 0.0

    part_fn = canonical_part if cfg.canon else normalise_part_name
    bm25_buckets: dict[str, dict[str, Any]] = {}
    graph_buckets: dict[str, dict[str, Any]] = {}
    canon_to_live: dict[str, list[dict[str, Any]]] = {}
    evidence_rows: list[dict[str, Any]] = []
    evidence_by_id: dict[str, dict[str, Any]] = {}

    for idx, rec in enumerate(records):
        rid = str(rec.get("record_id") or rec.get("id") or "")
        raw_asset_ref = str(rec.get("asset_id") or rec.get("asset_key") or "")
        hit_asset = by_id.get(raw_asset_ref) or by_tail.get(legacy._normalise(raw_asset_ref))
        hit_tail = legacy._normalise((hit_asset or {}).get("tail_number") or raw_asset_ref)

        if selected_tail and hit_tail == selected_tail:
            scope = "same_aircraft"
            graph_score = 1.0
        elif selected_model and _model_key(hit_asset) == selected_model:
            scope = "same_model"
            graph_score = 0.5
        else:
            scope = "fleet"
            graph_score = 0.0

        bm25_val = float(bm25_raw[idx]) if idx < len(bm25_raw) else 0.0
        bm25_norm = (bm25_val / max_bm25) if max_bm25 > 0 else 0.0
        is_sup = rid in superseded_ids
        val_factor = legacy.RANK_SUPERSEDED_PENALTY if is_sup else 1.0
        combined = (0.7 * bm25_norm + 0.3 * graph_score) * val_factor

        ev_row = {
            "record_id": rid,
            "asset_id": raw_asset_ref,
            "asset_key": (hit_asset or {}).get("tail_number") or raw_asset_ref,
            "occurred_at": rec.get("occurred_at", ""),
            "part_name": rec.get("part_name", ""),
            "jasc_code": rec.get("jasc_code", ""),
            "text": rec.get("text", ""),
            "is_superseded": is_sup,
            "superseded_by": link_sup.get(rid) or (rec.get("corrected_by") or {}).get("record_id"),
            "scope": scope,
            "score": round(combined, 4),
            "scores": {
                "bm25": round(bm25_val, 4),
                "dense": 0.0,
                "graph": round(graph_score, 4),
                "combined": round(combined, 4),
                "validity_factor": val_factor,
            },
        }
        evidence_rows.append(ev_row)
        if rid:
            evidence_by_id[rid] = ev_row

        part = part_fn(rec.get("part_name", ""))
        if not part:
            continue
        canon_to_live.setdefault(part, []).append(ev_row)

        if bm25_norm >= 0.05:
            bucket = bm25_buckets.setdefault(
                part,
                {"part_name": part, "score": 0.0, "evidence_count": 0, "evidence_record_ids": [], "sources": []},
            )
            bucket["score"] += bm25_norm * val_factor
            if rid and rid not in bucket["evidence_record_ids"]:
                bucket["evidence_count"] += 1
                bucket["evidence_record_ids"].append(rid)
            src = "asset_history" if scope == "same_aircraft" else "fleet_bm25"
            if src not in bucket["sources"]:
                bucket["sources"].append(src)

        if graph_score > 0:
            gbucket = graph_buckets.setdefault(
                part,
                {"part_name": part, "score": 0.0, "evidence_count": 0, "evidence_record_ids": [], "sources": []},
            )
            gbucket["score"] += graph_score * val_factor
            if rid and rid not in gbucket["evidence_record_ids"]:
                gbucket["evidence_count"] += 1
                gbucket["evidence_record_ids"].append(rid)
            if scope not in gbucket["sources"]:
                gbucket["sources"].append(scope)

    def _finalise(buckets: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
        ordered = sorted(buckets.values(), key=lambda x: (-x["score"], -x["evidence_count"], x["part_name"]))
        for rank_i, item in enumerate(ordered, start=1):
            item["rank"] = rank_i
            item["score"] = round(item["score"], 4)
            item["evidence_record_ids"] = sorted(item["evidence_record_ids"])
            item["sources"] = sorted(item["sources"])
        return ordered

    bm25_ranked = _finalise(bm25_buckets)
    graph_ranked = _finalise(graph_buckets)

    warnings: list[str] = []
    assoc_ranked: list[dict[str, Any]] = []
    if cfg.use_assoc and cfg.w_assoc > 0:
        assoc_model, assoc_warn = _load_live_assoc_model()
        if assoc_warn:
            warnings.append(assoc_warn)
        elif assoc_model is not None:
            raw_assoc = assoc_model.score(query, assoc_lambda=cfg.assoc_lambda, top_k=50)
            kept_assoc: list[dict[str, Any]] = []
            for item in raw_assoc:
                part = part_fn(item.get("part_name", ""))
                live_matches = canon_to_live.get(part) or []
                if not live_matches:
                    # Citation rule: never return a hypothesis with zero live graph evidence.
                    continue
                active_matches = [m for m in live_matches if not m.get("is_superseded")]
                chosen_matches = active_matches or live_matches
                sorted_matches = sorted(
                    chosen_matches,
                    key=lambda m: (-m["scores"]["combined"], m["record_id"]),
                )[:20]
                cited_ids = sorted(m["record_id"] for m in sorted_matches if m.get("record_id"))
                if not cited_ids:
                    continue
                kept_assoc.append(
                    {
                        "part_name": part,
                        "score": item["score"],
                        "rank": len(kept_assoc) + 1,
                        "evidence_count": len(cited_ids),
                        "evidence_record_ids": cited_ids,
                        "sources": ["assoc"],
                    }
                )
            assoc_ranked = kept_assoc

    chosen = weighted_rrf(
        [bm25_ranked, assoc_ranked, graph_ranked],
        [cfg.w_bm25, cfg.w_assoc if assoc_ranked else 0.0, cfg.w_graph if cfg.use_graph else 0.0],
        k=cfg.rrf_k,
    )
    filtered_hyps = _filter_ruled_out(chosen, ruled_out, use_canon=cfg.canon)[:k]
    hypotheses = _attach_breakdowns(filtered_hyps, "hybrid_v2", superseded_ids=superseded_ids)

    evidence_rows.sort(key=lambda h: (-h["scores"]["combined"], bool(h["is_superseded"]), h["record_id"]))
    top_ev = evidence_rows[:50]
    seen_ev_ids = {r["record_id"] for r in top_ev}
    for hyp in hypotheses:
        for rid in hyp.get("evidence_record_ids") or []:
            if rid not in seen_ev_ids and rid in evidence_by_id:
                top_ev.append(evidence_by_id[rid])
                seen_ev_ids.add(rid)

    asset_count = sum(1 for r in evidence_rows if r["scope"] == "same_aircraft")
    return {
        "mode": "hybrid_v2",
        "ranker_version": ranker_version("hybrid_v2"),
        "hypotheses": hypotheses,
        "evidence": top_ev,
        "context_size": {"asset_records": asset_count, "candidate_records": len(records), "fleet_records": len(records) - asset_count},
        "context": {
            "asset_history": [r for r in evidence_rows if r["scope"] == "same_aircraft"][:30],
            "fleet_matches": [r for r in evidence_rows if r["scope"] != "same_aircraft"][:50],
        },
        "warnings": warnings,
    }


_CORPUS_CACHE: dict[str, tuple[float, pd.DataFrame]] = {}


def _load_cached_corpus(raw_dir: Path) -> pd.DataFrame:
    from evaluation.corpus import SDR_GLOB, load_sdr_raw

    paths = sorted(raw_dir.glob(SDR_GLOB))
    mtime = max((p.stat().st_mtime for p in paths), default=0.0)
    key = str(raw_dir.resolve())
    cached = _CORPUS_CACHE.get(key)
    if cached and cached[0] == mtime:
        return cached[1]
    frame = load_sdr_raw(raw_dir)
    _CORPUS_CACHE[key] = (mtime, frame)
    return frame


def _rank_offline_parts(
    graph_repo,
    asset_id: str | None,
    symptom_text: str,
    mode: str,
    as_of: str | datetime | None,
) -> tuple[list[dict], str, list[str]]:
    from evaluation.embeddings import EmbeddingBackend, load_or_build_corpus_matrix
    from evaluation.rank_b2 import rank_parts_bm25
    from evaluation.rank_b3 import rank_parts_embed
    from evaluation.rank_b4 import rank_parts_graph
    from evaluation.rank_b5 import rank_parts_hybrid
    from evaluation.rank_b6 import FittedWeights, DEFAULT_WEIGHTS, rank_parts_fitted
    from evaluation.rank_b7 import V2Config, rank_parts_v2

    raw_dir = _resolve_raw_dir()
    if not raw_dir:
        raise FileNotFoundError("SDR corpus not available under data/raw")
    corpus = _load_cached_corpus(raw_dir)
    tail = _asset_tail(graph_repo, asset_id)
    query_time = _parse_as_of(as_of)
    nm = normalize_mode(mode)
    if nm == "bm25":
        return rank_parts_bm25(corpus, tail, symptom_text, query_time), "bm25", []
    if nm == "graph":
        return rank_parts_graph(corpus, tail, query_time), "graph", []

    if nm == "hybrid_v2":
        full_cfg = _load_v2_config(_B7_CONFIG_PATH, fallback_lite=False)
        lite_cfg = _load_v2_config(_B7_LITE_CONFIG_PATH, fallback_lite=True)
        offline_warnings: list[str] = []
        vectors = None
        backend = None
        chosen_cfg: V2Config = full_cfg
        if full_cfg.use_dense and full_cfg.w_dense > 0:
            try:
                backend = EmbeddingBackend(kind="fastembed")
                vectors = load_or_build_corpus_matrix(corpus, _embedding_cache_dir(), backend)
                _set_downgrade(None)
            except Exception as exc:
                logger.warning("Embedder unavailable (%s) — falling back from B7 to B7-lite", exc)
                _set_downgrade(f"embedder_unavailable:{type(exc).__name__}")
                chosen_cfg = lite_cfg
                offline_warnings.append("Embedder unavailable; using B7-lite (without dense vectors).")
        assoc_model = None
        if chosen_cfg.use_assoc and chosen_cfg.w_assoc > 0:
            if as_of is None:
                assoc_model, assoc_warn = _load_live_assoc_model()
                if assoc_warn:
                    offline_warnings.append(assoc_warn)
            else:
                corpus_ts = corpus[corpus["_submitted_dt"].notna()]
                past = corpus_ts[corpus_ts["_submitted_dt"] < query_time]
                if not past.empty:
                    assoc_model = SymptomPartAssociation.fit(
                        past["Discrepancy"].tolist(),
                        past["PartName"].tolist(),
                        for_evaluation=True,
                        min_part_support=chosen_cfg.assoc_min_part_support,
                        min_token_df=chosen_cfg.assoc_min_token_df,
                        max_token_df_ratio=chosen_cfg.assoc_max_token_df_ratio,
                        beta=chosen_cfg.assoc_beta,
                        top_parts_per_token=chosen_cfg.assoc_top_parts_per_token,
                        canon=chosen_cfg.canon,
                    )
        ranked = rank_parts_v2(
            corpus,
            tail,
            symptom_text,
            query_time,
            chosen_cfg,
            corpus_vectors=vectors,
            embed_backend=backend,
            assoc_model=assoc_model,
        )
        return ranked, "hybrid_v2", offline_warnings

    try:
        backend = EmbeddingBackend(kind="fastembed")
        vectors = load_or_build_corpus_matrix(corpus, _embedding_cache_dir(), backend)
    except Exception as exc:
        logger.warning("Embedder unavailable (%s) — downgrading %s to bm25", exc, nm)
        _set_downgrade(f"embedder_unavailable:{type(exc).__name__}")
        return rank_parts_bm25(corpus, tail, symptom_text, query_time), "bm25", []

    _set_downgrade(None)
    if nm == "dense":
        return rank_parts_embed(corpus, vectors, backend, tail, symptom_text, query_time), "dense", []
    if nm == "hybrid_rrf":
        return rank_parts_hybrid(corpus, vectors, backend, tail, symptom_text, query_time), "hybrid_rrf", []
    if nm == "hybrid_fitted":
        weights_path = _embedding_cache_dir() / "b6_weights.json"
        weights = DEFAULT_WEIGHTS
        if weights_path.is_file():
            import json

            weights = FittedWeights(
                **json.loads(weights_path.read_text(encoding="utf-8"))["weights"]
            )
        return rank_parts_fitted(corpus, vectors, backend, tail, symptom_text, query_time, weights), "hybrid_fitted", []
    raise ValueError(f"Unsupported offline ranker mode: {mode}")


def _evidence_index(context: dict) -> list[dict]:
    seen: dict[str, dict] = {}
    for record in [*context.get("asset_history", []), *context.get("fleet_matches", [])]:
        rid = record.get("record_id")
        if rid:
            seen.setdefault(rid, record)
    return list(seen.values())


def _rank_mid_graph(
    graph_repo,
    asset_id: str | None,
    state: dict,
    mode: str,
    k: int,
    as_of: str | datetime | None,
) -> dict[str, Any]:
    nm = normalize_mode(mode)
    if as_of is not None:
        raise ValueError(
            "Historical mid_heuristic ranking requires a prefiltered graph and as_of=None."
        )
    context = legacy.build_copilot_context(graph_repo, asset_id, state)
    active = _active_copilot_context(context, state.get("ruled_out", []))
    if nm == "mid_fixed":
        ranked = rank_diagnostic_checks_b0(active)
    else:
        ranked = legacy.rank_diagnostic_checks(active)
    hypotheses = _filter_ruled_out(ranked, state.get("ruled_out", []))[:k]
    return {
        "mode": nm,
        "ranker_version": ranker_version(nm),
        "hypotheses": hypotheses,
        "evidence": _evidence_index(context),
        "context_size": context["context_size"],
        "context": context,
        "warnings": [],
    }


def rank(
    graph_repo,
    *,
    asset_id: str | None = None,
    symptoms: list[str] | tuple[str, ...] = (),
    observations: list[str] | tuple[str, ...] = (),
    ruled_out: list[str] | tuple[str, ...] = (),
    as_of: str | datetime | None = None,
    mode: str | None = None,
    k: int = 10,
) -> dict[str, Any]:
    if not 1 <= k <= 10:
        raise ValueError("Investigation ranking supports one to ten hypotheses.")
    nm = normalize_mode(mode)
    warnings: list[str] = []
    state = {
        "symptoms": list(symptoms),
        "observations": list(observations),
        "ruled_out": list(ruled_out),
    }
    query = " ".join(
        [*(str(s).strip() for s in state["symptoms"]), *(str(o).strip() for o in state["observations"])]
    ).strip()

    if nm in _OFFLINE_MODES:
        if not query:
            warnings.append("Empty query; using mid_heuristic ranking.")
            res = _rank_mid_graph(graph_repo, asset_id, state, "mid_heuristic", k, as_of)
            res["warnings"] = warnings
            return res
        try:
            ranked, effective_mode, offline_warnings = _rank_offline_parts(
                graph_repo, asset_id, query, nm, as_of
            )
            warnings.extend(offline_warnings)
            if effective_mode != nm:
                warnings.append(
                    f"Embedder unavailable for {nm}; downgraded to {effective_mode}."
                )
        except FileNotFoundError:
            if nm == "hybrid_v2":
                live = _rank_live_graph_v2(
                    graph_repo, asset_id, query, state["ruled_out"], k, as_of=as_of
                )
                live["warnings"] = [
                    "Serving hybrid_v2 on live graph (offline SDR CSV corpus not mounted).",
                    *(live.get("warnings") or []),
                ]
                return live
            if nm in _LIVE_GRAPH_MODES:
                live = _rank_live_graph_non_heuristic(
                    graph_repo, asset_id, query, nm, state["ruled_out"], k, as_of=as_of
                )
                live["warnings"] = [
                    f"Serving {nm} on live graph (offline SDR CSV corpus not mounted)."
                ]
                return live
            warnings.append(
                f"Requested ranker {nm} is unavailable (no SDR corpus); using mid_heuristic."
            )
            result = _rank_mid_graph(
                graph_repo, asset_id, state, "mid_heuristic", k, as_of=None
            )
            result["warnings"] = warnings
            return result

        live_view = _rank_live_graph_non_heuristic(
            graph_repo,
            asset_id,
            query,
            "hybrid_rrf" if effective_mode == "hybrid_v2" else (effective_mode if effective_mode in _LIVE_GRAPH_MODES else "bm25"),
            state["ruled_out"],
            k,
            as_of=None,
        )
        use_canon = effective_mode == "hybrid_v2"
        hypotheses = _attach_breakdowns(
            _filter_ruled_out(ranked, state["ruled_out"], use_canon=use_canon)[:k],
            effective_mode,
        )
        return {
            "mode": effective_mode,
            "ranker_version": ranker_version(effective_mode),
            "hypotheses": hypotheses,
            "evidence": live_view["evidence"],
            "context_size": live_view["context_size"],
            "context": live_view["context"],
            "warnings": warnings,
        }

    return _rank_mid_graph(graph_repo, asset_id, state, nm, k, as_of)
