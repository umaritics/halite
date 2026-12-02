from ._helpers import _now


class IntegrityMixin:
    """Integrity graph operations; preserved from the pre-split implementation."""

    def _link_edge(self, rel_type: str, new_record_id: str, old_record_id: str) -> dict | None:
        new_id = self._service_record_ids.get(new_record_id)
        old_id = self._service_record_ids.get(old_record_id)
        if not new_id or not old_id:
            return None
        for edge in self.edges:
            if edge["type"] == rel_type and edge["source"] == new_id and edge["target"] == old_id:
                return edge
        return None

    def link_record_supersedes(
        self,
        new_record_id: str,
        old_record_id: str,
        scope: str,
        confidence: float,
        rationale: str,
        *,
        method: str = "model",
        model_version: str = "",
        decided_by: str = "",
        decided_at: str = "",
    ) -> None:
        """SUPERSEDES edge: new -> old. One per ordered pair; a repeat keeps the first created_at."""
        new_id = self._service_record_ids.get(new_record_id)
        old_id = self._service_record_ids.get(old_record_id)
        if not new_id or not old_id:
            return
        edge = self._link_edge("SUPERSEDES", new_record_id, old_record_id)
        if edge is None:
            self._add_edge(new_id, old_id, "SUPERSEDES", {"created_at": _now()})
            edge = self.edges[-1]
        edge["properties"].update({
            "scope": scope, "confidence": confidence, "rationale": rationale,
            "method": method, "model_version": model_version,
            "decided_by": decided_by, "decided_at": decided_at,
        })

    def unlink_record_supersedes(self, new_record_id: str, old_record_id: str) -> int:
        edge = self._link_edge("SUPERSEDES", new_record_id, old_record_id)
        if edge is None:
            return 0
        self.edges.remove(edge)
        return 1

    @staticmethod
    def _supersedes_view(props: dict) -> dict:
        return {
            "scope": props.get("scope"),
            "confidence": props.get("confidence"),
            "rationale": props.get("rationale"),
            "created_at": props.get("created_at"),
            "method": props.get("method") or "model",
            "model_version": props.get("model_version") or "",
            "decided_by": props.get("decided_by") or "",
            "decided_at": props.get("decided_at") or "",
        }

    def get_supersedes_link(self, new_record_id: str, old_record_id: str) -> dict | None:
        edge = self._link_edge("SUPERSEDES", new_record_id, old_record_id)
        return self._supersedes_view(edge["properties"]) if edge else None

    def list_supersedes_links(self, old_record_ids: list[str]) -> list[dict]:
        wanted = set(old_record_ids)
        links = []
        for edge in self.edges:
            if edge["type"] != "SUPERSEDES":
                continue
            new = self._get_node(edge["source"])
            old = self._get_node(edge["target"])
            if new and old and old.get("record_id") in wanted:
                links.append({
                    "old_record_id": old["record_id"],
                    "new_record_id": new["record_id"],
                    **self._supersedes_view(edge["properties"]),
                })
        return links

    def superseded_prior_ids(self, new_record_id: str) -> list[str]:
        new_id = self._service_record_ids.get(new_record_id)
        priors = []
        for edge in self.edges:
            if edge["type"] == "SUPERSEDES" and edge["source"] == new_id:
                old = self._get_node(edge["target"])
                if old:
                    priors.append(old["record_id"])
        return sorted(priors)

    def link_record_not_supersedes(
        self, new_record_id: str, old_record_id: str, *, by: str, at: str
    ) -> None:
        """NOT_SUPERSEDES edge: a human rejected this pair. One per ordered pair."""
        new_id = self._service_record_ids.get(new_record_id)
        old_id = self._service_record_ids.get(old_record_id)
        if not new_id or not old_id:
            return
        edge = self._link_edge("NOT_SUPERSEDES", new_record_id, old_record_id)
        if edge is None:
            self._add_edge(new_id, old_id, "NOT_SUPERSEDES")
            edge = self.edges[-1]
        edge["properties"].update({"decided_by": by, "decided_at": at})

    def rejected_prior_ids(self, new_record_id: str) -> set[str]:
        new_id = self._service_record_ids.get(new_record_id)
        rejected = set()
        for edge in self.edges:
            if edge["type"] == "NOT_SUPERSEDES" and edge["source"] == new_id:
                old = self._get_node(edge["target"])
                if old:
                    rejected.add(old["record_id"])
        return rejected

    def analysis_status(self) -> dict:
        records = self._find_nodes("ServiceRecord")
        states = {"unscored": 0, "scored": 0, "needs_review": 0, "reviewed": 0}
        by_label: dict[str, int] = {}
        by_method: dict[str, int] = {}
        for record in records:
            state = record.get("analysis_state") or "unscored"
            states[state] = states.get(state, 0) + 1
            label = record.get("classification_label")
            if label:
                by_label[label] = by_label.get(label, 0) + 1
            method = record.get("analysis_method")
            if method:
                by_method[method] = by_method.get(method, 0) + 1
        return {
            "total": len(records), **states,
            "by_label": dict(sorted(by_label.items())),
            "by_method": dict(sorted(by_method.items())),
        }

    def list_corrections_page(
        self,
        *,
        asset_id: str | None = None,
        component_changed: bool | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict:
        rows = []
        for edge in self.edges:
            if edge["type"] != "SUPERSEDES":
                continue
            newer = self._get_node(edge["source"])
            older = self._get_node(edge["target"])
            if not newer or not older:
                continue
            newer_view = self._maintenance_record_view(newer)
            changed = str(newer.get("part_name", "")).casefold() != str(older.get("part_name", "")).casefold()
            if asset_id and newer_view.get("asset_id") != asset_id:
                continue
            occurred = str(newer.get("occurred_at", ""))
            if date_from and occurred < date_from:
                continue
            if date_to and occurred > date_to:
                continue
            if component_changed is not None and changed is not component_changed:
                continue
            props = edge.get("properties", {})
            rows.append({
                "aircraft": {"id": newer_view.get("asset_id"), "tail_number": newer_view.get("tail_number")},
                "older_record": {"id": older.get("record_id"), "part_name": older.get("part_name", ""), "occurred_at": older.get("occurred_at", "")},
                "newer_record": {"id": newer.get("record_id"), "part_name": newer.get("part_name", ""), "occurred_at": newer.get("occurred_at", "")},
                "component_changed": changed,
                "classification_label": props.get("scope") or newer.get("classification_label"),
                "classification": props.get("scope") or newer.get("classification_label"),
                "score": props.get("confidence", newer.get("confidence")),
                "rationale": props.get("rationale", newer.get("classification_rationale", "")),
                "review_status": newer.get("analysis_state", "scored"),
            })
        rows.sort(key=lambda row: (row["newer_record"]["occurred_at"], row["newer_record"]["id"]), reverse=True)
        total_all = len(rows)
        changed_count = sum(1 for row in rows if row["component_changed"])
        items = rows[offset:offset + limit]
        next_offset = offset + len(items) if offset + len(items) < total_all else None
        return {
            "items": items,
            "total": total_all,
            "next": next_offset,
            "summary": {
                "total_corrections": total_all,
                "component_changed": changed_count,
                "component_changed_pct": round(changed_count * 100 / total_all, 1) if total_all else 0.0,
            },
        }

    def update_service_record(self, record_id: str, updates: dict) -> dict | None:
        """Apply partial update to a ServiceRecord identified by record_id."""
        node_id = self._service_record_ids.get(record_id)
        if not node_id:
            return None
        return self._update_node(node_id, updates)

    def count_needs_review(self) -> int:
        return sum(1 for r in self._find_nodes("ServiceRecord") if r.get("status") == "needs_review")

    def integrity_summary_groups(self) -> list[dict]:
        from collections import Counter

        counts: Counter[tuple] = Counter()
        for record in self._find_nodes("ServiceRecord"):
            key = (
                record.get("status"),
                record.get("status_before_superseded"),
                record.get("analysis_state"),
                record.get("analysis_method"),
            )
            counts[key] += 1
        return [
            {
                "status": k[0],
                "status_before_superseded": k[1],
                "analysis_state": k[2],
                "analysis_method": k[3],
                "n": n,
            }
            for k, n in counts.items()
        ]

    def list_awaiting_review_records(self) -> list[dict]:
        out = []
        for record in self._find_nodes("ServiceRecord"):
            if (
                record.get("analysis_state") == "needs_review"
                and record.get("status") in ("needs_review", "auto_accepted")
            ):
                out.append(self._maintenance_record_view(record))
        return out



    def list_citation_links(self) -> list[tuple[str, str]]:
        """(citing id, cited id) of every SUPERSEDES link written by an explicit citation."""
        links = []
        for edge in self.edges:
            if edge["type"] != "SUPERSEDES" or edge["properties"].get("method") != "explicit_citation":
                continue
            new, old = self._get_node(edge["source"]), self._get_node(edge["target"])
            if new and old:
                links.append((new["record_id"], old["record_id"]))
        return sorted(links)

    def list_rejected_links(self) -> list[tuple[str, str]]:
        """(new id, old id) of every pair a reviewer rejected (NOT_SUPERSEDES)."""
        links = []
        for edge in self.edges:
            if edge["type"] != "NOT_SUPERSEDES":
                continue
            new, old = self._get_node(edge["source"]), self._get_node(edge["target"])
            if new and old:
                links.append((new["record_id"], old["record_id"]))
        return sorted(links)

    def list_fault_case_ids(self) -> list[str]:
        return sorted(n["case_id"] for n in self._find_nodes("FaultCase"))

    def replace_fault_case(self, case_id: str, props: dict, member_ids: list[str]) -> None:
        """One FaultCase node per case_id; its IN_CASE edges are replaced by the given members."""
        node_id = f"fault-case:{case_id}"
        if node_id in self.nodes:
            self._update_node(node_id, dict(props))
        else:
            self._add_node("FaultCase", {"id": node_id, "case_id": case_id, **props})
        self.edges = [e for e in self.edges if not (e["type"] == "IN_CASE" and e["target"] == node_id)]
        for record_id in member_ids:
            record_node = self._service_record_ids.get(record_id)
            if record_node:
                self._add_edge(record_node, node_id, "IN_CASE")

    def delete_fault_cases(self, case_ids: list[str]) -> int:
        return sum(1 for case_id in case_ids if self._delete_node(f"fault-case:{case_id}"))

    def get_fault_case(self, case_id: str) -> dict | None:
        node = self._get_node(f"fault-case:{case_id}")
        if not node:
            return None
        members = sorted(
            self._get_node(e["source"])["record_id"] for e in self.edges
            if e["type"] == "IN_CASE" and e["target"] == node["id"]
        )
        return {**node, "members": members}
