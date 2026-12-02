"""
api/routes/maintenance.py — REST API for the maintenance domain.

Prefix: /maintenance (registered in main.py as /api prefix)

Endpoints:
  POST  /api/maintenance/ingest           — ingest CSV or inline records
  POST  /api/maintenance/records          — process single record through conflict engine
  GET   /api/maintenance/assets           — list assets with record counts
  POST  /api/maintenance/assets           — register an aircraft (supervisor or admin)
  GET   /api/maintenance/assets/{id}/history — chronological history
  GET   /api/maintenance/review-queue     — needs_review records, newest first
  POST  /api/maintenance/review-queue/{id}/accept
  POST  /api/maintenance/review-queue/{id}/reject
  GET   /api/maintenance/review-queue/{id}/proposal — stored proposal, no model call
  GET   /api/domains                      — registered domains for frontend switcher
"""
import datetime
import logging
import os
import time
from pathlib import Path
from typing import Any, Literal

from starlette.concurrency import run_in_threadpool
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from pydantic import BaseModel, Field, field_validator

from agents.maintenance_agent import MaintenanceAgent
from api.deps import get_graph_repo, get_groq_service, get_rel_store, get_settings
from api.security import (
    AuthPrincipal,
    get_client_ip,
    require_llm_rate_limit,
    require_ops_or_admin,
    require_roles,
)
from domains.registry import list_domains
from integrity import apply, intake
from integrity.proposal import pin_recomputed_prior, stored_proposal
from integrity.timeutil import parse_occurred
from services.conflict_engine import MAINT_CONFIDENCE_THRESHOLD, process_record
from services.analysis_state import normalize_analysis_for_api
from services.analysis_budget import BudgetExhausted, DailyBudgetManager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/maintenance", tags=["maintenance"])
domains_router = APIRouter(tags=["domains"])


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------

class IngestRequest(BaseModel):
    csv_path: str | None = None
    limit: int | None = Field(default=None, gt=0)


class RecordProcessRequest(BaseModel):
    record_id: str | None = None
    tail_number: str | None = None
    date: str | None = None
    part_name: str | None = None
    condition: str | None = None
    location: str | None = None
    jasc_code: str | None = None
    discrepancy: str | None = None
    threshold: float | None = Field(default=None, ge=0.0, le=1.0)


class ReviewActionRequest(BaseModel):
    note: str | None = None


