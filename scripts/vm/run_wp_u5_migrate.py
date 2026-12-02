# KEEP — WP-U5 staging Aura migrate runner (Umar / retrieval agent).
# Do NOT delete: intentional one-shot helper for Part/System/AircraftModel apply.
# Parallel UI work is unrelated; this is not an accidental leftover.
"""Run graph.migrations.001_retrieval_part_system_model against configured Neo4j."""

from __future__ import annotations

import argparse
import importlib
import json
import sys


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    mig = importlib.import_module("graph.migrations.001_retrieval_part_system_model")
    from config import settings
    from graph.neo4j_client import Neo4jClient

    if not settings.neo4j_configured:
        print("Neo4j not configured", file=sys.stderr)
        return 1
    client = Neo4jClient(
        settings.NEO4J_URI,
        settings.NEO4J_USERNAME,
        settings.NEO4J_PASSWORD,
        database=settings.NEO4J_DATABASE,
    )
    result = mig.migrate_neo4j(client, dry_run=args.dry_run)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
