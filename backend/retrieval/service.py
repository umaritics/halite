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
from evaluation.bm25 import BM25Index
from evaluation.rank_b0 import rank_diagnostic_checks_b0
from evaluation.rrf import reciprocal_rank_fusion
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
}

_RANKER_VERSION = {
    "mid_heuristic": "mid_heuristic-v1-b1",
    "mid_fixed": "mid_fixed-v0-b0",
    "bm25": "bm25-v1",
    "dense": "dense-v1-fastembed",
    "hybrid_rrf": "hybrid_rrf-v1",
    "graph": "graph-v1-b4",
    "hybrid_fitted": "hybrid_fitted-v1-b6",
}

_OFFLINE_MODES = frozenset({"bm25", "dense", "hybrid_rrf", "graph", "hybrid_fitted"})
_LIVE_GRAPH_MODES = frozenset({"bm25", "graph", "hybrid_rrf"})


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


def _filter_ruled_out(ranked: list[dict], ruled_out: list[str]) -> list[dict]:
    excluded = {legacy._normalise(value) for value in ruled_out if value}
    out = [
        dict(item)
        for item in ranked
        if legacy._normalise(item.get("part_name", "")) not in excluded
    ]
    for index, item in enumerate(out, start=1):
        item["rank"] = index
    return out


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

    if nm == "bm25":
        bm25_share = score
    elif nm == "dense":
        dense_share = score
    elif nm == "graph":
        graph_share = score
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

    return {
        "bm25": round(bm25_share, 4),
        "dense": round(dense_share, 4),
        "graph": round(graph_share, 4),
        "validity_penalty": round(legacy.RANK_SUPERSEDED_PENALTY if has_sup else 0.0, 4),
    }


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

    record_ids = [str(r.get("record_id") or r.get("id") or "") for r in records if r.get("record_id") or r.get("id")]
    link_sup = link_superseded_map(graph_repo, record_ids) if record_ids and hasattr(graph_repo, "list_supersedes_links") else {}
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
) -> tuple[list[dict], str]:
    from evaluation.embeddings import EmbeddingBackend, load_or_build_corpus_matrix
    from evaluation.rank_b2 import rank_parts_bm25
    from evaluation.rank_b3 import rank_parts_embed
    from evaluation.rank_b4 import rank_parts_graph
    from evaluation.rank_b5 import rank_parts_hybrid
    from evaluation.rank_b6 import FittedWeights, DEFAULT_WEIGHTS, rank_parts_fitted

    raw_dir = _resolve_raw_dir()
    if not raw_dir:
        raise FileNotFoundError("SDR corpus not available under data/raw")
    corpus = _load_cached_corpus(raw_dir)
    tail = _asset_tail(graph_repo, asset_id)
    query_time = _parse_as_of(as_of)
    nm = normalize_mode(mode)
    if nm == "bm25":
        return rank_parts_bm25(corpus, tail, symptom_text, query_time), "bm25"
    if nm == "graph":
        return rank_parts_graph(corpus, tail, query_time), "graph"
    try:
        backend = EmbeddingBackend(kind="fastembed")
        vectors = load_or_build_corpus_matrix(corpus, _embedding_cache_dir(), backend)
    except Exception as exc:
        logger.warning("Embedder unavailable (%s) — downgrading %s to bm25", exc, nm)
        _set_downgrade(f"embedder_unavailable:{type(exc).__name__}")
        return rank_parts_bm25(corpus, tail, symptom_text, query_time), "bm25"

    _set_downgrade(None)
    if nm == "dense":
        return rank_parts_embed(corpus, vectors, backend, tail, symptom_text, query_time), "dense"
    if nm == "hybrid_rrf":
        return rank_parts_hybrid(corpus, vectors, backend, tail, symptom_text, query_time), "hybrid_rrf"
    if nm == "hybrid_fitted":
        weights_path = _embedding_cache_dir() / "b6_weights.json"
        weights = DEFAULT_WEIGHTS
        if weights_path.is_file():
            import json

            weights = FittedWeights(
                **json.loads(weights_path.read_text(encoding="utf-8"))["weights"]
            )
        return rank_parts_fitted(corpus, vectors, backend, tail, symptom_text, query_time, weights), "hybrid_fitted"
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
            ranked, effective_mode = _rank_offline_parts(graph_repo, asset_id, query, nm, as_of)
            if effective_mode != nm:
                warnings.append(
                    f"Embedder unavailable for {nm}; downgraded to {effective_mode}."
                )
        except FileNotFoundError:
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
            effective_mode if effective_mode in _LIVE_GRAPH_MODES else "bm25",
            state["ruled_out"],
            k,
            as_of=None,
        )
        hypotheses = _attach_breakdowns(
            _filter_ruled_out(ranked, state["ruled_out"])[:k],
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
