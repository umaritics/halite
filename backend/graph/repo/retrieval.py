import logging

from graph.projections import project_node

logger = logging.getLogger(__name__)

_EDGE_PROPS = ("confidence", "rationale", "scope", "created_at", "method", "model_version")


def _project_edge_props(props) -> dict:
    raw = dict(props or {})
    return {k: raw[k] for k in _EDGE_PROPS if k in raw}


class RetrievalMixin:
    """Retrieval graph operations; preserved from the pre-split implementation."""

    def graph_overview(
        self,
        limit: int = 200,
        include: str | None = None,
        asset_id: str | None = None,
        view: str = "cluster",
    ) -> dict:
        """Lean graph overview.

        - ``view=cluster`` (default): Asset hubs (+ optional AircraftModel) only.
        - ``asset_id``: one aircraft subgraph (Asset + its ServiceRecords + optional Part/System).
        - ``view=fleet``: projected multi-label slice capped by ``limit`` (explicit opt-in).
        """
        include_set = {x.strip().lower() for x in (include or "").split(",") if x.strip()}
        view_norm = (view or "cluster").strip().lower()
        if view_norm not in {"cluster", "fleet"}:
            view_norm = "cluster"
        if self.is_memory:
            return self.store.graph_overview(
                limit, include=include, asset_id=asset_id, view=view_norm
            )
        if asset_id:
            return self._overview_asset(asset_id, limit=limit, include_set=include_set)
        if view_norm == "fleet":
            return self._overview_fleet(limit=limit, include_set=include_set)
        return self._overview_cluster(limit=limit, include_set=include_set)

    def _overview_cluster(self, *, limit: int, include_set: set[str]) -> dict:
        rows = self.store.run_query(
            """
            MATCH (a:Asset)
            OPTIONAL MATCH (sr:ServiceRecord)-[:ABOUT]->(a)
            OPTIONAL MATCH (newer:ServiceRecord)-[:SUPERSEDES]->(older:ServiceRecord)-[:ABOUT]->(a)
            WITH a,
                 count(DISTINCT sr) AS record_count,
                 count(DISTINCT newer) AS corrections
            RETURN a{.id, .tail_number, .make, .model, .serial_number} AS props,
                   record_count, corrections
            ORDER BY record_count DESC, a.tail_number ASC
            LIMIT $limit
            """,
            {"limit": limit},
        )
        nodes = [
            project_node(
                "Asset",
                row["props"],
                record_count=int(row["record_count"] or 0),
                corrections=int(row["corrections"] or 0),
            )
            for row in rows
        ]
        edges: list[dict] = []
        if "models" in include_set and nodes:
            model_rows = self.store.run_query(
                """
                MATCH (a:Asset)-[r:OF_MODEL]->(m:AircraftModel)
                WHERE a.id IN $ids
                RETURN a.id AS source, m{.id, .make, .model} AS props, type(r) AS type
                """,
                {"ids": [n["id"] for n in nodes if n.get("id")]},
            )
            seen = set()
            for row in model_rows:
                mid = (row["props"] or {}).get("id")
                if mid and mid not in seen:
                    nodes.append(project_node("AircraftModel", row["props"]))
                    seen.add(mid)
                edges.append(
                    {
                        "source": row["source"],
                        "target": mid,
                        "type": row["type"],
                        "properties": {},
                    }
                )
        total_assets = self.store.run_query("MATCH (a:Asset) RETURN count(a) AS n")
        total = int(total_assets[0]["n"]) if total_assets else 0
        return {
            "nodes": nodes,
            "edges": edges,
            "meta": {
                "view": "cluster",
                "asset_id": None,
                "limit": limit,
                "truncated": total > len(nodes),
                "total_assets": total,
                "returned_nodes": len(nodes),
                "returned_edges": len(edges),
            },
        }

    def _overview_asset(self, asset_id: str, *, limit: int, include_set: set[str]) -> dict:
        asset_rows = self.store.run_query(
            """
            MATCH (a:Asset {id: $aid})
            OPTIONAL MATCH (sr:ServiceRecord)-[:ABOUT]->(a)
            RETURN a{.id, .tail_number, .make, .model, .serial_number} AS props,
                   count(sr) AS record_count
            """,
            {"aid": asset_id},
        )
        if not asset_rows:
            return {
                "nodes": [],
                "edges": [],
                "meta": {
                    "view": "asset",
                    "asset_id": asset_id,
                    "limit": limit,
                    "truncated": False,
                    "returned_nodes": 0,
                    "returned_edges": 0,
                },
            }
        # Reserve one slot for the Asset hub.
        record_limit = max(1, limit - 1)
        record_rows = self.store.run_query(
            """
            MATCH (sr:ServiceRecord)-[:ABOUT]->(a:Asset {id: $aid})
            RETURN sr{
              .id, .record_id, .asset_key, .occurred_at, .part_name, .jasc_code,
              .status, .text, .confidence, .source, .submitted_at, .created_at, .updated_at
            } AS props
            ORDER BY sr.occurred_at DESC
            LIMIT $limit
            """,
            {"aid": asset_id, "limit": record_limit},
        )
        asset = project_node(
            "Asset",
            asset_rows[0]["props"],
            record_count=int(asset_rows[0]["record_count"] or 0),
        )
        nodes = [asset]
        for row in record_rows:
            props = dict(row["props"] or {})
            # Always pin asset_key to this Asset's tail so client filters stay consistent.
            if asset.get("tail_number"):
                props["asset_key"] = asset["tail_number"]
            nodes.append(project_node("ServiceRecord", props))

        if "parts" in include_set or "systems" in include_set:
            taxonomy_rows = self.store.run_query(
                """
                MATCH (sr:ServiceRecord)-[:ABOUT]->(:Asset {id: $aid})
                OPTIONAL MATCH (sr)-[ip:INVOLVES]->(p:Part)
                OPTIONAL MATCH (sr)-[cs:CONCERNS]->(s:System)
                RETURN sr.id AS sid,
                       p{.id, .name} AS part,
                       s{.id, .jasc_code, .ata_chapter} AS system
                """,
                {"aid": asset_id},
            )
            seen_part: set[str] = set()
            seen_sys: set[str] = set()
            extra_edges: list[dict] = []
            for row in taxonomy_rows:
                if "parts" in include_set and row.get("part") and row["part"].get("id"):
                    pid = row["part"]["id"]
                    if pid not in seen_part:
                        nodes.append(project_node("Part", row["part"]))
                        seen_part.add(pid)
                    extra_edges.append(
                        {
                            "source": row["sid"],
                            "target": pid,
                            "type": "INVOLVES",
                            "properties": {},
                        }
                    )
                if "systems" in include_set and row.get("system") and row["system"].get("id"):
                    sid = row["system"]["id"]
                    if sid not in seen_sys:
                        nodes.append(project_node("System", row["system"]))
                        seen_sys.add(sid)
                    extra_edges.append(
                        {
                            "source": row["sid"],
                            "target": sid,
                            "type": "CONCERNS",
                            "properties": {},
                        }
                    )
        else:
            extra_edges = []

        node_ids = [n["id"] for n in nodes if n.get("id")]
        edges_rows = self.store.run_query(
            """
            MATCH (a)-[r]->(b)
            WHERE a.id IN $ids AND b.id IN $ids
              AND type(r) IN ['ABOUT', 'PRECEDED_BY', 'SUPERSEDES', 'OF_MODEL']
            RETURN a.id AS source, b.id AS target, type(r) AS type, properties(r) AS properties
            """,
            {"ids": node_ids},
        )
        edges = [
            {
                "source": e["source"],
                "target": e["target"],
                "type": e["type"],
                "properties": _project_edge_props(e.get("properties")),
            }
            for e in edges_rows
        ] + extra_edges
        total_records = int(asset_rows[0]["record_count"] or 0)
        truncated = total_records > record_limit
        return {
            "nodes": nodes,
            "edges": edges,
            "meta": {
                "view": "asset",
                "asset_id": asset_id,
                "limit": limit,
                "truncated": truncated,
                "total_service_records": total_records,
                "returned_nodes": len(nodes),
                "returned_edges": len(edges),
            },
        }

    def _overview_fleet(self, *, limit: int, include_set: set[str]) -> dict:
        labels = [
            "n:Component",
            "n:Decision",
            "n:Commit",
            "n:Ticket",
            "n:Document",
            "n:Asset",
            "n:ServiceRecord",
        ]
        if "parts" in include_set:
            labels.append("n:Part")
        if "systems" in include_set:
            labels.append("n:System")
        if "models" in include_set:
            labels.append("n:AircraftModel")
        where = " OR ".join(labels)
        nodes_rows = self.store.run_query(
            f"""
            MATCH (n)
            WHERE {where}
            RETURN n, labels(n)[0] AS label
            LIMIT $limit
            """,
            {"limit": limit},
        )
        nodes = [project_node(r["label"], dict(r["n"])) for r in nodes_rows]
        node_ids = [n["id"] for n in nodes if n.get("id")]
        edges_rows = self.store.run_query(
            """
            MATCH (a)-[r]->(b)
            WHERE a.id IN $ids AND b.id IN $ids
            RETURN a.id AS source, b.id AS target, type(r) AS type, properties(r) AS properties
            """,
            {"ids": node_ids},
        )
        edges = [
            {
                "source": e["source"],
                "target": e["target"],
                "type": e["type"],
                "properties": _project_edge_props(e.get("properties")),
            }
            for e in edges_rows
        ]
        return {
            "nodes": nodes,
            "edges": edges,
            "meta": {
                "view": "fleet",
                "asset_id": None,
                "limit": limit,
                "truncated": len(nodes) >= limit,
                "returned_nodes": len(nodes),
                "returned_edges": len(edges),
            },
        }

    def get_neighborhood(self, node_id: str) -> dict:
        if self.is_memory:
            return self.store.get_neighborhood(node_id)
        rows = self.store.run_query(
            """
            MATCH (n {id: $id})
            OPTIONAL MATCH (n)-[r]-(m)
            RETURN n, labels(n)[0] as nlabel,
                   collect({node: m, type: type(r), label: labels(m)[0]}) as neighbors
            """,
            {"id": node_id},
        )
        if not rows:
            return {}
        row = rows[0]
        node = project_node(row.get("nlabel"), dict(row["n"]))
        neighbors = []
        for n in row["neighbors"]:
            if not n.get("node"):
                continue
            neighbor = project_node(n.get("label"), dict(n["node"]))
            neighbors.append({"node": neighbor, "relationship": n["type"]})
        return {"node": node, "neighbors": neighbors}

    def list_asset_history_recent(self, asset_id: str, limit: int = 30) -> list[dict]:
        """Newest-first ServiceRecords for an asset (diagnostic context)."""
        if self.is_memory:
            return self.store.list_asset_history_recent(asset_id, limit)
        rows = self.store.run_query(
            """
            MATCH (sr:ServiceRecord)-[:ABOUT]->(a:Asset {id: $aid})
            OPTIONAL MATCH (corrector:ServiceRecord)-[:SUPERSEDES]->(sr)
            RETURN sr,
                   head(collect(CASE WHEN corrector IS NULL THEN null
                            ELSE {record_id: corrector.record_id, part_name: corrector.part_name}
                       END)) AS corrected_by
            ORDER BY sr.occurred_at DESC
            LIMIT $limit
            """,
            {"aid": asset_id, "limit": limit},
        )
        out = []
        for row in rows:
            rec = dict(row["sr"])
            if row.get("corrected_by"):
                rec["corrected_by"] = dict(row["corrected_by"])
            out.append(rec)
        return out

    def get_service_records_by_ids(self, record_ids: list[str]) -> list[dict]:
        """Batch fetch ServiceRecords by record_id (order not guaranteed)."""
        if not record_ids:
            return []
        if self.is_memory:
            return self.store.get_service_records_by_ids(record_ids)
        rows = self.store.run_query(
            """
            MATCH (sr:ServiceRecord)
            WHERE sr.record_id IN $ids
            RETURN sr
            """,
            {"ids": list(record_ids)},
        )
        return [dict(r["sr"]) for r in rows]

    def list_service_records(
        self,
        status: str | None = None,
        asset_id: str | None = None,
        limit: int | None = None,
    ) -> list[dict]:
        """List ServiceRecords, optionally filtered by status and/or asset_id.

        When ``limit`` is set, Cypher applies LIMIT (newest-first by occurred_at).
        """
        if self.is_memory:
            return self.store.list_service_records(status, asset_id, limit=limit)
        where_clauses = []
        params: dict = {}
        if status:
            where_clauses.append("sr.status = $status")
            params["status"] = status
        if asset_id:
            where_clauses.append("a.id = $asset_id")
            params["asset_id"] = asset_id
        where = "WHERE " + " AND ".join(where_clauses) if where_clauses else ""
        # A WHERE directly after OPTIONAL MATCH is scoped to that optional
        # pattern and does not remove the ServiceRecord row.  Project first so
        # status/asset filters constrain the complete row set.
        match = "MATCH (sr:ServiceRecord) OPTIONAL MATCH (sr)-[:ABOUT]->(a:Asset) WITH sr, a"
        limit_clause = ""
        if limit is not None:
            params["limit"] = int(limit)
            limit_clause = "LIMIT $limit"
        rows = self.store.run_query(
            f"""
            {match}
            {where}
            OPTIONAL MATCH (corrector:ServiceRecord)-[:SUPERSEDES]->(sr)
            WITH sr, a, head(collect(CASE WHEN corrector IS NULL THEN null ELSE {{record_id: corrector.record_id, part_name: corrector.part_name}} END)) AS corrected_by
            RETURN sr, a.id AS asset_id, a.tail_number AS tail_number, corrected_by
            ORDER BY sr.occurred_at DESC
            {limit_clause}
            """,
            params,
        )
        result = []
        for row in rows:
            record = {
                **dict(row["sr"]),
                "asset_id": row["asset_id"],
                "tail_number": row["tail_number"],
                "classification": dict(row["sr"]).get("classification_label"),
            }
            if row.get("corrected_by"):
                record["corrected_by"] = dict(row["corrected_by"])
            result.append(record)
        return result
