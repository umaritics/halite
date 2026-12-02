"""Free-text and PDF intake: read the twelve corpus fields out of a pasted report and check each one.

The model proposes; the validators below decide how far to trust each field. Nothing here writes to
the graph. The user confirms the fields in a form and the existing record route does the writing.

Statuses per field:
  extracted  the model gave a value and every check passed
  missing    the model gave nothing for it
  ambiguous  the model gave a value but a check failed (the reason says which)

The tail number format follows the corpus: the FAA files store RegistryNNumber without the leading "N"
(for example "895FD"), so a tail is accepted with or without it. US form after the optional N is one
digit and up to four more digits or letters.
"""
from __future__ import annotations

import io
import json
import re

from integrity.timeutil import parse_occurred, parse_submitted

FIELDS = (
    "OperatorControlNumber", "DifficultyDate", "SubmissionDate", "RegistryNNumber",
    "AircraftMake", "AircraftModel", "AircraftSerialNumber", "PartName",
    "PartCondition", "PartLocation", "JASCCode", "Discrepancy",
)
DATE_FIELDS = ("DifficultyDate", "SubmissionDate")
# The existing POST /maintenance/records accepts these and nothing else.
STORED_BY_FORM = ("RegistryNNumber", "DifficultyDate", "PartName", "PartCondition", "PartLocation", "JASCCode", "Discrepancy")

MAX_PROMPT_CHARS = 20000
EXTRACT_MAX_TOKENS = 1500

SYSTEM_PROMPT = (
    "You extract structured fields from an aircraft maintenance difficulty report. "
    "Reply with one JSON object and nothing else."
)

PROMPT_TEMPLATE = """Read the report below and return a JSON object with exactly these twelve keys:
{keys}

Rules:
- Copy values from the report as written. Do not invent, infer or correct anything.
- Use null for any key the report does not state.
- Dates as YYYY-MM-DD. JASCCode as four digits. RegistryNNumber is the aircraft tail number.
- Discrepancy is the description of the fault, copied from the report.

Report:
\"\"\"
{text}
\"\"\"
"""

_TAIL_RE = re.compile(r"^N?[0-9][0-9A-Z]{0,4}$")
_JASC_RE = re.compile(r"^[0-9]{4}$")
_WS_RE = re.compile(r"\s+")
_NULLISH = {"", "null", "none", "n/a", "na", "not stated", "unknown"}


class PdfSupportMissing(RuntimeError):
    """pypdf is not installed in this environment (it was removed from requirements.txt in the dependency cleanup)."""


class ScannedPdfError(ValueError):
    """The PDF has pages but no text layer; there is no OCR."""


# ---- text helpers ---------------------------------------------------------------------------

def squash(value: str) -> str:
    """Whitespace-normalised, case-folded form used for every text comparison."""
    return _WS_RE.sub(" ", value).strip().casefold()


def parse_any_date(value: str):
    """A date from YYYY-MM-DD, MM/DD/YYYY or an ISO timestamp (date part), else None."""
    parsed = parse_occurred(value)
    if parsed is not None:
        return parsed
    stamp = parse_submitted(value)
    return stamp.date() if stamp is not None else None


def normalize_value(name: str, value) -> str:
    """The canonical text two values are compared by, in the validator and in the round-trip evaluation."""
    if value is None:
        return ""
    text = _WS_RE.sub(" ", str(value)).strip()
    if text.casefold() in _NULLISH:
        return ""
    if name in DATE_FIELDS:
        parsed = parse_any_date(text)
        return parsed.isoformat() if parsed else text.casefold()
    if name == "RegistryNNumber":
        tail = text.upper().replace(" ", "")
        return tail[1:] if re.match(r"^N[0-9]", tail) else tail
    if name == "JASCCode":
        return text.replace(" ", "")
    return text.casefold()


# ---- validators (pure; each returns a reason string, or "" when the value passes) -----------

def check_tail(value: str) -> str:
    tail = value.strip().upper().replace(" ", "")
    return "" if _TAIL_RE.match(tail) else "tail number format not recognised"


def check_date(value: str) -> str:
    return "" if parse_any_date(value.strip()) is not None else "date is not YYYY-MM-DD or MM/DD/YYYY"


def check_submission_order(difficulty: str | None, submission: str) -> str:
    """A report cannot be submitted before the difficulty it describes. Skipped when either date is unreadable."""
    first = parse_any_date(difficulty or "")
    second = parse_any_date(submission)
    if first is not None and second is not None and second < first:
        return "submitted before the difficulty date"
    return ""


def check_jasc(value: str, known_jasc: set[str] | None) -> str:
    code = value.strip()
    if not _JASC_RE.match(code):
        return "JASC code is not four digits"
    if known_jasc is not None and code not in known_jasc:
        return "JASC code not in the corpus"
    return ""


def check_part(value: str, known_parts: set[str] | None) -> str:
    """known_parts holds case-folded part names already in the graph."""
    if known_parts is not None and squash(value) not in known_parts:
        return "new part name"
    return ""


