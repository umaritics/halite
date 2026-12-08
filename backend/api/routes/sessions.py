"""Authenticated, user-owned investigations with durable turn replay."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pydantic import BaseModel, Field, field_validator

from api.deps import get_chat_llm_service, get_graph_repo, get_rel_store, get_settings
from api.security import get_current_principal, require_llm_rate_limit
from investigation.sessions import SessionService

router = APIRouter(prefix="/sessions", tags=["sessions"])


class CreateSession(BaseModel):
    asset_id: str | None = Field(default=None, max_length=36)
    title: str | None = Field(default=None, max_length=160)

    @field_validator('title')
    @classmethod
    def clean_title(cls, value):
        return value.strip() or None if value is not None else None


class SessionAnswer(BaseModel):
    attribute: str = Field(min_length=1, max_length=80)
    value: str = Field(min_length=1, max_length=200)
    question_id: str | None = Field(default=None, max_length=36)


class TurnRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    answer: SessionAnswer | None = None
    skip_llm: bool = False

    @field_validator('message')
    @classmethod
    def nonblank_message(cls, value):
        if not value.strip():
            raise ValueError('message must not be blank')
        return value.strip()


class CloseSession(BaseModel):
    outcome_part: str | None = Field(default=None, max_length=200)
    outcome_jasc: str | None = Field(default=None, max_length=20)
    outcome_record_id: str | None = Field(default=None, max_length=120)
    outcome_note: str = Field(min_length=1, max_length=4000)

    @field_validator('outcome_part', 'outcome_jasc', 'outcome_record_id')
    @classmethod
    def clean_optional(cls, value):
        return value.strip() or None if value is not None else None

    @field_validator('outcome_note')
    @classmethod
    def nonblank_note(cls, value):
        if not value.strip():
            raise ValueError('outcome_note must not be blank')
        return value.strip()


def service(store=Depends(get_rel_store), principal=Depends(get_current_principal), settings=Depends(get_settings)):
    return SessionService(store, principal, settings=settings)


@router.get('/summary')
def summary(store=Depends(get_rel_store), principal=Depends(get_current_principal)):
    if principal.kind != 'user':
        # Preserve the prep route's empty widget for demo/service callers. No user data disclosed.
        return {'title': 'Investigation sessions', 'link': '/app/investigations', 'stats': []}
    return SessionService(store, principal).summary()


@router.get('/experiments')
def experiments(view: Literal['full', 'summary'] = 'full', principal=Depends(get_current_principal)):
    if principal.kind != 'user':
        raise HTTPException(403, 'Sign in to view the investigation research results.')
    from investigation import research_results as rr
    try:
        if view == 'summary':
            payload = rr.load_results_json_bytes(view='summary')
            return Response(content=payload, media_type='application/json', headers={'Cache-Control': 'private, no-store'})
        if rr.load_results is rr._DEFAULT_LOAD_RESULTS:
            payload = rr.load_results_json_bytes(view='full')
            return Response(content=payload, media_type='application/json', headers={'Cache-Control': 'private, no-store'})
        return JSONResponse(rr.load_results(), headers={'Cache-Control': 'private, no-store'})
    except rr.ResultsUnavailable as exc:
        raise HTTPException(503, 'Research results are unavailable; no substitute measurements were generated.') from exc


@router.post('', status_code=201)
def create_session(req: CreateSession, sessions=Depends(service), graph_repo=Depends(get_graph_repo)):
    asset_tail = None
    if req.asset_id:
        asset = next((a for a in graph_repo.list_assets_with_counts() if a['id'] == req.asset_id), None)
        if asset is None:
            raise HTTPException(404, 'Aircraft not found.')
        asset_tail = asset.get('tail_number')
    return sessions.create(asset_id=req.asset_id, asset_tail=asset_tail, title=req.title)


@router.get('')
def list_sessions(status: Literal['open', 'closed'] | None = None, mine: bool = False,
                  has_outcome: bool | None = None, cursor: str | None = Query(default=None, max_length=512),
                  limit: int = Query(default=20, ge=1, le=100), sessions=Depends(service)):
    return sessions.list(status=status, mine=mine, has_outcome=has_outcome, cursor=cursor, limit=limit)


@router.get('/{session_id}')
def get_session(session_id: str, sessions=Depends(service)):
    return sessions.get(session_id)


@router.post('/{session_id}/turns', dependencies=[Depends(require_llm_rate_limit)])
def add_turn(session_id: str, req: TurnRequest, sessions=Depends(service),
             graph_repo=Depends(get_graph_repo), groq_service=Depends(get_chat_llm_service)):
    return sessions.turn(session_id, message=req.message,
                         answer=req.answer.model_dump() if req.answer else None,
                         skip_llm=req.skip_llm,
                         graph_repo=graph_repo, groq_service=groq_service)


@router.post('/{session_id}/close')
def close_session(session_id: str, req: CloseSession, sessions=Depends(service),
                  graph_repo=Depends(get_graph_repo)):
    # Authorize before validating referenced graph IDs, avoiding an existence oracle.
    sessions.get(session_id)
    if req.outcome_record_id and graph_repo.get_service_record(req.outcome_record_id) is None:
        raise HTTPException(422, 'Outcome record was not found in the graph.')
    return sessions.close(session_id, **req.model_dump())


@router.get('/{session_id}/report', response_class=HTMLResponse)
def session_report(session_id: str, sessions=Depends(service)):
    from investigation.report import render_report
    investigation = sessions.get(session_id)
    if investigation['status'] != 'closed':
        raise HTTPException(409, 'Close the investigation before printing its outcome report.')
    return HTMLResponse(render_report(investigation), headers={'Cache-Control': 'no-store'})
