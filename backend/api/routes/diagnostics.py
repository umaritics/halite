"""
backend/api/routes/diagnostics.py

G3: Diagnostic endpoints for the maintenance domain.

Routes:
  POST /api/maintenance/diagnose  — ranked inspection order with citations
  POST /api/maintenance/chat      — grounded conversational reply

Hard requirements:
  - Citations are mandatory. Every record_id in LLM output must exist in graph.
    Non-existent IDs are dropped with a flag.
  - Fail loud: raise if groq_service.is_live is False (unless cache hit exists).
  - Cache: keyed on (asset_id, normalised_symptom, model) in backend/data/maintenance/diag_cache.json
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import threading
import time
import tempfile
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from api.deps import get_chat_llm_service, get_graph_repo, get_settings
from api.security import require_llm_rate_limit
from integrity.validity import superseded_by
from services.citation_validation import validate_citations
from investigation.grounding_runtime import annotate_diagnose, load_configuration
from investigation.beliefs import score_beliefs
from investigation.policy import decide
from investigation.prose import (
    MAX_REPLY_TOKENS,
    MAX_RICH_REPLY_TOKENS,
    build_reply_prompt,
    build_rich_reply_prompt,
)
from investigation.ranker_port import (
    build_diagnostic_context,
    build_copilot_context,
    rank as rank_via_port,
    ranking_delta,
)
from retrieval.service import (
    normalize_mode,
    rank as rank_service,
    rank_checks_from_context,
    ranker_version,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/maintenance",
    tags=["diagnostics"],
    dependencies=[Depends(require_llm_rate_limit)],
)


# ---------------------------------------------------------------------------
# Request / response models
# ---------------------------------------------------------------------------

class DiagnoseRequest(BaseModel):
    asset_id: str
    symptom_text: str
    allow_degraded: bool = False
    skip_llm: bool = False


class ChatRequest(BaseModel):
    message: str
    asset_id: Optional[str] = None
    history: Optional[list[dict]] = None


class CaseState(BaseModel):
    symptoms: list[str] = Field(default_factory=list)
    observations: list[str] = Field(default_factory=list)
    checks_done: list[str] = Field(default_factory=list)
    ruled_out: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)


class CopilotTurnRequest(BaseModel):
    session_id: Optional[str] = None
    asset_id: Optional[str] = None
    message: str = Field(min_length=1, max_length=4000)
    case_state: Optional[CaseState] = None
    skip_llm: bool = False

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("message must not be blank")
        return value


# ---------------------------------------------------------------------------
# Cache helpers (reuse pattern from conflict_engine.py)
# ---------------------------------------------------------------------------

MAX_DIAG_CACHE_ENTRIES = 256
_DIAG_CACHE_LOCK = threading.Lock()
_DIAG_CACHE_MEM: dict[str, dict] = {}
_DIAG_CACHE_STAT: dict[str, tuple[int, int]] = {}


def _cache_path() -> Path:
    from config import settings
    return Path(settings.MAINT_DATA_DIR) / "diag_cache" / "cache.json"


def _cache_key(asset_id: str, symptom: str, model: str, *, record_count: int = 0,
               ranker_mode: str = "mid_heuristic", context: dict | None = None) -> str:
    normalised = re.sub(r"\s+", " ", symptom.strip().lower())
    from investigation.prompts import PROMPT_VERSION
    fingerprint = json.dumps(context or {}, sort_keys=True, default=str)
    raw = f"{asset_id}|{normalised}|{model}|{record_count}|{ranker_mode}|{PROMPT_VERSION}|{fingerprint}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def _load_cache() -> dict:
    p = _cache_path()
    key = str(p)
    try:
        st = p.stat()
    except OSError:
        return {}
    sig = (st.st_mtime_ns, st.st_size)
    with _DIAG_CACHE_LOCK:
        if _DIAG_CACHE_STAT.get(key) == sig and key in _DIAG_CACHE_MEM:
            return dict(_DIAG_CACHE_MEM[key])
    try:
        with open(p, encoding="utf-8") as f:
            payload = json.load(f)
            if isinstance(payload, dict):
                with _DIAG_CACHE_LOCK:
                    _DIAG_CACHE_MEM[key] = payload
                    _DIAG_CACHE_STAT[key] = sig
                return dict(payload)
    except Exception:
        pass
    return {}


def _save_cache(cache: dict) -> None:
    p = _cache_path()
    key = str(p)
    trimmed = dict(cache)
    while len(trimmed) > MAX_DIAG_CACHE_ENTRIES:
        trimmed.pop(next(iter(trimmed)))
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        with _DIAG_CACHE_LOCK:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=p.parent, delete=False) as f:
                temporary = Path(f.name)
                json.dump(trimmed, f, separators=(",", ":"))
            temporary.replace(p)
            try:
                st = p.stat()
                _DIAG_CACHE_MEM[key] = trimmed
                _DIAG_CACHE_STAT[key] = (st.st_mtime_ns, st.st_size)
            except OSError:
                pass
    except OSError as exc:
        logger.warning("Diagnostic cache unavailable; continuing without persistence: %s", exc)


def _build_prompt(context: dict, ranked: list[dict], *, is_rich: bool = False) -> str:
    """Build the LLM prompt from graph context + pre-computed ranking."""
    asset_id = context["asset_id"]
    symptom = context["symptom_text"]
    n_asset = context["context_size"]["asset_records"]
    n_fleet = context["context_size"]["fleet_records"]
    n_assets = context["context_size"]["fleet_assets"]

    ranked_str = "\n".join(
        f"  {r['rank']}. {r['part_name']} "
        f"(evidence_count={r['evidence_count']}, "
        f"record_ids={r['evidence_record_ids'][:3]})"
        for r in ranked[:5]
    )

    excerpt_len = 240 if is_rich else 80
    fleet_str = "\n".join(
        f"  [{r['record_id']}] {r.get('part_name','')} "
        f"- {r.get('text','')[:excerpt_len]} "
        f"({'SUPERSEDED' if r.get('is_superseded') else 'active'})"
        for r in context["fleet_matches"][:5]
    )

    history_str = "\n".join(
        f"  [{r['record_id']}] {r.get('occurred_at','')} "
        f"{r.get('part_name','')} "
        + (f"- {r.get('text','')[:excerpt_len]} " if is_rich else "")
        + f"({'SUPERSEDED' if r.get('is_superseded') else r.get('status','')})"
        for r in context["asset_history"][:5]
    )

    length_guidance = (
        "Write a clear, practical 130-220 word engineering breakdown explaining why the symptom points "
        "to the top ranked component(s) and listing concrete inspection steps grounded in the narratives."
        if is_rich
        else "Keep the entire explanation at most 60 words; do not invent causes or procedures."
    )

    return (
        f"You are a maintenance diagnostic assistant. A technician has reported:\n"
        f'Symptom: "{symptom}"\n'
        f"Asset: {asset_id}\n\n"
        f"The graph has pre-ranked the most likely components:\n{ranked_str}\n\n"
        f"Recent asset history (newest first):\n{history_str}\n\n"
        f"Fleet-wide matches from {n_assets} other aircraft:\n{fleet_str}\n\n"
        f"CONTEXT: Answered from {n_asset} records on this asset and "
        f"{n_fleet} fleet-wide matches across {n_assets} assets.\n\n"
        f"Instructions:\n"
        f"1. Explain WHY each component is ranked there, "
        f"citing ONLY record IDs from the lists above directly before punctuation.\n"
        f"{length_guidance}\n"
        f"2. Highlight any fleet cases that provide rare prior evidence.\n"
        f"3. Mark clearly any superseded records — do not recommend acting on them.\n"
        f"4. Do NOT invent record IDs. Use ONLY the IDs provided above.\n"
        f"5. Return at most two rare_cases and two short warnings. Respond in JSON: "
        f'{{"explanation": "...", "rare_cases": ["record_id", ...], '
        f'"warnings": ["..."]}}'
    )


_CASE_FIELDS = ("symptoms", "observations", "checks_done", "ruled_out", "open_questions")


def _dedupe_strings(values: list, limit: int = 30) -> list[str]:
    seen = set()
    result = []
    for value in values:
        text = str(value).strip()
        key = text.casefold()
        if text and key not in seen:
            seen.add(key)
            result.append(text)
        if len(result) >= limit:
            break
    return result


def _normalise_case_state(value: dict | None) -> dict:
    value = value or {}
    return {field: _dedupe_strings(value.get(field, [])) for field in _CASE_FIELDS}


def _parse_json_object(raw: str) -> dict:
    cleaned = re.sub(r"^```[a-z]*\n?", "", (raw or "").strip(), flags=re.MULTILINE)
    cleaned = re.sub(r"```$", "", cleaned.strip())
    parsed = json.loads(cleaned, strict=False)
    if not isinstance(parsed, dict):
        raise ValueError("model response was not a JSON object")
    return parsed


def _extract_case_facts(groq_service, current: dict, message: str) -> tuple[dict, list[str]]:
    """Extract only new facts, with a deterministic raw-text fallback."""
    warnings = []
    prompt = (
        "Extract NEW maintenance case facts from the technician message. "
        "Return strict JSON with exactly these string-array keys: symptoms, observations, "
        "checks_done, ruled_out, open_questions. Do not repeat facts already in CURRENT_STATE.\n"
        f"CURRENT_STATE: {json.dumps(current, ensure_ascii=False)}\n"
        f"MESSAGE: {message}"
    )
    try:
        raw = groq_service.chat(
            [{"role": "user", "content": prompt}],
            system_prompt="Return only strict JSON. Do not add markdown.",
            max_tokens=2048 if getattr(groq_service, "is_rich_chat", False) else 1200,
            json_mode=True,
        )
        parsed = _parse_json_object(raw)
        additions = {}
        for field in _CASE_FIELDS:
            value = parsed.get(field, [])
            if isinstance(value, str):
                # Models occasionally emit a bare string for an array field;
                # keep the content rather than discarding the extraction.
                value = [value] if value.strip() else []
            if value is None:
                value = []
            if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
                raise ValueError(f"invalid case-state field: {field}")
            additions[field] = _dedupe_strings(value)
        return additions, warnings
    except (ValueError, TypeError, json.JSONDecodeError) as exc:
        warnings.append(f"Case extraction failed validation; the raw message was retained: {exc}")
        return {
            "symptoms": [message],
            "observations": [],
            "checks_done": [],
            "ruled_out": [],
            "open_questions": [],
        }, warnings


def _merge_case_state(current: dict, additions: dict) -> dict:
    return {
        field: _dedupe_strings([*current.get(field, []), *additions.get(field, [])])
        for field in _CASE_FIELDS
    }


def _asset_exists(graph_repo, asset_id: str) -> bool:
    return any(str(asset.get("id")) == asset_id for asset in graph_repo.list_assets_with_counts())


def _link_superseded_ids(graph_repo, record_ids: list[str]) -> set[str]:
    """Read authoritative SUPERSEDES links via integrity.validity when available."""
    if not record_ids or graph_repo is None or not hasattr(graph_repo, "list_supersedes_links"):
        return set()
    return set(superseded_by(graph_repo, record_ids).keys())


def _is_record_superseded(record: dict, link_superseded_ids: set[str] | None = None) -> bool:
    rid = str(record.get("record_id", record.get("id", "")))
    if link_superseded_ids and rid in link_superseded_ids:
        return True
    if bool(record.get("is_superseded")) or bool((record.get("corrected_by") or {}).get("record_id")):
        return True
    return record.get("status") == "superseded"


def _record_evidence(record: dict, *, link_superseded_ids: set[str] | None = None) -> dict:
    status = record.get("status", "")
    return {
        "record_id": str(record.get("record_id", record.get("id", ""))),
        "asset_id": record.get("asset_id") or record.get("asset_key") or "",
        "occurred_at": record.get("occurred_at", ""),
        "part_name": record.get("part_name", ""),
        "status": status,
        "is_superseded": _is_record_superseded(record, link_superseded_ids),
        "text": record.get("text", ""),
    }


def _collect_evidence(
    context: dict,
    ranked: list[dict],
    extra: list[dict] | None = None,
    *,
    graph_repo=None,
) -> list[dict]:
    records = [*(extra or []), *context.get("asset_history", []), *context.get("fleet_matches", [])]
    by_id = {
        str(record.get("record_id", record.get("id", ""))): record
        for record in records
        if record.get("record_id", record.get("id"))
    }
    link_superseded_ids = _link_superseded_ids(graph_repo, list(by_id.keys()))
    ordered_ids = []
    for item in ranked[:10]:
        ordered_ids.extend(item.get("evidence_record_ids", []))
    ordered_ids = [
        *[str(r.get("record_id", r.get("id", ""))) for r in (extra or [])],
        *ordered_ids,
        *[
            str(r.get("record_id", r.get("id", "")))
            for r in records
            if _is_record_superseded(r, link_superseded_ids)
        ],
        *[
            str(r.get("record_id", r.get("id", "")))
            for r in records
            if r.get("record_id", r.get("id"))
        ],
    ]
    result = []
    seen = set()
    for record_id in ordered_ids:
        if record_id in seen or record_id not in by_id:
            continue
        seen.add(record_id)
        result.append(_record_evidence(by_id[record_id], link_superseded_ids=link_superseded_ids))
        if len(result) >= 20:
            break
    return result


def _select_report_records(graph_repo, asset_id: Optional[str], message: str) -> list[dict]:
    """Deterministically select explicit IDs or asset/date/topic records."""
    explicit_ids = re.findall(r"\b(?:record\s+)?([A-Z]{2,8}\d{5,})\b", message.upper())
    if explicit_ids:
        by_id = {
            str(record.get("record_id", record.get("id", ""))): record
            for record in graph_repo.get_service_records_by_ids(_dedupe_strings(explicit_ids, limit=20))
        }
        return [by_id[rid] for rid in _dedupe_strings(explicit_ids, limit=20) if rid in by_id]

    report_words = {"summarize", "summarise", "explain", "compare", "history", "records", "record"}
    lowered_words = set(re.findall(r"[a-z0-9]+", message.lower()))
    if not lowered_words.intersection(report_words) or not asset_id:
        return []

    records = graph_repo.list_asset_history_recent(asset_id, limit=30)
    years = sorted({int(year) for year in re.findall(r"\b(20\d{2})\b", message)})
    if years:
        records = [
            record for record in records
            if any(str(record.get("occurred_at", "")).startswith(str(year)) for year in years)
        ]
    stop = report_words | {"this", "aircraft", "for", "the", "and", "from", "to", "in", "during", "of"}
    keywords = sorted(word for word in lowered_words - stop if len(word) >= 4 and not word.isdigit())
    if keywords:
        matched = [
            record for record in records
            if any(
                keyword in f"{record.get('part_name', '')} {record.get('text', '')}".lower()
                for keyword in keywords
            )
        ]
        if matched:
            records = matched
    return records[:20]


def _limit_to_one_question(text: str) -> str:
    seen_question = False
    output = []
    for char in text:
        if char == "?":
            if seen_question:
                output.append(".")
            else:
                output.append(char)
                seen_question = True
        else:
            output.append(char)
    return "".join(output)


# ---------------------------------------------------------------------------
# Endpoint: /diagnose
# ---------------------------------------------------------------------------

@router.post("/diagnose")
def diagnose(
    req: DiagnoseRequest,
    graph_repo=Depends(get_graph_repo),
    groq_service=Depends(get_chat_llm_service),
    settings=Depends(get_settings),
):
    """
    POST /api/maintenance/diagnose
    Body: {asset_id, symptom_text}
    Returns: {ranked_checks, evidence, rare_cases, context_size, citation_validation}
    """
    from investigation.explain import templated_explanation
    t0 = time.time()
    grounding_configuration=load_configuration(settings)
    context = build_diagnostic_context(graph_repo, req.asset_id, req.symptom_text)
    mode = normalize_mode(settings.RETRIEVAL_MODE)
    ranked = rank_checks_from_context(context, mode)
    if mode in {"hybrid_v2", "hybrid_rrf", "bm25", "graph"} and context["asset_history"]:
        try:
            service_rank = rank_service(
                graph_repo,
                asset_id=req.asset_id,
                symptoms=[req.symptom_text],
                mode=mode,
                k=10,
            )
            if service_rank.get("hypotheses"):
                ranked = service_rank["hypotheses"]
                existing_ids = {
                    str(r.get("record_id"))
                    for r in [*context.get("asset_history", []), *context.get("fleet_matches", [])]
                    if r.get("record_id")
                }
                extra_evidence = [
                    rec
                    for rec in (service_rank.get("evidence") or [])
                    if rec.get("record_id") and str(rec["record_id"]) not in existing_ids
                ]
                if extra_evidence:
                    context = {
                        **context,
                        "fleet_matches": [*context.get("fleet_matches", []), *extra_evidence],
                    }
        except Exception as exc:
            logger.warning("Retrieval rank fallback to context heuristic (%s): %s", mode, exc)
    cache = _load_cache()
    ck = _cache_key(req.asset_id, req.symptom_text, groq_service.model,
                    record_count=graph_repo.count_service_records(),
                    ranker_mode=settings.RETRIEVAL_MODE, context=context)
    in_test = "PYTEST_CURRENT_TEST" in os.environ
    cached = cache.get(ck)
    if not in_test and isinstance(cached, dict) and str(cached.get('explanation') or '').strip():
        return annotate_diagnose(cached,context,ranked,settings,configuration=grounding_configuration)

    def degraded(reason, *, warning_text: str | None = None):
        if not req.allow_degraded:
            raise HTTPException(status_code=503, detail=reason)
        if not context['asset_history']:
            raise HTTPException(404, f"No history found for asset_id={req.asset_id}.")
        evidence = _collect_evidence(context, ranked, graph_repo=graph_repo)
        degraded_result = {
            'asset_id': req.asset_id, 'symptom_text': req.symptom_text,
            'ranked_checks': ranked[:10], 'evidence': evidence, 'rare_cases': [],
            'explanation': None, 'fallback_explanation': templated_explanation(ranked, evidence),
            'context_size': {**context['context_size'], 'wall_clock_s': round(time.time() - t0, 2)},
            'citation_validation': {'valid_ids': [], 'invalid_ids': [], 'all_valid': True},
            'llm_status': 'unavailable',
            'ranker_mode': mode, 'ranker_version': ranker_version(mode),
            'warnings': [
                warning_text
                or 'Language model unavailable; showing historical ranking and a deterministic explanation.'
            ],
        }
        return annotate_diagnose(degraded_result,context,ranked,settings,configuration=grounding_configuration)

    if req.skip_llm and req.allow_degraded:
        return degraded(
            'Fast graph-grounded mode: skipped live language-model phrasing to avoid CPU wait.',
            warning_text='Fast graph-grounded mode: skipped live language-model phrasing; ranking, evidence, and citations are computed live from the graph.',
        )

    if not groq_service.is_live:
        return degraded('Groq LLM is not configured (is_live=False). Cannot produce a diagnostic without a live model.')
    if not context['asset_history']:
        raise HTTPException(404, f"No history found for asset_id={req.asset_id}.")

    # 5. Build prompt and call LLM only to phrase the answer
    is_rich = bool(getattr(groq_service, "is_rich_chat", False))
    prompt = _build_prompt(context, ranked, is_rich=is_rich)
    try:
        raw_llm = groq_service.chat(
            [{"role": "user", "content": prompt}],
            system_prompt=(
                "You are Halite, a senior aircraft maintenance diagnostic engineer backed by a "
                "fleet Knowledge Graph of historical FAA Service Difficulty Reports. "
                "Explain clearly why the symptom matches the ranked components, warn explicitly about "
                "any superseded records so false leads are not repeated, and give concrete next inspection steps. "
                "Respond ONLY with valid JSON as instructed. Never invent record IDs."
                if is_rich
                else (
                    "You are a maintenance diagnostic assistant. "
                    "Respond ONLY with valid JSON as instructed. "
                    "Never invent record IDs."
                )
            ),
            max_tokens=4096 if is_rich else 512,
            json_mode=True,
        )
    except RuntimeError as exc:
        return degraded(str(exc))

    # 6. Parse LLM JSON
    cleaned = ''
    try:
        # Strip markdown fences if present
        cleaned = re.sub(r"^```[a-z]*\n?", "", raw_llm.strip(), flags=re.MULTILINE)
        cleaned = re.sub(r"```$", "", cleaned.strip())
        llm_json = json.loads(cleaned, strict=False)
    except Exception:
        if cleaned.lstrip().startswith('{'):
            return degraded('The model returned malformed structured content; no partial JSON explanation was emitted.')
        llm_json = {"explanation": raw_llm, "rare_cases": [], "warnings": []}
    if not isinstance(llm_json, dict):
        return degraded('The model returned a non-object structured explanation; no substitute fields were invented.')

    # 7. Citation validation — mandatory
    explanation_text = llm_json.get("explanation", raw_llm)
    if not isinstance(explanation_text, str) or not explanation_text.strip():
        return degraded("The language model returned an empty explanation; no blank diagnosis was emitted.")
    # Match the bounded lists actually present in _build_prompt, not all retrieved rows.
    allowed_ids = {str(r.get('record_id')) for r in [
        *context.get('asset_history', [])[:5], *context.get('fleet_matches', [])[:5],
    ]}
    allowed_ids.update(rid for item in ranked[:5] for rid in item.get('evidence_record_ids', [])[:3])
    citation_result = validate_citations(explanation_text, graph_repo, allowed_ids=allowed_ids)

    # 8. Collect evidence & rare-case records (reuse already-fetched context records before batch lookup)
    all_cited_ids = citation_result["valid"]
    rare_case_ids = llm_json.get("rare_cases", [])
    if not isinstance(rare_case_ids, list):
        rare_case_ids = []
    known_records = {
        str(rec["record_id"]): rec
        for rec in [*context.get("asset_history", []), *context.get("fleet_matches", [])]
        if rec.get("record_id")
    }
    wanted_ids = list(dict.fromkeys([
        *all_cited_ids[:10],
        *(rid for rid in rare_case_ids if rid in allowed_ids),
    ]))
    missing_ids = [rid for rid in wanted_ids if rid not in known_records]
    if missing_ids:
        if hasattr(graph_repo, "get_service_records_by_ids"):
            for rec in graph_repo.get_service_records_by_ids(missing_ids):
                if rec and rec.get("record_id"):
                    known_records[str(rec["record_id"])] = rec
        else:
            for rid in missing_ids:
                rec = graph_repo.get_service_record(rid)
                if rec:
                    known_records[str(rid)] = rec

    diag_link_superseded_ids = _link_superseded_ids(graph_repo, [str(rid) for rid in all_cited_ids[:10]])
    evidence = []
    for rid in all_cited_ids[:10]:
        rec = known_records.get(rid)
        if rec:
            evidence.append({
                "record_id":    rid,
                "asset_id":     rec.get("asset_key", ""),
                "occurred_at":  rec.get("occurred_at", ""),
                "part_name":    rec.get("part_name", ""),
                "status":       rec.get("status", ""),
                "is_superseded": _is_record_superseded(rec, diag_link_superseded_ids),
            })

    # 9. Rare cases
    rare_cases = []
    for rid in rare_case_ids:
        if rid not in allowed_ids:
            continue
        rec = known_records.get(rid)
        if rec:
            rare_cases.append({
                "record_id":   rid,
                "asset_id":    rec.get("asset_key", ""),
                "occurred_at": rec.get("occurred_at", ""),
                "part_name":   rec.get("part_name", ""),
                "text":        rec.get("text", "")[:200],
            })

    elapsed = round(time.time() - t0, 2)

    result = {
        "asset_id":        req.asset_id,
        "symptom_text":    req.symptom_text,
        "ranked_checks":   ranked[:10],
        "evidence":        evidence,
        "rare_cases":      rare_cases,
        "explanation":     citation_result["flagged_text"],
        "context_size":    {
            **context["context_size"],
            "wall_clock_s": elapsed,
        },
        "citation_validation": {
            "valid_ids":   citation_result["valid"],
            "invalid_ids": citation_result["invalid"],
            "all_valid":   len(citation_result["invalid"]) == 0,
        },
        "ranker_mode": mode,
        "ranker_version": ranker_version(mode),
        "warnings": llm_json.get("warnings", []),
    }

    result = annotate_diagnose(result,context,ranked,settings,configuration=grounding_configuration)

    # 10. Cache result
    if not in_test:
        cache[ck] = result
        _save_cache(cache)

    return result


# ---------------------------------------------------------------------------
# Endpoint: /copilot/turn (stateless multi-turn diagnostic investigation)
# ---------------------------------------------------------------------------

@router.post("/copilot/turn")
def copilot_turn(
    req: CopilotTurnRequest,
    graph_repo=Depends(get_graph_repo),
    groq_service=Depends(get_chat_llm_service),
    settings=Depends(get_settings),
):
    """Advance a stateless, evidence-grounded diagnostic case by one turn."""
    return _run_copilot_turn(req, graph_repo, groq_service, settings=settings)


def _run_copilot_turn(req, graph_repo, groq_service, *, settings=None, write_reply=True):
    """Shared extraction/ranking; managed sessions own their final explanation."""
    if req.asset_id and not _asset_exists(graph_repo, req.asset_id):
        raise HTTPException(status_code=404, detail=f"Unknown asset_id={req.asset_id}")

    previous_state = _normalise_case_state(
        req.case_state.model_dump() if req.case_state else None
    )
    rank_mode = normalize_mode(getattr(settings, "RETRIEVAL_MODE", None) if settings else None)
    previous_ranked = []
    if any(previous_state[field] for field in _CASE_FIELDS):
        prev = rank_via_port(
            graph_repo,
            asset_id=req.asset_id,
            symptoms=previous_state["symptoms"],
            observations=previous_state["observations"],
            ruled_out=previous_state["ruled_out"],
            mode=rank_mode,
            k=10,
        )
        previous_ranked = prev["hypotheses"]

    warnings: list[str] = []
    llm_status = "available"
    effective_skip = bool(getattr(req, "skip_llm", False))
    if effective_skip or not groq_service.is_live:
        additions = {
            "symptoms": [req.message],
            "observations": [],
            "checks_done": [],
            "ruled_out": [],
            "open_questions": [],
        }
        warnings.append(
            "Fast graph-grounded mode: skipped live language-model phrasing; ranking, evidence, and citations are computed live from the graph."
            if effective_skip
            else "Language model unavailable; raw message retained in case state."
        )
        llm_status = "unavailable"
    else:
        try:
            additions, extraction_warnings = _extract_case_facts(
                groq_service, previous_state, req.message
            )
            warnings.extend(extraction_warnings)
        except Exception as exc:
            logger.warning("Copilot fact extraction unavailable: %s", exc)
            additions = {
                "symptoms": [req.message],
                "observations": [],
                "checks_done": [],
                "ruled_out": [],
                "open_questions": [],
            }
            if getattr(groq_service, "is_rich_chat", False):
                warnings.append(
                    "Raw technician message retained directly in case state; proceeding to Knowledge Graph explanation."
                )
            else:
                warnings.append(f"Language model unavailable during case extraction: {exc}")
                llm_status = "unavailable"

    case_state = _merge_case_state(previous_state, additions)
    rank_result = rank_via_port(
        graph_repo,
        asset_id=req.asset_id,
        symptoms=case_state["symptoms"],
        observations=case_state["observations"],
        ruled_out=case_state["ruled_out"],
        mode=rank_mode,
        k=10,
    )
    ranked = rank_result["hypotheses"]
    context = rank_result.get("context") or build_copilot_context(
        graph_repo, req.asset_id, case_state
    )
    warnings.extend(rank_result.get("warnings") or [])
    delta = ranking_delta(previous_ranked, ranked)
    selected_records = _select_report_records(graph_repo, req.asset_id, req.message)
    evidence = _collect_evidence(context, ranked, selected_records, graph_repo=graph_repo)

    if not ranked and not selected_records:
        warnings.append("No relevant service history was found for the accumulated case.")

    reply = None
    citation_result = {"valid": [], "invalid": [], "flagged_text": ""}
    prose_context = None
    if write_reply and llm_status != "unavailable":
        if not evidence:
            reply = "No relevant service history was found for the accumulated case."
            llm_status = "not_needed"
        else:
            report_mode = bool(selected_records)
            is_rich = bool(getattr(groq_service, "is_rich_chat", False))
            try:
                if is_rich:
                    prompt, prose_context = build_rich_reply_prompt(
                        message=req.message,
                        ranked=ranked,
                        delta=delta,
                        evidence=evidence,
                        case_state=case_state,
                        report_mode=report_mode,
                    )
                    reply_max_tokens = MAX_RICH_REPLY_TOKENS
                    reply_system = (
                        "You are Halite, a senior aircraft maintenance diagnostic engineer connected to "
                        "your fleet's Neo4j Knowledge Graph. Synthesize the aircraft history, fleet patterns, "
                        "and superseded correction chains to guide the technician clearly. "
                        "Cite exact record IDs from DATA before punctuation, never invent IDs, and never "
                        "present a superseded record as a recommendation."
                    )
                else:
                    prompt, prose_context = build_reply_prompt(
                        message=req.message,
                        ranked=ranked,
                        delta=delta,
                        evidence=evidence,
                        report_mode=report_mode,
                    )
                    reply_max_tokens = MAX_REPLY_TOKENS
                    reply_system = (
                        "You are an evidence-grounded aircraft maintenance assistant. "
                        "Never present a superseded record as a recommendation."
                    )
                raw_reply = groq_service.chat(
                    [{"role": "user", "content": prompt}],
                    system_prompt=reply_system,
                    max_tokens=reply_max_tokens,
                )
                if raw_reply is None or not str(raw_reply).strip():
                    raise RuntimeError("The language model returned empty content.")
                raw_reply = _limit_to_one_question(str(raw_reply).strip())
                citation_result = validate_citations(raw_reply, graph_repo)

                allowed_ids = set(prose_context['evidence_record_ids'])
                out_of_context = [
                    rid for rid in citation_result["valid"] if rid not in allowed_ids
                ]
                if out_of_context:
                    citation_result["valid"] = [
                        rid for rid in citation_result["valid"] if rid in allowed_ids
                    ]
                    citation_result["invalid"] = _dedupe_strings(
                        [*citation_result["invalid"], *out_of_context]
                    )
                    flagged = citation_result["flagged_text"]
                    for record_id in out_of_context:
                        flagged = flagged.replace(record_id, f"[UNVERIFIED:{record_id}]")
                    citation_result["flagged_text"] = flagged
                reply = citation_result["flagged_text"]
                prose_context['accepted_as_reply'] = True
                if prose_context['excerpted_record_ids'] or len(prose_context['evidence_record_ids']) < len(evidence):
                    warnings.append(f"Model phrasing uses {len(prose_context['evidence_record_ids'])} of {len(evidence)} saved evidence records as excerpts; inspect saved evidence for complete narratives.")
            except Exception as exc:
                logger.warning("Copilot reply unavailable: %s", exc)
                warnings.append(f"Language model unavailable: {exc}")
                llm_status = "unavailable"
                reply = None

    rv = rank_result.get("ranker_version") or ranker_version(rank_mode)
    beliefs = score_beliefs(ranked[:10], ranker_version=rv)
    result = {
        "session_id": req.session_id or str(uuid.uuid4()),
        "reply": reply,
        "case_state": case_state,
        "ranked_checks": ranked[:10],
        "ranking_delta": delta,
        "evidence": evidence,
        "citation_validation": {
            "valid_ids": citation_result["valid"],
            "invalid_ids": citation_result["invalid"],
            "all_valid": len(citation_result["invalid"]) == 0,
        },
        "llm_status": llm_status,
        "prose_context": prose_context,
        "warnings": _dedupe_strings(warnings),
        "beliefs": beliefs,
        **decide(beliefs),
        "ranker_mode": rank_result.get("mode", rank_mode),
        "ranker_version": rv,
    }
    if not write_reply:
        result['report_mode'] = bool(selected_records)
    return result


# ---------------------------------------------------------------------------
# Endpoint: /chat (grounded conversational reply)
# ---------------------------------------------------------------------------

@router.post("/chat")
def maint_chat(
    req: ChatRequest,
    graph_repo=Depends(get_graph_repo),
    groq_service=Depends(get_chat_llm_service),
):
    """
    POST /api/maintenance/chat
    Body: {message, asset_id?, history?}
    Returns: {reply, citations, context_size}
    """
    if not groq_service.is_live:
        raise HTTPException(
            status_code=503,
            detail="Groq LLM is not configured. Cannot answer maintenance chat.",
        )

    # Build context if asset_id provided
    context_str = ""
    context_size = {}
    if req.asset_id:
        context = build_diagnostic_context(graph_repo, req.asset_id, req.message)
        context_size = context["context_size"]
        # Compact context for the chat prompt
        history_lines = [
            f"[{r['record_id']}] {r.get('occurred_at','')} "
            f"{r.get('part_name','')} ({r.get('status','')})"
            for r in context["asset_history"][:10]
        ]
        fleet_lines = [
            f"[{r['record_id']}] {r.get('part_name','')} - {r.get('text','')[:60]}"
            for r in context["fleet_matches"][:5]
        ]
        context_str = (
            f"Asset history (newest first):\n"
            + "\n".join(history_lines)
            + "\nFleet matches:\n"
            + "\n".join(fleet_lines)
        )

    # Build message list
    messages = []
    for h in (req.history or []):
        if h.get("role") in ("user", "assistant"):
            messages.append({"role": h["role"], "content": h["content"]})

    user_msg = req.message
    if context_str:
        user_msg = f"{context_str}\n\nQuestion: {req.message}"
    messages.append({"role": "user", "content": user_msg})

    raw = groq_service.chat(
        messages,
        system_prompt=(
            "You are a maintenance diagnostic assistant. "
            "Answer using ONLY the record IDs provided in the context. "
            "Do not invent record IDs or facts."
        ),
        max_tokens=2048 if getattr(groq_service, "is_rich_chat", False) else 800,
    )

    citation_result = validate_citations(raw, graph_repo)

    return {
        "reply":       citation_result["flagged_text"],
        "citations":   citation_result["valid"],
        "invalid_ids": citation_result["invalid"],
        "context_size": context_size,
    }
