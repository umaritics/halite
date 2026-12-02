"""Lean property projections for graph/API list responses.

Full Neo4j nodes (especially ServiceRecord analysis_* / votes JSON) are too large
for list and overview endpoints. Callers that need full detail should fetch by id.
"""

from __future__ import annotations

from typing import Any, Mapping

# Keys kept for each label on overview / list surfaces.
_PROJECTIONS: dict[str, tuple[str, ...]] = {
    "Asset": (
        "id",
        "tail_number",
        "make",
        "model",
        "serial_number",
        "created_at",
        "updated_at",
    ),
    "ServiceRecord": (
        "id",
        "record_id",
        "asset_key",
        "occurred_at",
        "part_name",
        "jasc_code",
        "status",
        "text",
        "confidence",
        "source",
        "submitted_at",
        "created_at",
        "updated_at",
    ),
    "Part": ("id", "name"),
    "System": ("id", "jasc_code", "ata_chapter"),
    "AircraftModel": ("id", "make", "model"),
    "Component": ("id", "name", "type", "file_path", "language"),
    "Decision": ("id", "title", "status", "source", "created_at"),
    "Commit": ("id", "message", "author", "created_at"),
    "Ticket": ("id", "title", "status", "type", "created_at"),
    "Document": ("id", "filename", "file_type", "upload_date"),
}

# Cap free-text fields so overview payloads stay bounded as fleets grow.
_TEXT_CAPS: dict[str, int] = {
    "text": 280,
    "message": 200,
    "summary": 200,
    "reasoning": 200,
}


def project_props(label: str | None, props: Mapping[str, Any] | None) -> dict[str, Any]:
    """Return a shallow dict with only the projected keys for ``label``."""
    raw = dict(props or {})
    keys = _PROJECTIONS.get(label or "", ())
    if not keys:
        # Unknown label: keep id + a short name-like field only.
        out: dict[str, Any] = {}
        if "id" in raw:
            out["id"] = raw["id"]
        for k in ("name", "title", "tail_number", "record_id"):
            if k in raw:
                out[k] = raw[k]
                break
        return out
    out = {}
    for key in keys:
        if key not in raw:
            continue
        value = raw[key]
        cap = _TEXT_CAPS.get(key)
        if cap is not None and isinstance(value, str) and len(value) > cap:
            value = value[: cap - 1] + "…"
        out[key] = value
    return out


def project_node(label: str | None, props: Mapping[str, Any] | None, **extra: Any) -> dict[str, Any]:
    """Project node properties and attach ``label`` plus any extra overview fields."""
    node = project_props(label, props)
    if label:
        node["label"] = label
    node.update(extra)
    return node
