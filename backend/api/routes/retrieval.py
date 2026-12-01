"""Retrieval and ranking API (Umar vertical)."""
from __future__ import annotations

import time
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from api.deps import get_graph_repo, get_settings
from retrieval.service import (
    corpus_available,
    normalize_mode,
    rank as rank_service,
    ranker_version,
)

router = APIRouter(prefix="/retrieval", tags=["retrieval"])


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=4000)
    asset_id: Optional[str] = None
    mode: Optional[str] = None
    k: int = Field(default=20, ge=1, le=50)
    as_of: Optional[str] = None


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
    return {
        "title": "Retrieval and ranking",
        "link": "/app/search",
        "mode": mode,
        "ranker_version": ranker_version(mode),
        "corpus_loaded": corpus_available(),
        "stats": [],
    }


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
    hits = []
    for item in result.get("evidence") or []:
        hits.append(
            {
                "record_id": item.get("record_id"),
                "asset_key": item.get("asset_id") or item.get("asset_key"),
                "occurred_at": item.get("occurred_at"),
                "part_name": item.get("part_name"),
                "jasc_code": item.get("jasc_code"),
                "text": item.get("text"),
                "is_superseded": bool(item.get("is_superseded")),
                "superseded_by": item.get("superseded_by"),
                "scope": "same_aircraft"
                if req.asset_id and item.get("asset_id") == req.asset_id
                else "fleet",
            }
        )
        if len(hits) >= req.k:
            break
    return {
        "mode": result.get("mode", mode),
        "ranker_version": result.get("ranker_version", ranker_version(mode)),
        "hits": hits,
        "hypotheses": result.get("hypotheses", [])[: req.k],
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
