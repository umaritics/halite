"""Record integrity endpoints: summary counts, the committed calibration result and the paginated review queue.

All read-only and signed-in-user only (the parent router enforces it). The queue reads what analysis stored
and never calls a model; the decisions themselves stay on /maintenance/review-queue.
"""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from api.deps import get_graph_repo, get_rel_store
from integrity import dashboard, insights

router = APIRouter(prefix="/integrity", tags=["integrity"])


@router.get("/summary")
def summary(graph_repo=Depends(get_graph_repo)):
    return dashboard.summary(graph_repo)


@router.get("/insights")
def fleet_insights(graph_repo=Depends(get_graph_repo)):
    """Descriptive fault counts over every service record. Nothing is predicted and no model is called."""
    return insights.fleet_insights(graph_repo)


@router.get("/calibration")
def calibration(rel_store=Depends(get_rel_store)):
    """The newest committed calibration result, or {"available": false} when none exists."""
    return dashboard.calibration_result(rel_store)


@router.get("/queue")
def queue(
    cursor: str | None = None,
    limit: int = Query(default=dashboard.QUEUE_DEFAULT_LIMIT, ge=1, le=dashboard.QUEUE_MAX_LIMIT),
    sort: Literal["priority"] = "priority",
    graph_repo=Depends(get_graph_repo),
):
    """Records awaiting review, most uncertain first, with the stored prior beside each."""
    try:
        return dashboard.queue_page(graph_repo, cursor=cursor, limit=limit)
    except dashboard.BadCursor as error:
        raise HTTPException(status_code=422, detail=str(error))
