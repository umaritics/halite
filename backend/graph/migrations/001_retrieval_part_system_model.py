#!/usr/bin/env python3
"""Idempotent Part / System / AircraftModel layer for retrieval (WP-U5).

Usage:
  python -m graph.migrations.001_retrieval_part_system_model --dry-run
  python -m graph.migrations.001_retrieval_part_system_model

Does not touch live staging unless you point NEO4J_* at it after a backup.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evaluation.corpus import _normalise_part  # noqa: E402


def _has_edge(store, source: str, target: str, rel_type: str) -> bool:
    return any(
        e["source"] == source and e["target"] == target and e["type"] == rel_type
        for e in store.edges
    )


def migrate_memory(store, *, dry_run: bool = False) -> dict:
    """Apply migration against MemoryGraphStore (idempotent)."""
    created = {"parts": 0, "systems": 0, "models": 0, "involves": 0, "concerns": 0, "of_model": 0}
    for node in list(store._find_nodes("ServiceRecord")):
        part = _normalise_part(node.get("part_name", ""))
        if part:
            part_id = f"part:{part}"
            if not store._get_node(part_id):
                if not dry_run:
                    store._add_node("Part", {"id": part_id, "name": part})
                created["parts"] += 1
            if not _has_edge(store, node["id"], part_id, "INVOLVES"):
                if not dry_run:
                    store._add_edge(node["id"], part_id, "INVOLVES", {})
                created["involves"] += 1
        jasc = str(node.get("jasc_code") or "").strip()
        if jasc and re.fullmatch(r"\d{4}", jasc):
            sys_id = f"system:{jasc}"
            if not store._get_node(sys_id):
                if not dry_run:
                    store._add_node(
                        "System",
                        {"id": sys_id, "jasc_code": jasc, "ata_chapter": jasc[:2]},
                    )
                created["systems"] += 1
            if not _has_edge(store, node["id"], sys_id, "CONCERNS"):
                if not dry_run:
                    store._add_edge(node["id"], sys_id, "CONCERNS", {})
                created["concerns"] += 1
    for asset in list(store._find_nodes("Asset")):
        make = str(asset.get("make") or "").strip().upper()
        model = str(asset.get("model") or "").strip().upper()
        if not make and not model:
            continue
        model_id = f"aircraft_model:{make}|{model}"
        if not store._get_node(model_id):
            if not dry_run:
                store._add_node(
                    "AircraftModel",
                    {"id": model_id, "make": make, "model": model},
                )
            created["models"] += 1
        if not _has_edge(store, asset["id"], model_id, "OF_MODEL"):
            if not dry_run:
                store._add_edge(asset["id"], model_id, "OF_MODEL", {})
            created["of_model"] += 1
    return created


def migrate_neo4j(store, *, dry_run: bool = False) -> dict:
    """Cypher MERGE for Neo4j driver wrapper."""
    stats = {"parts": 0, "systems": 0, "models": 0}
    if dry_run:
        rows = store.run_query(
            "MATCH (sr:ServiceRecord) RETURN count(sr) AS n"
        )
        return {"dry_run": True, "service_records": rows[0]["n"] if rows else 0}
    store.run_query(
        """
        MATCH (sr:ServiceRecord)
        WHERE sr.part_name IS NOT NULL AND trim(sr.part_name) <> ''
          AND toUpper(trim(sr.part_name)) <> 'UNKNOWN'
        WITH sr, toUpper(trim(sr.part_name)) AS pname
        MERGE (p:Part {name: pname})
        ON CREATE SET p.id = 'part:' + pname
        MERGE (sr)-[:INVOLVES]->(p)
        """
    )
    store.run_query(
        """
        MATCH (sr:ServiceRecord)
        WHERE sr.jasc_code IS NOT NULL AND size(trim(sr.jasc_code)) = 4
        WITH sr, trim(sr.jasc_code) AS jasc
        MERGE (s:System {jasc_code: jasc})
        ON CREATE SET s.id = 'system:' + jasc, s.ata_chapter = substring(jasc, 0, 2)
        MERGE (sr)-[:CONCERNS]->(s)
        """
    )
    store.run_query(
        """
        MATCH (a:Asset)
        WHERE (a.make IS NOT NULL AND trim(a.make) <> '')
           OR (a.model IS NOT NULL AND trim(a.model) <> '')
        WITH a,
             toUpper(coalesce(trim(a.make), '')) AS make,
             toUpper(coalesce(trim(a.model), '')) AS model
        MERGE (m:AircraftModel {make: make, model: model})
        ON CREATE SET m.id = 'aircraft_model:' + make + '|' + model
        MERGE (a)-[:OF_MODEL]->(m)
        """
    )
    stats["applied"] = True
    return stats


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--memory", action="store_true", help="Use empty memory store demo")
    args = parser.parse_args()

    if args.memory:
        from graph.memory_store import MemoryGraphStore

        store = MemoryGraphStore()
        print(migrate_memory(store, dry_run=args.dry_run))
        return

    from config import settings
    from graph.neo4j_client import Neo4jClient

    if not settings.neo4j_configured:
        print("Neo4j not configured; pass --memory for local dry exercise.")
        sys.exit(1)
    client = Neo4jClient(
        settings.NEO4J_URI,
        settings.NEO4J_USERNAME,
        settings.NEO4J_PASSWORD,
        database=settings.NEO4J_DATABASE,
    )
    print(migrate_neo4j(client, dry_run=args.dry_run))


if __name__ == "__main__":
    main()