def appears_in(name: str, value: str, text: str) -> bool:
    """Guard against invention: the value must be findable in the source text."""
    haystack = squash(text)
    needle = squash(value)
    if not needle:
        return True
    if needle in haystack:
        return True
    if name == "RegistryNNumber":
        bare = normalize_value(name, value).casefold()
        return bool(bare) and bare in haystack
    return False


def validate_field(name: str, value, text: str, *, known_jasc=None, known_parts=None, difficulty_date=None) -> dict:
    """One field's {"value", "status", "reason"}. `value` is whatever the model returned."""
    if value is None:
        return {"value": None, "status": "missing", "reason": "not stated in the text"}
    if isinstance(value, (bool, list, dict)):
        return {"value": None, "status": "missing", "reason": "model returned a value that is not text"}
    shown = _WS_RE.sub(" ", str(value)).strip()
    if shown.casefold() in _NULLISH:
        return {"value": None, "status": "missing", "reason": "not stated in the text"}

    reasons: list[str] = []
    if name == "RegistryNNumber":
        reasons.append(check_tail(shown))
    elif name in DATE_FIELDS:
        reasons.append(check_date(shown))
        if name == "SubmissionDate" and not reasons[0]:
            reasons.append(check_submission_order(difficulty_date, shown))
    elif name == "JASCCode":
        reasons.append(check_jasc(shown, known_jasc))
    elif name == "PartName":
        reasons.append(check_part(shown, known_parts))
    if name not in DATE_FIELDS and not appears_in(name, shown, text):
        reasons.append("not found in the text")
    reasons = [r for r in reasons if r]
    return {"value": shown, "status": "ambiguous" if reasons else "extracted", "reason": "; ".join(reasons)}


def validate_fields(raw_values: dict, text: str, *, known_jasc=None, known_parts=None) -> dict:
    """All twelve fields in a fixed order. Unknown keys from the model are ignored."""
    difficulty = raw_values.get("DifficultyDate")
    return {
        name: validate_field(
            name, raw_values.get(name), text,
            known_jasc=known_jasc, known_parts=known_parts,
            difficulty_date=str(difficulty) if difficulty is not None else None,
        )
        for name in FIELDS
    }


# ---- model output ---------------------------------------------------------------------------

def parse_model_json(raw) -> dict | None:
    """The first JSON object in the model's reply (fences and trailing text tolerated), else None."""
    if not isinstance(raw, str):
        return None
    decoder = json.JSONDecoder()
    start = raw.find("{")
    while start != -1:
        try:
            value, _ = decoder.raw_decode(raw[start:])
        except ValueError:
            start = raw.find("{", start + 1)
            continue
        if isinstance(value, dict):
            return value
        start = raw.find("{", start + 1)
    return None


def build_prompt(text: str) -> str:
    keys = "\n".join(f"- {name}" for name in FIELDS)
    return PROMPT_TEMPLATE.format(keys=keys, text=text[:MAX_PROMPT_CHARS])


def extract_fields(text: str, model_service, *, known_jasc=None, known_parts=None) -> dict:
    """One model call, then per-field validation. Returns {"fields": {...}, "raw": model text}."""
    raw = model_service.extract_json(build_prompt(text), system_prompt=SYSTEM_PROMPT, max_tokens=EXTRACT_MAX_TOKENS)
    parsed = parse_model_json(raw)
    if parsed is None:
        fields = {
            name: {"value": None, "status": "missing", "reason": "model output could not be read as JSON"}
            for name in FIELDS
        }
    else:
        fields = validate_fields(parsed, text, known_jasc=known_jasc, known_parts=known_parts)
    return {"fields": fields, "raw": raw}


# ---- PDF and vocabulary ---------------------------------------------------------------------

def pdf_text(data: bytes) -> str:
    """Text of a text PDF. A PDF with no text layer raises ScannedPdfError; an unreadable one ValueError."""
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise PdfSupportMissing("PDF intake needs the pypdf package, which is not installed") from exc

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            reader.decrypt("")
        pages = [(page.extract_text() or "") for page in reader.pages]
    except Exception as exc:  # pypdf raises many types for damaged files
        raise ValueError("could not read the PDF") from exc
    text = "\n".join(pages).strip()
    if not text:
        raise ScannedPdfError("scanned PDF: no text layer")
    return text


def known_vocabulary(graph_repo) -> tuple[set[str], set[str]]:
    """(JASC codes, case-folded part names) already in the graph. Read-only."""
    if getattr(graph_repo, "is_memory", False):
        rows = [(r.get("jasc_code"), r.get("part_name")) for r in graph_repo.list_service_records()]
    else:
        result = graph_repo.store.run_query(
            "MATCH (sr:ServiceRecord) RETURN DISTINCT sr.jasc_code AS jasc, sr.part_name AS part"
        )
        rows = [(r["jasc"], r["part"]) for r in result]
    jasc = {str(code).strip() for code, _ in rows if code and str(code).strip()}
    parts = {squash(str(part)) for _, part in rows if part and str(part).strip()}
    return jasc, parts


__all__ = [
    "FIELDS", "STORED_BY_FORM", "ScannedPdfError", "PdfSupportMissing", "extract_fields", "validate_fields", "validate_field",
    "parse_model_json", "pdf_text", "known_vocabulary", "normalize_value",
]
