"""B6 — fitted hybrid of BM25, dense, scope and recency (weights from 2024 only)."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from evaluation.bm25 import BM25Index
from evaluation.corpus import _normalise_part
from evaluation.embeddings import EmbeddingBackend, cosine_scores_for_visible, doc_text
from evaluation.graph_builder import visible_before
from evaluation.rank_b4 import _model_key


@dataclass(frozen=True)
class FittedWeights:
    a_bm25: float = 0.25
    b_dense: float = 0.25
    c_scope: float = 0.25
    e_recency: float = 0.25
    same_aircraft: float = 1.0
    same_model: float = 0.5
    tau_days: float = 365.0

    def normalised(self) -> FittedWeights:
        total = self.a_bm25 + self.b_dense + self.c_scope + self.e_recency
        if total <= 0:
            return FittedWeights(
                same_aircraft=self.same_aircraft,
                same_model=self.same_model,
                tau_days=self.tau_days,
            )
        return FittedWeights(
            a_bm25=self.a_bm25 / total,
            b_dense=self.b_dense / total,
            c_scope=self.c_scope / total,
            e_recency=self.e_recency / total,
            same_aircraft=self.same_aircraft,
            same_model=self.same_model,
            tau_days=self.tau_days,
        )

    def to_dict(self) -> dict:
        return asdict(self.normalised())


DEFAULT_WEIGHTS = FittedWeights()


def _minmax(values: np.ndarray) -> np.ndarray:
    if values.size == 0:
        return values
    lo = float(np.min(values))
    hi = float(np.max(values))
    if hi <= lo:
        return np.zeros_like(values, dtype=np.float32)
    return ((values - lo) / (hi - lo)).astype(np.float32)


def _scope_bonus(
    visible: pd.DataFrame,
    tail_number: str,
    model_key: str,
    weights: FittedWeights,
) -> np.ndarray:
    tails = visible["RegistryNNumber"].astype(str).str.strip().to_numpy()
    own = tails == tail_number.strip()
    out = np.zeros(len(visible), dtype=np.float32)
    out[own] = float(weights.same_aircraft)
    if model_key:
        keys = visible.apply(_model_key, axis=1).to_numpy()
        same_model = (~own) & (keys == model_key)
        out[same_model] = float(weights.same_model)
    return out


def _recency(visible: pd.DataFrame, query_time: datetime, tau_days: float) -> np.ndarray:
    if query_time.tzinfo is None:
        query_time = query_time.replace(tzinfo=timezone.utc)
    ages: list[float] = []
    for ts in visible["_submitted_dt"]:
        if ts is None or pd.isna(ts):
            ages.append(tau_days * 3)
            continue
        if isinstance(ts, pd.Timestamp):
            ts = ts.to_pydatetime()
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        ages.append(max(0.0, (query_time - ts).total_seconds() / 86400.0))
    ages_arr = np.asarray(ages, dtype=np.float32)
    tau = max(float(tau_days), 1.0)
    return np.exp(-ages_arr / tau).astype(np.float32)


def build_candidate_features(
    corpus: pd.DataFrame,
    corpus_vectors: np.ndarray,
    backend: EmbeddingBackend,
    tail_number: str,
    symptom_text: str,
    query_time: datetime,
    *,
    query_model_key: str | None = None,
    exclude_record_ids: set[str] | None = None,
    fleet_cap: int = 2500,
    top_records: int = 200,
) -> pd.DataFrame | None:
    """Leakage-safe candidate rows with raw BM25/dense signals."""
    visible = visible_before(corpus, query_time, exclude_record_ids, fleet_cap)
    if visible.empty:
        return None

    docs = [doc_text(row) for _, row in visible.iterrows()]
    bm25 = BM25Index(docs).score(symptom_text)
    dense = cosine_scores_for_visible(
        corpus_vectors, corpus, visible, symptom_text, backend
    )
    frame = visible.copy()
    frame["_bm25"] = bm25
    frame["_dense"] = dense
    frame["_model_key"] = frame.apply(_model_key, axis=1)

    own = frame["RegistryNNumber"].str.strip() == tail_number.strip()
    model_key = (query_model_key or "").strip().upper()
    if not model_key and own.any():
        model_key = str(frame.loc[own, "_model_key"].iloc[0] or "")

    fleet = frame.loc[~own].copy()
    fleet["_lex"] = fleet["_bm25"].astype(float) + fleet["_dense"].astype(float)
    fleet = fleet.sort_values("_lex", ascending=False).head(top_records)
    candidates = pd.concat([frame.loc[own], fleet], ignore_index=True)
    if candidates.empty:
        return None

    candidates.attrs["model_key"] = model_key
    candidates.attrs["tail"] = tail_number.strip()
    candidates.attrs["query_time"] = query_time
    return candidates


def rank_parts_from_features(
    candidates: pd.DataFrame,
    weights: FittedWeights,
) -> list[dict]:
    w = weights.normalised()
    if candidates is None or candidates.empty:
        return []

    model_key = candidates.attrs.get("model_key", "")
    tail = candidates.attrs.get("tail", "")
    query_time = candidates.attrs.get("query_time")
    scope = _scope_bonus(candidates, tail, model_key, w)
    recency = _recency(candidates, query_time, w.tau_days)

    bm25_n = _minmax(candidates["_bm25"].to_numpy(dtype=np.float32))
    dense_n = _minmax(candidates["_dense"].to_numpy(dtype=np.float32))
    scope_n = _minmax(scope)
    recency_n = _minmax(recency)
    fused = (
        w.a_bm25 * bm25_n
        + w.b_dense * dense_n
        + w.c_scope * scope_n
        + w.e_recency * recency_n
    )

    component_scores: dict[str, dict] = {}
    for pos in range(len(candidates)):
        row = candidates.iloc[pos]
        part = _normalise_part(row.get("PartName", ""))
        if not part:
            continue
        rid = str(row["OperatorControlNumber"])
        score = float(fused[pos])
        if part not in component_scores:
            component_scores[part] = {
                "part_name": part,
                "score": 0.0,
                "evidence_count": 0,
                "evidence_record_ids": [],
                "sources": [],
            }
        bucket = component_scores[part]
        bucket["score"] += score
        if rid and rid not in bucket["evidence_record_ids"]:
            bucket["evidence_count"] += 1
            bucket["evidence_record_ids"].append(rid)
        if float(scope[pos]) >= w.same_aircraft - 1e-6:
            source = "same_aircraft"
        elif float(scope[pos]) > 0:
            source = "same_model"
        else:
            source = "fleet"
        if source not in bucket["sources"]:
            bucket["sources"].append(source)

    ranked = sorted(
        component_scores.values(),
        key=lambda x: (-x["score"], -x["evidence_count"], x["part_name"]),
    )
    for i, item in enumerate(ranked):
        item["rank"] = i + 1
        item["score"] = round(item["score"], 6)
        item["evidence_record_ids"] = sorted(item["evidence_record_ids"])
        item["sources"] = sorted(item["sources"])
    return ranked


def rank_parts_fitted(
    corpus: pd.DataFrame,
    corpus_vectors: np.ndarray,
    backend: EmbeddingBackend,
    tail_number: str,
    symptom_text: str,
    query_time: datetime,
    weights: FittedWeights = DEFAULT_WEIGHTS,
    *,
    query_model_key: str | None = None,
    exclude_record_ids: set[str] | None = None,
    fleet_cap: int = 2500,
) -> list[dict]:
    feats = build_candidate_features(
        corpus,
        corpus_vectors,
        backend,
        tail_number,
        symptom_text,
        query_time,
        query_model_key=query_model_key,
        exclude_record_ids=exclude_record_ids,
        fleet_cap=fleet_cap,
    )
    if feats is None:
        return []
    return rank_parts_from_features(feats, weights)


def reciprocal_rank(ranked_parts: list[str], target: str) -> float:
    if not target:
        return 0.0
    try:
        return 1.0 / (ranked_parts.index(target) + 1)
    except ValueError:
        return 0.0
