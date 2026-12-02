# KEEP — WP-U5 Neo4j Aura logical dump (Umar / retrieval agent).
# Do NOT delete: intentional pre-migration backup tool for staging Aura.
# Parallel WP-U6 UI work is unrelated; this file is not an accidental leftover.
"""Export all Aura nodes/relationships to JSONL (logical backup; not neo4j-admin dump).

AuraDB Free has no VM volume and no admin dump surface, so we snapshot via Bolt.
Writes under OUT_DIR (default /app/data/backups/neo4j-aura-<stamp>/).
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from neo4j import GraphDatabase


def _jsonable(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    # neo4j temporal / spatial / etc.
    return str(value)


def main() -> int:
    uri = os.environ["NEO4J_URI"]
    user = os.environ.get("NEO4J_USERNAME", "neo4j")
    password = os.environ["NEO4J_PASSWORD"]
    database = os.environ.get("NEO4J_DATABASE", "neo4j")

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = Path(os.environ.get("OUT_DIR", f"/app/data/backups/neo4j-aura-{stamp}"))
    out_dir.mkdir(parents=True, exist_ok=True)

    nodes_path = out_dir / "nodes.jsonl"
    rels_path = out_dir / "relationships.jsonl"
    manifest_path = out_dir / "MANIFEST.json"
    readme_path = out_dir / "README.txt"

    readme_path.write_text(
        "\n".join(
            [
                "KEEP — WP-U5 Neo4j Aura logical dump (Umar / retrieval agent).",
                "Do NOT delete: intentional staging backup before Part/System/Model migration.",
                "Parallel WP-U6 agent: leave this directory alone.",
                f"Created UTC: {stamp}",
                f"URI host: {uri.split('@')[-1] if '@' in uri else uri}",
                "Format: nodes.jsonl + relationships.jsonl (elementId + labels/type + props).",
                "Restore is manual MERGE scripting; this is rollback evidence, not Aura console snapshot.",
                "",
            ]
        ),
        encoding="utf-8",
    )

    driver = GraphDatabase.driver(uri, auth=(user, password))
    node_count = 0
    rel_count = 0
    label_counts: dict[str, int] = {}
    type_counts: dict[str, int] = {}

    try:
        with driver.session(database=database) as session:
            with nodes_path.open("w", encoding="utf-8") as nf:
                result = session.run(
                    "MATCH (n) RETURN elementId(n) AS eid, labels(n) AS labels, properties(n) AS props"
                )
                for record in result:
                    labels = list(record["labels"] or [])
                    row = {
                        "element_id": record["eid"],
                        "labels": labels,
                        "properties": _jsonable(dict(record["props"] or {})),
                    }
                    nf.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
                    node_count += 1
                    key = "|".join(sorted(labels)) or "(none)"
                    label_counts[key] = label_counts.get(key, 0) + 1

            with rels_path.open("w", encoding="utf-8") as rf:
                result = session.run(
                    """
                    MATCH (a)-[r]->(b)
                    RETURN elementId(r) AS eid, type(r) AS type, properties(r) AS props,
                           elementId(a) AS start_id, elementId(b) AS end_id,
                           labels(a) AS start_labels, labels(b) AS end_labels
                    """
                )
                for record in result:
                    rel_type = record["type"]
                    row = {
                        "element_id": record["eid"],
                        "type": rel_type,
                        "properties": _jsonable(dict(record["props"] or {})),
                        "start_element_id": record["start_id"],
                        "end_element_id": record["end_id"],
                        "start_labels": list(record["start_labels"] or []),
                        "end_labels": list(record["end_labels"] or []),
                    }
                    rf.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
                    rel_count += 1
                    type_counts[rel_type] = type_counts.get(rel_type, 0) + 1
    finally:
        driver.close()

    manifest = {
        "keep": True,
        "purpose": "WP-U5 pre-migration Aura logical backup",
        "created_utc": stamp,
        "neo4j_uri_redacted": uri.split("@")[-1] if "@" in uri else uri,
        "database": database,
        "node_count": node_count,
        "relationship_count": rel_count,
        "label_counts": dict(sorted(label_counts.items())),
        "relationship_type_counts": dict(sorted(type_counts.items())),
        "files": ["README.txt", "nodes.jsonl", "relationships.jsonl", "MANIFEST.json"],
        "note": "Aura Free cannot neo4j-admin dump; this Bolt export is the VM-side rollback artifact.",
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2, sort_keys=True))
    print(f"OUT_DIR={out_dir}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