class RejectActionRequest(BaseModel):
    note: str = Field(min_length=1)  # required for rejection

    @field_validator("note")
    @classmethod
    def note_must_explain_rejection(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("rejection note must not be blank")
        return value


class AssetCreateRequest(BaseModel):
    tail_number: str
    make: str = ""
    model: str = ""
    serial_number: str = ""

    @field_validator("tail_number")
    @classmethod
    def tail_number_is_one_token(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("tail_number must not be blank")
        if any(ch.isspace() for ch in value):
            raise ValueError("tail_number must not contain spaces")
        return value

    @field_validator("make", "model", "serial_number", mode="before")
    @classmethod
    def optional_text(cls, value):
        return value.strip() if isinstance(value, str) else ("" if value is None else value)


class AnalysisRunRequest(BaseModel):
    batch_size: int = Field(default=10, ge=1, le=25)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_maintenance_adapter():
    from domains.registry import get_adapter
    return get_adapter("maintenance")


def _analysis_budget(settings) -> DailyBudgetManager:
    state_file = settings.MAINT_BUDGET_STATE_FILE or str(
        Path(settings.MAINT_DATA_DIR) / "analysis_budget.json"
    )
    return DailyBudgetManager(
        state_file,
        request_limit=settings.MAINT_DAILY_REQUEST_LIMIT,
        token_limit=settings.MAINT_DAILY_TOKEN_LIMIT,
        utilization=settings.MAINT_BUDGET_UTILIZATION,
        token_reserve=settings.MAINT_BUDGET_TOKEN_RESERVE,
    )


def _resolve_safe_csv_path(raw_path: str | None, settings) -> Path:
    """
    Restrict server-side CSV ingest strictly to `MAINT_DATA_DIR` or `tests/fixtures`
    so callers cannot traverse the host/container filesystem (`../../.env`, `/etc/*`).
    """
    backend_root = Path(__file__).resolve().parents[2]
    data_root = Path(settings.MAINT_DATA_DIR)
    if not data_root.is_absolute():
        data_root = (Path.cwd() / data_root).resolve()
    else:
        data_root = data_root.resolve()

    allowed_roots = (
        data_root,
        (backend_root / "data").resolve(),
        (backend_root / "tests" / "fixtures").resolve(),
    )

    candidate = (
        Path(raw_path)
        if raw_path
        else data_root / "processed" / "sdr_poc_corpus.csv"
    )
    if not candidate.is_absolute():
        candidate = (Path.cwd() / candidate).resolve()
    else:
        candidate = candidate.resolve()

    if candidate.suffix.lower() != ".csv" or not any(
        candidate.is_relative_to(root) for root in allowed_roots
    ):
        raise HTTPException(
            status_code=400,
            detail="csv_path must reference a .csv file inside the configured data or fixtures directory.",
        )

    return candidate


# ---------------------------------------------------------------------------
# POST /api/maintenance/ingest
# ---------------------------------------------------------------------------

@router.post("/ingest")
def maintenance_ingest(
    body: IngestRequest | None = None,
    graph_repo=Depends(get_graph_repo),
    settings=Depends(get_settings),
):
    """
    Ingest FAA SDR records from a server-side CSV file inside `MAINT_DATA_DIR`
    or `tests/fixtures`.

    Body (JSON): {"csv_path": str, "limit": int | None}

    Returns real counts from the ingestion run.
    """
    if body is None:
        body = IngestRequest()

    resolved_csv = _resolve_safe_csv_path(body.csv_path, settings)
    if not resolved_csv.is_file():
        raise HTTPException(
            status_code=404,
            detail=f"CSV file not found: {resolved_csv.name}. Run scripts/fetch_sdr_data.py first.",
        )

    payload: dict[str, Any] = {"csv_path": str(resolved_csv)}
    if body.limit is not None:
        payload["limit"] = body.limit

    agent = MaintenanceAgent(graph_repo, None)
    result = agent.run(payload)
    logger.info("Maintenance ingest: %s", result)
    return result


# ---------------------------------------------------------------------------
# POST /api/maintenance/ingest (multipart upload)
# ---------------------------------------------------------------------------

@router.post("/ingest/upload")
async def maintenance_ingest_upload(
    file: UploadFile = File(...),
    graph_repo=Depends(get_graph_repo),
    settings=Depends(get_settings),
):
    """Upload a CSV file and ingest it directly."""
    import tempfile
    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(413, f"File exceeds {settings.MAX_UPLOAD_MB}MB")

    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        agent = MaintenanceAgent(graph_repo, None)
        result = agent.run({"csv_path": tmp_path})
    finally:
        os.unlink(tmp_path)

    return result


# ---------------------------------------------------------------------------
# GET /api/maintenance/records/{record_id} — read-only detail
# ---------------------------------------------------------------------------

@router.get("/records")
def list_records(
    asset_id: str | None = None,
    q: str | None = None,
    status: str | None = None,
    analysis_state: str | None = None,
    part: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    sort: Literal["occurred_at_desc", "occurred_at_asc", "record_id_asc", "record_id_desc"] = "occurred_at_desc",
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    graph_repo=Depends(get_graph_repo),
):
    """Fleet-wide record list with store-level filtering and pagination."""
    page = graph_repo.list_service_records_page(
        asset_id=asset_id, q=q, status=status, analysis_state=analysis_state,
        part=part, date_from=date_from, date_to=date_to, sort=sort,
        limit=limit, offset=offset,
    )
    page["items"] = [normalize_analysis_for_api(record) for record in page["items"]]
    return page


@router.get("/records/{record_id}", dependencies=[Depends(require_llm_rate_limit)])
def get_single_record(
    record_id: str,
    graph_repo=Depends(get_graph_repo),
    groq_service=Depends(get_groq_service),
    settings=Depends(get_settings),
):
    """
    Read-only fetch of a single record's conflict details. 
    Runs the engine in dry_run mode to fetch classification without mutating the graph.
    """
    adapter = _get_maintenance_adapter()
    try:
        result = process_record(
            graph_repo, groq_service, adapter, record_id,
            threshold=settings.MAINT_CONFIDENCE_THRESHOLD,
            allow_stub=False,
            dry_run=True
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    return result


# ---------------------------------------------------------------------------
# POST /api/maintenance/records — single record through conflict engine
# ---------------------------------------------------------------------------

@router.post("/records", dependencies=[Depends(require_llm_rate_limit)])
def process_single_record(
    body: RecordProcessRequest,
    request: Request,
    graph_repo=Depends(get_graph_repo),
    groq_service=Depends(get_groq_service),
    settings=Depends(get_settings),
    rel_store=Depends(get_rel_store),
):
    """
    Run conflict detection on an already-ingested record, or ingest and process a new one.
    """
    adapter = _get_maintenance_adapter()
    threshold = body.threshold if body.threshold is not None else settings.MAINT_CONFIDENCE_THRESHOLD

    record_id = body.record_id
    if body.tail_number:
        if not record_id:
            record_id = f"DEMO{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}"

        # The form sends an ISO date and the importer reads MM/DD/YYYY; without this the record was
        # skipped as a bad date and the request failed with "not found".
        occurred = parse_occurred(body.date)
        if occurred is None:
            raise HTTPException(status_code=422, detail="date must be YYYY-MM-DD or MM/DD/YYYY")

        # Inline ingestion. A report typed in now is known from now: that is its submission time.
        raw = {
            "OperatorControlNumber": record_id,
            "RegistryNNumber": body.tail_number,
            "DifficultyDate": occurred.strftime("%m/%d/%Y"),
            "SubmissionDate": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "PartName": body.part_name,
            "PartCondition": body.condition,
            "PartLocation": body.location,
            "JASCCode": body.jasc_code,
            "Discrepancy": body.discrepancy
        }
        agent = MaintenanceAgent(graph_repo, None)
        agent.run({"records": [raw]})

    if not record_id:
        raise HTTPException(status_code=422, detail="record_id is required if not providing a full record")

    try:
        result = process_record(
            graph_repo, groq_service, adapter, record_id,
            threshold=threshold, allow_stub=False,
            audit=_audit_writer(rel_store, request),
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    return result


# ---------------------------------------------------------------------------
# POST /api/maintenance/intake/extract — free text or PDF to the twelve fields (writes nothing)
# ---------------------------------------------------------------------------

INTAKE_MAX_BYTES = 2 * 1024 * 1024


@router.post("/intake/extract", dependencies=[Depends(require_llm_rate_limit)])
async def intake_extract(
    text: str | None = Form(default=None),
    file: UploadFile | None = File(default=None),
    graph_repo=Depends(get_graph_repo),
    groq_service=Depends(get_groq_service),
):
    """Read the twelve corpus fields out of a pasted report or a text PDF and say how far to trust each.

    The user confirms in a form; the form then calls POST /maintenance/records. This route stores nothing.
    """
    source = "text"
    if file is not None and file.filename:
        data = await file.read()
        if len(data) > INTAKE_MAX_BYTES:
            raise HTTPException(413, "File exceeds 2MB")
        name = file.filename.lower()
        if data[:5] == b"%PDF-" or name.endswith(".pdf"):
            source = "pdf"
            try:
                body = intake.pdf_text(data)
            except intake.PdfSupportMissing as exc:
                raise HTTPException(503, str(exc))
            except ValueError as exc:  # includes ScannedPdfError
                raise HTTPException(422, str(exc))
        elif name.endswith(".txt"):
            source = "txt"
            body = data.decode("utf-8", errors="replace")
        else:
            raise HTTPException(415, "Upload a .pdf or .txt file, or paste the text")
    elif text is not None:
        if len(text.encode("utf-8")) > INTAKE_MAX_BYTES:
            raise HTTPException(413, "Text exceeds 2MB")
        body = text
    else:
        raise HTTPException(422, "Provide text or a .pdf/.txt file")
    if not body.strip():
        raise HTTPException(422, "The report is empty")
    if not getattr(groq_service, "is_live", False):
        raise HTTPException(503, "No live model is configured for extraction")

    # The graph read and the model call block; run them off the event loop so other requests keep flowing.
    known_jasc, known_parts = await run_in_threadpool(intake.known_vocabulary, graph_repo)
    try:
        result = await run_in_threadpool(
            intake.extract_fields, body, groq_service, known_jasc=known_jasc, known_parts=known_parts,
        )
    except RuntimeError as exc:
        raise HTTPException(503, str(exc))
    return {
        "source": source,
        "chars": len(body),
        "truncated": len(body) > intake.MAX_PROMPT_CHARS,
        "fields": result["fields"],
        "stored_by_form": list(intake.STORED_BY_FORM),
        "model_output": result["raw"],
    }


# ---------------------------------------------------------------------------
# GET /api/maintenance/assets
# ---------------------------------------------------------------------------

@router.get("/assets")
def list_assets(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    q: str | None = Query(default=None, description="Case-insensitive tail_number substring"),
    sort: str = Query(default="tail", pattern="^(tail|count)$"),
    graph_repo=Depends(get_graph_repo),
):
    """Paginated Asset list with record counts (projected fields only)."""
    page = graph_repo.list_assets_page(limit=limit, offset=offset, q=q, sort=sort)
    return {
        "items": page["items"],
        "total": page["total"],
        "limit": page["limit"],
        "offset": page["offset"],
    }


# ---------------------------------------------------------------------------
# POST /api/maintenance/assets
# ---------------------------------------------------------------------------

@router.post("/assets", status_code=201)
def register_asset(
    body: AssetCreateRequest,
    request: Request,
    principal: AuthPrincipal = Depends(require_roles("supervisor", "admin")),
    graph_repo=Depends(get_graph_repo),
    rel_store=Depends(get_rel_store),
):
    """Register an aircraft. 409 when the tail number is already registered. Requires supervisor or admin role."""
    if graph_repo.get_asset_by_tail(body.tail_number):
        raise HTTPException(status_code=409, detail=f"Aircraft {body.tail_number!r} is already registered")
    asset = graph_repo.find_or_create_asset(
        body.tail_number,
        {"make": body.make, "model": body.model, "serial_number": body.serial_number},
    )
    _write_audit(
        rel_store, request, principal, "maintenance.asset.registered", asset.get("id") or body.tail_number,
        {"tail_number": body.tail_number, "make": body.make, "model": body.model}, target_type="asset",
    )
    return asset


# ---------------------------------------------------------------------------
# GET /api/maintenance/assets/{asset_id}/history
# ---------------------------------------------------------------------------

@router.get("/assets/{asset_id}/history")
def asset_history(asset_id: str, graph_repo=Depends(get_graph_repo)):
    """Chronological history for a specific asset (ascending by occurred_at)."""
    history = graph_repo.list_asset_history(asset_id, limit=200)
    if not history:
        # Try to find the asset to give a better error
        if graph_repo.is_memory:
            asset = graph_repo.store._get_node(asset_id)
        else:
            rows = graph_repo.store.run_query(
                "MATCH (a:Asset {id: $id}) RETURN a", {"id": asset_id}
            )
            asset = dict(rows[0]["a"]) if rows else None

        if asset is None:
            raise HTTPException(status_code=404, detail=f"Asset {asset_id!r} not found")

    return {
        "asset_id": asset_id,
        "records": [normalize_analysis_for_api(record) for record in history],
        "count": len(history),
    }


# ---------------------------------------------------------------------------
# GET /api/maintenance/review-queue
# ---------------------------------------------------------------------------

@router.get("/review-queue")
def review_queue(graph_repo=Depends(get_graph_repo)):
    """Records requiring human review (status=needs_review), newest first."""
    records = graph_repo.list_service_records(status="needs_review")
    # Newest first by occurred_at
    records.sort(key=lambda r: r.get("occurred_at", ""), reverse=True)
    return records


@router.get("/review-queue/count")
def review_queue_count(graph_repo=Depends(get_graph_repo)):
    """Fast count of needs_review records for the sidebar badge (no node payloads)."""
    count = (
        graph_repo.count_needs_review()
        if hasattr(graph_repo, "count_needs_review")
        else len(graph_repo.list_service_records(status="needs_review"))
    )
    return {"count": count}


@router.get("/analysis/status")
def analysis_status(graph_repo=Depends(get_graph_repo)):
    """Return live conflict-analysis coverage from stored record metadata."""
    return graph_repo.analysis_status()


@router.post("/analysis/run")
def run_analysis_batch(
    request: Request,
    body: AnalysisRunRequest | None = None,
    _: None = Depends(require_ops_or_admin),
    graph_repo=Depends(get_graph_repo),
    groq_service=Depends(get_groq_service),
    settings=Depends(get_settings),
    rel_store=Depends(get_rel_store),
):
    """Process the next bounded chronological batch of unscored records."""
    if not groq_service.is_live:
        raise HTTPException(status_code=503, detail="A live LLM is required for conflict analysis.")
    body = body or AnalysisRunRequest()
    before = graph_repo.analysis_status()
    page = graph_repo.list_service_records_page(
        analysis_state="unscored", sort="occurred_at_asc",
        limit=body.batch_size, offset=0,
    )
    adapter = _get_maintenance_adapter()
    budget = _analysis_budget(settings)
    audit = _audit_writer(rel_store, request)
    results = []
    model_records = 0
    screen_records = 0
    stopped_reason = None
    for record in page["items"]:
        record_id = record["record_id"]
        last_error = None
        for attempt in range(3):
            try:
                result = process_record(
                    graph_repo, groq_service, adapter, record_id,
                    threshold=settings.MAINT_CONFIDENCE_THRESHOLD,
                    allow_stub=False,
                    analysis_mode=settings.MAINT_ANALYSIS_MODE,
                    budget_manager=budget,
                    audit=audit,
                )
                if result.get("analysis_method") in ("llm", "llm-escalated"):
                    model_records += 1
                elif result.get("analysis_method") == "screen":
                    screen_records += 1
                results.append({
                    "record_id": record_id,
                    "analysis_state": "needs_review" if result["status_applied"] == "needs_review" else "scored",
                    "classification_label": (result.get("classification") or {}).get("label"),
                    "confidence": result.get("confidence"),
                    "candidates_considered": result.get("candidates_considered", 0),
                    "analysis_method": result.get("analysis_method"),
                })
                last_error = None
                break
            except BudgetExhausted as exc:
                stopped_reason = exc.stopped_reason
                last_error = None
                break
            except RuntimeError as exc:
                last_error = exc
                if "429" not in str(exc) and "rate limit" not in str(exc).lower():
                    break
                if attempt < 2:
                    time.sleep(0.5 * (attempt + 1))
        if stopped_reason:
            break
        if last_error is not None:
            raise HTTPException(status_code=503, detail=f"Analysis stopped at {record_id}: {last_error}")
    after = graph_repo.analysis_status()
    return {
        "batch_size": body.batch_size,
        "processed": len(results),
        "model_records": model_records,
        "screen_records": screen_records,
        "no_candidate_records": sum(
            result["classification_label"] == "no_candidates" for result in results
        ),
        "stopped_reason": stopped_reason,
        "budget_remaining": budget.snapshot(groq_service.model),
        "remaining_unscored": after["unscored"],
        "before": before,
        "after": after,
        "results": results,
    }


@router.get("/corrections")
def corrections(
    asset_id: str | None = None,
    component_changed: bool | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    graph_repo=Depends(get_graph_repo),
):
    return graph_repo.list_corrections_page(
        asset_id=asset_id, component_changed=component_changed,
        date_from=date_from, date_to=date_to, limit=limit, offset=offset,
    )


def _write_audit(
    rel_store, request: Request, principal: AuthPrincipal | None, action: str, record_id: str, metadata: dict,
    target_type: str = "service_record",
) -> None:
    """Best-effort audit event: a failure is logged and never fails the request."""
    if rel_store is None or not rel_store.is_available:
        return
    from services.auth_service import record_audit_event

    try:
        with rel_store.session_scope() as db:
            record_audit_event(
                db,
                action=action,
                organization_id=getattr(principal, "organization_id", None),
                actor_user_id=principal.user_id if principal and principal.kind == "user" else None,
                actor_email=getattr(principal, "email", None),
                actor_role=getattr(principal, "role", None),
                target_type=target_type,
                target_id=record_id,
                metadata=metadata,
                ip_address=get_client_ip(request),
            )
    except Exception as exc:
        logger.warning("Failed to persist audit event %s for %s: %s", action, record_id, exc)


def _audit_writer(rel_store, request: Request):
    """The audit(action, record_id, metadata) callable the integrity code is given."""
    principal = getattr(request.state, "principal", None)

    def audit(action: str, record_id: str, metadata: dict) -> None:
        _write_audit(rel_store, request, principal, action, record_id, metadata)

    return audit


def _record_review_decision(
    rel_store, record_id: str, prior_record_id: str | None, decision: str, note: str,
    principal: AuthPrincipal, record: dict,
) -> None:
    """Best-effort review_decisions row with the model's view at the time of the decision."""
    if rel_store is None or not rel_store.is_available:
        return
    from db.models.integrity import ReviewDecision

    model_p = record.get("integrity_p")
    try:
        with rel_store.session_scope() as db:
            db.add(ReviewDecision(
                record_id=record_id,
                prior_record_id=prior_record_id,
                decision=decision,
                note=note,
                reviewer_id=principal.user_id or "",
                reviewer_role=principal.role,
                model_p=model_p if model_p is not None else record.get("confidence"),
                model_version=record.get("integrity_model_version") or "",
            ))
    except Exception as exc:
        logger.warning("Failed to persist review decision for %s: %s", record_id, exc)


def _reviewer(principal: AuthPrincipal) -> dict:
    return {
        "id": principal.user_id or "",
        "name": principal.full_name,
        "email": principal.email or "",
        "role": principal.role,
    }


def _decide(
    decision: str, record_id: str, note: str, request: Request, principal: AuthPrincipal,
    graph_repo, rel_store,
) -> dict:
    """Shared body of accept and reject: guard, apply to the graph, then record the decision."""
    sr = graph_repo.get_service_record(record_id)
    if sr is None:
        raise HTTPException(status_code=404, detail=f"Record {record_id!r} not found")
    prev_status = sr.get("status")
    verb = "accept" if decision == "accepted" else "reject"
    if prev_status not in ("needs_review", "auto_accepted"):
        raise HTTPException(
            status_code=409,
            detail=f"Record {record_id!r} is in status '{prev_status}', cannot {verb}",
        )
    sr = pin_recomputed_prior(graph_repo, sr)
    decide = apply.accept_proposal if decision == "accepted" else apply.reject_proposal
    # The reviewer is the actor on the link and prior-status events their decision causes.
    def audit(action: str, target_id: str, metadata: dict) -> None:
        _write_audit(rel_store, request, principal, action, target_id, metadata)

    outcome = decide(graph_repo, record_id, reviewer=_reviewer(principal), note=note, audit=audit)
    _record_review_decision(rel_store, record_id, outcome["prior_record_id"], decision, note, principal, sr)
    _write_audit(
        rel_store, request, principal, f"maintenance.review.{decision}", record_id,
        {
            "previous_status": prev_status, "note": note,
            "prior_record_id": outcome["prior_record_id"], "link": outcome["link"],
        },
    )
    logger.info("Record %r %s by %s (%s). Note: %r", record_id, decision, principal.email or principal.user_id, principal.role, note)
    return {
        "record_id": record_id, "status": decision, "record": outcome["record"],
        "prior_record_id": outcome["prior_record_id"], "link": outcome["link"],
    }


# ---------------------------------------------------------------------------
# POST /api/maintenance/review-queue/{record_id}/accept
# ---------------------------------------------------------------------------

@router.post("/review-queue/{record_id}/accept")
def accept_record(
    record_id: str,
    request: Request,
    body: ReviewActionRequest | None = None,
    principal: AuthPrincipal = Depends(require_roles("supervisor", "admin")),
    graph_repo=Depends(get_graph_repo),
    rel_store=Depends(get_rel_store),
):
    """Accept a queued record (status → accepted); a supersession becomes a link. Requires supervisor or admin role."""
    note = (body.note if body else None) or ""
    return _decide("accepted", record_id, note, request, principal, graph_repo, rel_store)


# ---------------------------------------------------------------------------
# POST /api/maintenance/review-queue/{record_id}/reject
# ---------------------------------------------------------------------------

@router.post("/review-queue/{record_id}/reject")
def reject_record(
    record_id: str,
    body: RejectActionRequest,
    request: Request,
    principal: AuthPrincipal = Depends(require_roles("supervisor", "admin")),
    graph_repo=Depends(get_graph_repo),
    rel_store=Depends(get_rel_store),
):
    """Reject a queued record (status → rejected), remove its link and never propose the pair again. Note is required. Requires supervisor or admin role."""
    return _decide("rejected", record_id, body.note, request, principal, graph_repo, rel_store)


# ---------------------------------------------------------------------------
# GET /api/maintenance/review-queue/{record_id}/proposal
# ---------------------------------------------------------------------------

@router.get("/review-queue/{record_id}/proposal")
def review_proposal(record_id: str, graph_repo=Depends(get_graph_repo)):
    """The stored proposal for the review screen. Reads the graph only; no model is called."""
    proposal = stored_proposal(graph_repo, record_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail=f"Record {record_id!r} not found")
    return proposal


# ---------------------------------------------------------------------------
# GET /api/domains
# ---------------------------------------------------------------------------

@domains_router.get("/domains")
def get_domains():
    """Return all registered domain descriptors for the frontend switcher."""
    return list_domains()
