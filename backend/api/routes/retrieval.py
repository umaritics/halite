"""Retrieval and ranking API (Umar vertical)."""
from __future__ import annotations

import time
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from api.deps import get_graph_repo, get_settings
from retrieval.service import (
    build_hypothesis_breakdown,
    corpus_available,
    normalize_mode,
    rank as rank_service,
    ranker_version,
)
from services.diagnostic_retrieval import _normalise, _text_similarity

router = APIRouter(prefix="/retrieval", tags=["retrieval"])


class SearchFilters(BaseModel):
    jasc_code: Optional[str] = None
    part_name: Optional[str] = None
    scope: Optional[list[str]] = None


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=4000)
    asset_id: Optional[str] = None
    mode: Optional[str] = None
    k: int = Field(default=20, ge=1, le=50)
    as_of: Optional[str] = None
    filters: Optional[SearchFilters] = None


class RankRequest(BaseModel):
    asset_id: Optional[str] = None
    symptoms: list[str] = Field(default_factory=list)
    observations: list[str] = Field(default_factory=list)
    ruled_out: list[str] = Field(default_factory=list)
    as_of: Optional[str] = None
    mode: Optional[str] = None
    k: int = Field(default=10, ge=1, le=10)


@router.get("/summary")
def summary(settings=Depends(get_settings)):
    mode = normalize_mode(settings.RETRIEVAL_MODE)
    version = ranker_version(mode)
    has_corpus = corpus_available()
    return {
        "title": "Retrieval and ranking",
        "link": "/app/search",
        "mode": mode,
        "ranker_version": version,
        "corpus_loaded": has_corpus,
        "stats": [
            {
                "label": "Active ranker",
                "value": mode,
                "hint": version,
            },
            {
                "label": "Offline SDR corpus",
                "value": "Loaded" if has_corpus else "Live graph",
                "hint": "Offline BM25/Dense/RRF falls back to live graph when CSVs are absent",
            },
        ],
    }


def _asset_lookup(graph_repo) -> tuple[dict[str, dict], dict[str, dict]]:
    by_id: dict[str, dict] = {}
    by_tail: dict[str, dict] = {}
    if hasattr(graph_repo, "list_assets_with_counts"):
        for asset in graph_repo.list_assets_with_counts():
            aid = str(asset.get("id") or "")
            tail = _normalise(asset.get("tail_number") or "")
            if aid:
                by_id[aid] = asset
            if tail:
                by_tail[tail] = asset
    return by_id, by_tail


def _model_key(asset: dict | None) -> str:
    if not asset:
        return ""
    make = _normalise(asset.get("make") or "")
    model = _normalise(asset.get("model") or "")
    if not make and not model:
        return ""
    return f"{make}|{model}"


