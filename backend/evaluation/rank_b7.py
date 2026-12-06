"""B7 (`hybrid_v2`) retrieval ranker: expanded BM25, canonical parts, assoc prior, graph, and optional rerank."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from common.faa_abbreviations import tokenize_expanded
from common.faa_text import normalise_part_name
from common.part_canon import canonical_part
from evaluation.assoc import SymptomPartAssociation
from evaluation.bm25_prefix import PrefixBM25
from evaluation.embeddings import EmbeddingBackend, doc_text
from evaluation.rerank import CrossEncoderReranker
from evaluation.rrf import DEFAULT_RRF_K, weighted_rrf
from services.diagnostic_retrieval import (
    RANK_WEIGHT_ASSET_HISTORY,
    RANK_WEIGHT_FLEET_MATCH,
    _text_similarity,
)


@dataclass(frozen=True)
class V2Config:
    expand: bool = True
    canon: bool = True
    fleet_cap: int | None = None
    top_records: int = 40
    use_dense: bool = True
    use_assoc: bool = True
    assoc_lambda: float = 0.5
    use_graph: bool = True
    use_rerank: bool = False
    rerank_pool: int = 50
    w_bm25: float = 1.0
    w_dense: float = 1.0
    w_assoc: float = 1.0
    w_graph: float = 1.0
    w_rerank: float = 1.0
    rrf_k: int = DEFAULT_RRF_K
    assoc_min_part_support: int = 5
    assoc_min_token_df: int = 3
    assoc_max_token_df_ratio: float = 0.30
    assoc_beta: float = 0.1
    assoc_top_parts_per_token: int = 30

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "V2Config":
        valid = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
        return cls(**valid)

    @classmethod
    def load(cls, path: Path) -> "V2Config":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))

    def save(self, path: Path) -> Path:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")
        return p


def _to_utc_ts(dt: Any) -> float:
    if isinstance(dt, pd.Timestamp):
        dt = dt.to_pydatetime()
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.timestamp()


def _expanded_jaccard(query_words: set[str], doc_str: str, expand: bool) -> float:
    if not expand:
        return 0.0
    if not query_words or not doc_str:
        return 0.0
    dw = set(tokenize_expanded(doc_str))
    if not dw:
        return 0.0
    return len(query_words & dw) / len(query_words | dw)


class V2PreparedCorpus:
    """Pre-indexed arrays and BM25 structures over the time-sorted corpus for fast query evaluation."""

    def __init__(
        self,
        corpus: pd.DataFrame,
        corpus_vectors: np.ndarray | None = None,
        *,
        build_raw_bm25: bool = True,
        build_expanded_bm25: bool = True,
    ) -> None:
        self.corpus = corpus
        self.n = len(corpus)
        self.timestamps = np.asarray([_to_utc_ts(dt) for dt in corpus["_submitted_dt"]], dtype=np.float64)
        self.record_ids: list[str] = corpus["OperatorControlNumber"].astype(str).tolist()
        self.ocn_to_pos: dict[str, int] = {rid: i for i, rid in enumerate(self.record_ids)}
        self.tails: list[str] = [str(t or "").strip() for t in corpus["RegistryNNumber"].tolist()]
        self.discrepancies: list[str] = [str(d or "") for d in corpus["Discrepancy"].tolist()]
        self.part_names_raw: list[str] = [str(p or "") for p in corpus["PartName"].tolist()]
        self.part_norm: list[str] = [normalise_part_name(p) for p in self.part_names_raw]
        self.part_canon: list[str] = [canonical_part(p) for p in self.part_names_raw]
        self.doc_texts: list[str] = [
            f"{p} {d}".strip() for p, d in zip(self.part_names_raw, self.discrepancies)
        ]

        makes = [str(m or "").strip().upper() for m in corpus["AircraftMake"].tolist()]
        models = [str(m or "").strip().upper() for m in corpus["AircraftModel"].tolist()]
        self.model_keys: list[str] = [
            f"{mk}|{md}" if (mk or md) else "" for mk, md in zip(makes, models)
        ]

        self.tail_positions: dict[str, list[int]] = {}
        self.model_positions: dict[str, list[int]] = {}
        for idx, (tail, mkey) in enumerate(zip(self.tails, self.model_keys)):
            if tail:
                self.tail_positions.setdefault(tail, []).append(idx)
            if mkey:
                self.model_positions.setdefault(mkey, []).append(idx)

        self.norm_vectors: np.ndarray | None = None
        if corpus_vectors is not None and len(corpus_vectors) == self.n:
            vecs = np.asarray(corpus_vectors, dtype=np.float32)
            norms = np.linalg.norm(vecs, axis=1, keepdims=True)
            norms = np.maximum(norms, 1e-9)
            self.norm_vectors = vecs / norms

        self.bm25_raw = PrefixBM25(self.doc_texts, expand=False) if build_raw_bm25 else None
        self.bm25_exp = PrefixBM25(self.doc_texts, expand=True) if build_expanded_bm25 else None

    def get_bm25(self, expand: bool) -> PrefixBM25:
        if expand:
            if self.bm25_exp is None:
                self.bm25_exp = PrefixBM25(self.doc_texts, expand=True)
            return self.bm25_exp
        if self.bm25_raw is None:
            self.bm25_raw = PrefixBM25(self.doc_texts, expand=False)
        return self.bm25_raw

    def visible_window(
        self,
        query_time: datetime,
        exclude_record_ids: set[str] | None,
        fleet_cap: int | None,
    ) -> tuple[int, int, set[int]]:
        """Return ``(start, end, exclude_positions)`` matching ``visible_before`` semantics."""
        qt = _to_utc_ts(query_time)
        end = int(np.searchsorted(self.timestamps, qt, side="left"))
        excl_pos = {
            self.ocn_to_pos[rid]
            for rid in (exclude_record_ids or ())
            if rid in self.ocn_to_pos and self.ocn_to_pos[rid] < end
        }
        if fleet_cap is None or end <= fleet_cap:
            return 0, end, excl_pos

        needed = int(fleet_cap)
        pos = end - 1
        kept = 0
        start = end
        while pos >= 0 and kept < needed:
            if pos not in excl_pos:
                kept += 1
                start = pos
            pos -= 1
        return start, end, excl_pos


def _finalise_buckets(buckets: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    ranked = sorted(
        buckets.values(),
        key=lambda x: (-x["score"], -x["evidence_count"], x["part_name"]),
    )
    for i, item in enumerate(ranked, start=1):
        item["rank"] = i
        item["score"] = round(float(item["score"]), 4)
        item["evidence_record_ids"] = sorted(item["evidence_record_ids"])
        item["sources"] = sorted(item["sources"])
    return ranked


def _add_to_bucket(
    buckets: dict[str, dict[str, Any]],
    part: str,
    weight: float,
    source: str,
    record_id: str,
) -> None:
    if not part:
        return
    bucket = buckets.get(part)
    if bucket is None:
        bucket = {
            "part_name": part,
            "score": 0.0,
            "evidence_count": 0,
            "evidence_record_ids": [],
            "sources": [],
            "_seen_ids": set(),
        }
        buckets[part] = bucket
    bucket["score"] += float(weight)
    if record_id and record_id not in bucket["_seen_ids"]:
        bucket["_seen_ids"].add(record_id)
        bucket["evidence_count"] += 1
        bucket["evidence_record_ids"].append(record_id)
    if source not in bucket["sources"]:
        bucket["sources"].append(source)


def _strip_internal(buckets: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    for b in buckets.values():
        b.pop("_seen_ids", None)
    return _finalise_buckets(buckets)


def _own_positions(
    prep: V2PreparedCorpus,
    tail: str,
    start: int,
    end: int,
    excl_pos: set[int],
) -> list[int]:
    positions = prep.tail_positions.get(tail.strip(), [])
    # Positions are ascending; walk reversed for newest-first matching rank_b2/b3/b4.
    out: list[int] = []
    for p in reversed(positions):
        if p >= end:
            continue
        if p < start:
            break
        if p not in excl_pos:
            out.append(p)
    return out


def compute_lexical_channel(
    prep: V2PreparedCorpus,
    tail: str,
    symptom_text: str,
    start: int,
    end: int,
    excl_pos: set[int],
    *,
    expand: bool,
    canon: bool,
    top_records: int,
    rerank_pool: int = 50,
) -> tuple[list[dict], list[tuple[str, str, str]]]:
    parts_arr = prep.part_canon if canon else prep.part_norm
    bm25 = prep.get_bm25(expand=expand)
    bm25_scores = bm25.score_prefix(symptom_text, end, exclude_positions=excl_pos, start=start)

    own_pos = _own_positions(prep, tail, start, end, excl_pos)
    own_set = set(own_pos)
    q_exp_words = set(tokenize_expanded(symptom_text)) if expand else set()

    buckets: dict[str, dict[str, Any]] = {}
    for rank_i, pos in enumerate(own_pos):
        sym = max(
            _text_similarity(symptom_text, prep.discrepancies[pos]),
            _text_similarity(symptom_text, prep.part_names_raw[pos]),
            _expanded_jaccard(q_exp_words, prep.discrepancies[pos], expand),
            _expanded_jaccard(q_exp_words, prep.part_names_raw[pos], expand),
        )
        if sym < 0.05:
            continue
        recency = 1.0 / (rank_i + 1)
        _add_to_bucket(
            buckets,
            parts_arr[pos],
            recency * sym * RANK_WEIGHT_ASSET_HISTORY,
            "asset_history",
            prep.record_ids[pos],
        )

    # Select top fleet positions from [start, end)
    candidate_n = max(int(top_records), int(rerank_pool))
    fleet_scores = bm25_scores[start:end].copy()
    for p in own_set | excl_pos:
        if start <= p < end:
            fleet_scores[p - start] = -1.0

    pool_rows: list[tuple[str, str, str]] = []
    pos_indices = np.flatnonzero(fleet_scores > 0.0)
    if len(pos_indices):
        take = min(candidate_n, len(pos_indices))
        sub_scores = fleet_scores[pos_indices]
        if take < len(pos_indices):
            part_idx = np.argpartition(-sub_scores, take - 1)[:take]
            top_rel = pos_indices[part_idx]
        else:
            top_rel = pos_indices
        # Stable descending order (newest index first on ties like pandas mergesort after reversed sort)
        top_abs = sorted((start + int(r) for r in top_rel), key=lambda p: (-float(bm25_scores[p]), -p))

        for p in top_abs[:rerank_pool]:
            pk = parts_arr[p]
            if pk:
                pool_rows.append((prep.record_ids[p], prep.doc_texts[p], pk))

        fleet_top = top_abs[:top_records]
        max_bm25 = max((float(bm25_scores[p]) for p in fleet_top), default=0.0)
        for p in fleet_top:
            norm = (float(bm25_scores[p]) / max_bm25) if max_bm25 > 0 else 0.0
            if norm < 0.05:
                continue
            _add_to_bucket(
                buckets,
                parts_arr[p],
                norm * RANK_WEIGHT_FLEET_MATCH,
                "fleet_bm25",
                prep.record_ids[p],
            )

    return _strip_internal(buckets), pool_rows


def compute_dense_channel(
    prep: V2PreparedCorpus,
    embed_backend: EmbeddingBackend | None,
    tail: str,
    symptom_text: str,
    start: int,
    end: int,
    excl_pos: set[int],
    *,
    canon: bool,
    top_records: int,
    rerank_pool: int = 50,
    query_vec: np.ndarray | None = None,
) -> tuple[list[dict], list[tuple[str, str, str]]]:
    if prep.norm_vectors is None or (embed_backend is None and query_vec is None) or end <= start:
        return [], []

    parts_arr = prep.part_canon if canon else prep.part_norm
    q = np.asarray(
        query_vec if query_vec is not None else embed_backend.encode_query(symptom_text),
        dtype=np.float32,
    )
    qn = float(np.linalg.norm(q))
    if qn == 0.0:
        return [], []
    q_norm = q / qn

    slice_vecs = prep.norm_vectors[start:end]
    dense_scores = slice_vecs @ q_norm

    own_pos = _own_positions(prep, tail, start, end, excl_pos)
    own_set = set(own_pos)

    buckets: dict[str, dict[str, Any]] = {}
    for rank_i, pos in enumerate(own_pos):
        sym = max(
            _text_similarity(symptom_text, prep.discrepancies[pos]),
            _text_similarity(symptom_text, prep.part_names_raw[pos]),
        )
        if sym < 0.05:
            continue
        recency = 1.0 / (rank_i + 1)
        _add_to_bucket(
            buckets,
            parts_arr[pos],
            recency * sym * RANK_WEIGHT_ASSET_HISTORY,
            "asset_history",
            prep.record_ids[pos],
        )

    fleet_scores = dense_scores.copy()
    for p in own_set | excl_pos:
        if start <= p < end:
            fleet_scores[p - start] = -1e9

    candidate_n = min(max(int(top_records), int(rerank_pool)), len(fleet_scores))
    pool_rows: list[tuple[str, str, str]] = []
    if candidate_n > 0:
        valid_rel = np.flatnonzero(fleet_scores > -1e8)
        if len(valid_rel):
            take = min(candidate_n, len(valid_rel))
            sub = fleet_scores[valid_rel]
            if take < len(valid_rel):
                top_rel = valid_rel[np.argpartition(-sub, take - 1)[:take]]
            else:
                top_rel = valid_rel
            top_abs = sorted(
                (start + int(r) for r in top_rel),
                key=lambda p: (-float(dense_scores[p - start]), -p),
            )
            for p in top_abs[:rerank_pool]:
                pk = parts_arr[p]
                if pk:
                    pool_rows.append((prep.record_ids[p], prep.doc_texts[p], pk))

            fleet_top = top_abs[:top_records]
            max_dense = max((float(dense_scores[p - start]) for p in fleet_top), default=0.0)
            for p in fleet_top:
                norm = (float(dense_scores[p - start]) / max_dense) if max_dense > 0 else 0.0
                if norm < 0.05:
                    continue
                _add_to_bucket(
                    buckets,
                    parts_arr[p],
                    norm * RANK_WEIGHT_FLEET_MATCH,
                    "fleet_dense",
                    prep.record_ids[p],
                )

    return _strip_internal(buckets), pool_rows


def compute_graph_channel(
    prep: V2PreparedCorpus,
    tail: str,
    start: int,
    end: int,
    excl_pos: set[int],
    *,
    canon: bool,
    query_model_key: str | None = None,
    same_model_cap: int = 80,
) -> list[dict]:
    parts_arr = prep.part_canon if canon else prep.part_norm
    own_pos = _own_positions(prep, tail, start, end, excl_pos)

    mkey = (query_model_key or "").strip().upper()
    if not mkey and own_pos:
        mkey = prep.model_keys[own_pos[0]]

    buckets: dict[str, dict[str, Any]] = {}
    for rank_i, pos in enumerate(own_pos):
        recency = 1.0 / (rank_i + 1)
        _add_to_bucket(
            buckets,
            parts_arr[pos],
            recency * RANK_WEIGHT_ASSET_HISTORY,
            "same_aircraft",
            prep.record_ids[pos],
        )

    if mkey:
        own_tail = tail.strip()
        peer_positions = prep.model_positions.get(mkey, [])
        peers: list[int] = []
        for pos in reversed(peer_positions):
            if pos >= end:
                continue
            if pos < start:
                break
            if pos in excl_pos or prep.tails[pos] == own_tail:
                continue
            peers.append(pos)
            if len(peers) >= same_model_cap:
                break
        for rank_i, pos in enumerate(peers):
            recency = 1.0 / (rank_i + 1)
            _add_to_bucket(
                buckets,
                parts_arr[pos],
                recency * RANK_WEIGHT_FLEET_MATCH,
                "same_model",
                prep.record_ids[pos],
            )

    return _strip_internal(buckets)


def compute_rerank_channel(
    reranker: CrossEncoderReranker | None,
    symptom_text: str,
    lexical_pool: list[tuple[str, str, str]],
    dense_pool: list[tuple[str, str, str]],
) -> list[dict]:
    if reranker is None or not reranker.available:
        return []
    merged: dict[str, tuple[str, str]] = {}
    for rid, txt, pkey in [*lexical_pool, *dense_pool]:
        if rid and pkey and rid not in merged:
            merged[rid] = (txt, pkey)
    if not merged:
        return []

    records_arg = [(rid, txt) for rid, (txt, _) in merged.items()]
    ce_scores = reranker.score_records(symptom_text, records_arg)
    if not ce_scores:
        return []

    ordered_records = sorted(ce_scores.items(), key=lambda x: (-x[1], x[0]))
    top20_counts: dict[str, int] = {}
    for rid, _ in ordered_records[:20]:
        pkey = merged[rid][1]
        top20_counts[pkey] = top20_counts.get(pkey, 0) + 1

    max_ce_by_part: dict[str, float] = {}
    ev_by_part: dict[str, list[str]] = {}
    for rid, ce_score in ordered_records:
        pkey = merged[rid][1]
        if pkey not in max_ce_by_part or ce_score > max_ce_by_part[pkey]:
            max_ce_by_part[pkey] = ce_score
        ev_by_part.setdefault(pkey, []).append(rid)

    ranked_parts = []
    for pkey, max_ce in max_ce_by_part.items():
        part_score = max_ce + 0.05 * top20_counts.get(pkey, 0)
        ev = sorted(ev_by_part.get(pkey, []))
        ranked_parts.append(
            {
                "part_name": pkey,
                "score": round(float(part_score), 6),
                "evidence_count": len(ev),
                "evidence_record_ids": ev,
                "sources": ["rerank"],
            }
        )
    ranked_parts.sort(key=lambda x: (-x["score"], -x["evidence_count"], x["part_name"]))
    for i, item in enumerate(ranked_parts, start=1):
        item["rank"] = i
    return ranked_parts


def rank_parts_v2(
    corpus_or_prep: pd.DataFrame | V2PreparedCorpus,
    tail_number: str,
    symptom_text: str,
    query_time: datetime,
    config: V2Config,
    *,
    corpus_vectors: np.ndarray | None = None,
    embed_backend: EmbeddingBackend | None = None,
    assoc_model: SymptomPartAssociation | None = None,
    reranker: CrossEncoderReranker | None = None,
    query_model_key: str | None = None,
    exclude_record_ids: set[str] | None = None,
    query_vec: np.ndarray | None = None,
) -> list[dict]:
    """Rank candidate parts for one query using configured B7 (`hybrid_v2`) channels."""
    prep = (
        corpus_or_prep
        if isinstance(corpus_or_prep, V2PreparedCorpus)
        else V2PreparedCorpus(
            corpus_or_prep,
            corpus_vectors,
            build_raw_bm25=not config.expand,
            build_expanded_bm25=config.expand,
        )
    )
    start, end, excl_pos = prep.visible_window(
        query_time, exclude_record_ids, config.fleet_cap
    )

    lists: list[list[dict]] = []
    weights: list[float] = []

    lex_list, lex_pool = compute_lexical_channel(
        prep,
        tail_number,
        symptom_text,
        start,
        end,
        excl_pos,
        expand=config.expand,
        canon=config.canon,
        top_records=config.top_records,
        rerank_pool=config.rerank_pool,
    )
    if config.w_bm25 > 0:
        lists.append(lex_list)
        weights.append(config.w_bm25)

    dense_pool: list[tuple[str, str, str]] = []
    if config.use_dense and config.w_dense > 0 and prep.norm_vectors is not None:
        dense_list, dense_pool = compute_dense_channel(
            prep,
            embed_backend,
            tail_number,
            symptom_text,
            start,
            end,
            excl_pos,
            canon=config.canon,
            top_records=config.top_records,
            rerank_pool=config.rerank_pool,
            query_vec=query_vec,
        )
        lists.append(dense_list)
        weights.append(config.w_dense)

    if config.use_assoc and config.w_assoc > 0 and assoc_model is not None:
        assoc_list = assoc_model.score(symptom_text, assoc_lambda=config.assoc_lambda, top_k=50)
        lists.append(assoc_list)
        weights.append(config.w_assoc)

    if config.use_graph and config.w_graph > 0:
        graph_list = compute_graph_channel(
            prep,
            tail_number,
            start,
            end,
            excl_pos,
            canon=config.canon,
            query_model_key=query_model_key,
        )
        lists.append(graph_list)
        weights.append(config.w_graph)

    if config.use_rerank and config.w_rerank > 0 and reranker is not None:
        rerank_list = compute_rerank_channel(reranker, symptom_text, lex_pool, dense_pool)
        if rerank_list:
            lists.append(rerank_list)
            weights.append(config.w_rerank)

    return weighted_rrf(lists, weights, k=config.rrf_k)
