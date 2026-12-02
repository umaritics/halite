from graph.projections import project_node

_EDGE_PROPS = ("confidence", "rationale", "scope", "created_at", "method", "model_version")


def _project_edge_props(props) -> dict:
    raw = dict(props or {})
    return {k: raw[k] for k in _EDGE_PROPS if k in raw}


class RetrievalMixin:
    """Retrieval graph operations; preserved from the pre-split implementation."""

    def get_neighborhood(self, node_id: str) -> dict:
        node = self._get_node(node_id)
        if not node:
            return {}
        return {"node": project_node(node.get("label"), node), "neighbors": self._neighbors(node_id)}

    def graph_overview(
        self,
        limit: int = 200,
        include: str | None = None,
        asset_id: str | None = None,
        view: str = "cluster",
    ) -> dict:
        include_set = {x.strip().lower() for x in (include or "").split(",") if x.strip()}
        view_norm = (view or "cluster").strip().lower()
        if view_norm not in {"cluster", "fleet"}:
            view_norm = "cluster"
        if asset_id:
            return self._overview_asset(asset_id, limit=limit, include_set=include_set)
        if view_norm == "fleet":
            return self._overview_fleet(limit=limit, include_set=include_set)
        return self._overview_cluster(limit=limit, include_set=include_set)

    def _overview_cluster(self, *, limit: int, include_set: set[str]) -> dict:
        assets = [n for n in self.nodes.values() if n.get("label") == "Asset"]
        about_counts: dict[str, int] = {a["id"]: 0 for a in assets}
        corrections: dict[str, int] = {a["id"]: 0 for a in assets}
        record_to_asset: dict[str, str] = {}
        for edge in self.edges:
            if edge["type"] == "ABOUT" and edge["target"] in about_counts:
                about_counts[edge["target"]] += 1
                record_to_asset[edge["source"]] = edge["target"]
        for edge in self.edges:
            if edge["type"] != "SUPERSEDES":
                continue
            aid = record_to_asset.get(edge["source"])
            if aid:
                corrections[aid] = corrections.get(aid, 0) + 1
        ranked = sorted(
            assets,
            key=lambda a: (-about_counts.get(a["id"], 0), a.get("tail_number", "")),
        )
        total = len(ranked)
        chosen = ranked[:limit]
        nodes = [
            project_node(
                "Asset",
                a,
                record_count=about_counts.get(a["id"], 0),
                corrections=corrections.get(a["id"], 0),
            )
            for a in chosen
        ]
        edges: list[dict] = []
        if "models" in include_set:
            asset_ids = {n["id"] for n in nodes}
            seen_models: set[str] = set()
            for edge in self.edges:
                if edge["type"] != "OF_MODEL" or edge["source"] not in asset_ids:
                    continue
                model = self._get_node(edge["target"])
                if not model:
                    continue
                if model["id"] not in seen_models:
                    nodes.append(project_node("AircraftModel", model))
                    seen_models.add(model["id"])
                edges.append(
                    {
                        "source": edge["source"],
                        "target": edge["target"],
                        "type": "OF_MODEL",
                        "properties": {},
                    }
                )
        return {
            "nodes": nodes,
            "edges": edges,
            "meta": {
                "view": "cluster",
                "asset_id": None,
                "limit": limit,
                "truncated": total > len([n for n in nodes if n.get("label") == "Asset"]),
                "total_assets": total,
                "returned_nodes": len(nodes),
                "returned_edges": len(edges),
            },
        }

    def _overview_asset(self, asset_id: str, *, limit: int, include_set: set[str]) -> dict:
        asset = self._get_node(asset_id)
        if not asset or asset.get("label") != "Asset":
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
        record_ids = [
            e["source"]
            for e in self.edges
            if e["type"] == "ABOUT" and e["target"] == asset_id
        ]
        records = []
        for rid in record_ids:
            node = self._get_node(rid)
            if node and node.get("label") == "ServiceRecord":
                records.append(node)
        records.sort(key=lambda r: r.get("occurred_at", ""), reverse=True)
        record_limit = max(1, limit - 1)
        truncated = len(records) > record_limit
        records = records[:record_limit]
        nodes = [
            project_node(
                "Asset",
                asset,
                record_count=len(record_ids),
            )
        ]
        for rec in records:
            props = dict(rec)
            if not props.get("asset_key"):
                props["asset_key"] = asset.get("tail_number")
            nodes.append(project_node("ServiceRecord", props))

        keep = {n["id"] for n in nodes}
        extra_edges: list[dict] = []
        if "parts" in include_set or "systems" in include_set:
            for edge in self.edges:
                if edge["source"] not in keep:
                    continue
                if edge["type"] == "INVOLVES" and "parts" in include_set:
                    part = self._get_node(edge["target"])
                    if part:
                        if part["id"] not in keep:
                            nodes.append(project_node("Part", part))
                            keep.add(part["id"])
                        extra_edges.append(
                            {
                                "source": edge["source"],
                                "target": edge["target"],
                                "type": "INVOLVES",
                                "properties": {},
                            }
                        )
                if edge["type"] == "CONCERNS" and "systems" in include_set:
                    system = self._get_node(edge["target"])
                    if system:
                        if system["id"] not in keep:
                            nodes.append(project_node("System", system))
                            keep.add(system["id"])
                        extra_edges.append(
                            {
                                "source": edge["source"],
                                "target": edge["target"],
                                "type": "CONCERNS",
                                "properties": {},
                            }
                        )

        edges = []
        for e in self.edges:
            if e["source"] in keep and e["target"] in keep and e["type"] in {
                "ABOUT",
                "PRECEDED_BY",
                "SUPERSEDES",
                "OF_MODEL",
            }:
                edges.append(
                    {
                        "source": e["source"],
                        "target": e["target"],
                        "type": e["type"],
                        "properties": _project_edge_props(e.get("properties")),
                    }
                )
        edges.extend(extra_edges)
        return {
            "nodes": nodes,
            "edges": edges,
            "meta": {
                "view": "asset",
                "asset_id": asset_id,
                "limit": limit,
                "truncated": truncated,
                "total_service_records": len(record_ids),
                "returned_nodes": len(nodes),
                "returned_edges": len(edges),
            },
        }

    def _overview_fleet(self, *, limit: int, include_set: set[str]) -> dict:
        allowed = {
            "Component",
            "Decision",
            "Commit",
            "Ticket",
            "Document",
            "Asset",
            "ServiceRecord",
        }
        if "parts" in include_set:
            allowed.add("Part")
        if "systems" in include_set:
            allowed.add("System")
        if "models" in include_set:
            allowed.add("AircraftModel")
        raw_nodes = [n for n in self.nodes.values() if n.get("label") in allowed][:limit]
        nodes = [project_node(n.get("label"), n) for n in raw_nodes]
        node_ids = {n["id"] for n in nodes}
        edges = [
            {
                "source": e["source"],
                "target": e["target"],
                "type": e["type"],
                "properties": _project_edge_props(e.get("properties")),
            }
            for e in self.edges
            if e["source"] in node_ids and e["target"] in node_ids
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

    def list_asset_history_recent(self, asset_id: str, limit: int = 30) -> list[dict]:
        """Newest-first ServiceRecords linked to asset_id (includes corrected_by)."""
        records = self.list_asset_history(asset_id, limit=10_000)
        records.sort(key=lambda r: r.get("occurred_at", ""), reverse=True)
        return records[:limit]

    def get_service_records_by_ids(self, record_ids: list[str]) -> list[dict]:
        """Batch fetch ServiceRecords by record_id."""
        wanted = set(record_ids)
        out = []
        for node in self._find_nodes("ServiceRecord"):
            rid = node.get("record_id") or node.get("id")
            if rid in wanted:
                out.append(node)
        return out

    def list_service_records(
        self,
        status: str | None = None,
        asset_id: str | None = None,
        limit: int | None = None,
    ) -> list[dict]:
        """List ServiceRecords optionally filtered by status and asset_id."""
        records = self._find_nodes("ServiceRecord")
        if status:
            records = [r for r in records if r.get("status") == status]
        if asset_id:
            linked_record_ids: set[str] = set()
            for edge in self.edges:
                if edge["target"] == asset_id and edge["type"] == "ABOUT":
                    linked_record_ids.add(edge["source"])
            records = [r for r in records if r["id"] in linked_record_ids]
        records.sort(key=lambda r: r.get("occurred_at", ""), reverse=True)
        if limit is not None:
            records = records[: int(limit)]
        return records