@router.post("/search")
def search(
    req: SearchRequest,
    graph_repo=Depends(get_graph_repo),
    settings=Depends(get_settings),
):
    mode = normalize_mode(req.mode or settings.RETRIEVAL_MODE)
    t0 = time.perf_counter()
    try:
        result = rank_service(
            graph_repo,
            asset_id=req.asset_id,
            symptoms=[req.query],
            observations=[],
            ruled_out=[],
            as_of=req.as_of,
            mode=mode,
            k=min(req.k, 10),
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    took_ms = round((time.perf_counter() - t0) * 1000, 2)

    by_id, by_tail = _asset_lookup(graph_repo)
    selected_asset = by_id.get(req.asset_id or "") or by_tail.get(_normalise(req.asset_id or ""))
    selected_tail = _normalise((selected_asset or {}).get("tail_number") or "")
    selected_model = _model_key(selected_asset)

    context = result.get("context") or {}
    history_ids = {r.get("record_id") for r in context.get("asset_history") or [] if r.get("record_id")}
    fleet_scores = {
        r.get("record_id"): float(r.get("score") or 0.0)
        for r in context.get("fleet_matches") or []
        if r.get("record_id")
    }

    filters = req.filters
    filter_jasc = _normalise(filters.jasc_code or "") if filters and filters.jasc_code else ""
    filter_part = _normalise(filters.part_name or "") if filters and filters.part_name else ""
    filter_scopes = {s.strip().lower() for s in (filters.scope or []) if s and s.strip()} if filters else set()

    hits = []
    for item in result.get("evidence") or []:
        rid = item.get("record_id")
        raw_asset_ref = str(item.get("asset_id") or item.get("asset_key") or "")
        hit_asset = by_id.get(raw_asset_ref) or by_tail.get(_normalise(raw_asset_ref))
        hit_tail = (hit_asset or {}).get("tail_number") or raw_asset_ref
        hit_uuid = (hit_asset or {}).get("id") or (raw_asset_ref if raw_asset_ref in by_id else None)

        if req.asset_id and (
            raw_asset_ref == req.asset_id
            or (selected_tail and _normalise(hit_tail) == selected_tail)
            or rid in history_ids
        ):
            scope = "same_aircraft"
        elif selected_model and _model_key(hit_asset) == selected_model:
            scope = "same_model"
        else:
            scope = "fleet"

        if filter_scopes and scope not in filter_scopes:
            continue
        if filter_jasc and not _normalise(item.get("jasc_code") or "").startswith(filter_jasc):
            continue
        if filter_part and filter_part not in _normalise(item.get("part_name") or ""):
            continue

        item_scores = item.get("scores") or {}
        part_sim = round(_text_similarity(req.query, item.get("part_name", "")), 4)
        text_sim = round(_text_similarity(req.query, item.get("text", "")), 4)
        fleet_score = round(fleet_scores.get(rid, float(item_scores.get("graph", 0.0))), 4)
        bm25_sig = round(float(item_scores.get("bm25", 0.0)), 4)
        dense_sig = round(float(item_scores.get("dense", 0.0)), 4)
        graph_sig = round(float(item_scores.get("graph", 1.0 if scope == "same_aircraft" else (0.5 if scope == "same_model" else 0.0))), 4)
        is_sup = bool(item.get("is_superseded"))
        validity_factor = 0.3 if is_sup else 1.0
        if "combined" in item_scores:
            combined = round(float(item_scores["combined"]), 4)
        else:
            combined = round(
                (fleet_score if fleet_score > 0 else max(part_sim * 0.6 + text_sim * 0.4, 0.0))
                * validity_factor,
                4,
            )

        hits.append(
            {
                "record_id": rid,
                "asset_key": hit_tail,
                "asset_uuid": hit_uuid,
                "occurred_at": item.get("occurred_at"),
                "part_name": item.get("part_name"),
                "jasc_code": item.get("jasc_code"),
                "text": item.get("text"),
                "is_superseded": is_sup,
                "superseded_by": item.get("superseded_by"),
                "scope": scope,
                "scores": {
                    "part_overlap": part_sim,
                    "text_overlap": text_sim,
                    "fleet_match": fleet_score,
                    "bm25": bm25_sig,
                    "dense": dense_sig,
                    "graph": graph_sig,
                    "validity_factor": validity_factor,
                    "combined": combined,
                },
            }
        )

    hits.sort(
        key=lambda h: (
            -float(h["scores"]["combined"]),
            bool(h["is_superseded"]),
            str(h.get("record_id") or ""),
        )
    )
    hits = hits[: req.k]
    sup_ids = {str(h.get("record_id")) for h in hits if h.get("is_superseded")}
    hyps = [
        {**h, "breakdown": build_hypothesis_breakdown(h, result.get("mode", mode), superseded_ids=sup_ids)}
        for h in (result.get("hypotheses") or [])[: req.k]
    ]

    return {
        "mode": result.get("mode", mode),
        "ranker_version": result.get("ranker_version", ranker_version(mode)),
        "hits": hits,
        "hypotheses": hyps,
        "warnings": result.get("warnings", []),
        "took_ms": took_ms,
    }


@router.post("/rank")
def rank_endpoint(
    req: RankRequest,
    graph_repo=Depends(get_graph_repo),
    settings=Depends(get_settings),
):
    if not req.symptoms and not req.observations:
        raise HTTPException(status_code=422, detail="Provide at least one symptom or observation.")
    mode = normalize_mode(req.mode or settings.RETRIEVAL_MODE)
    try:
        result = rank_service(
            graph_repo,
            asset_id=req.asset_id,
            symptoms=req.symptoms,
            observations=req.observations,
            ruled_out=req.ruled_out,
            as_of=req.as_of,
            mode=mode,
            k=req.k,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return result
