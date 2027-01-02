"""Suite A — system identification at scale (BENCHMARK_PROTOCOL.md & UM-E2)."""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Literal

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from common.faa_text import CITATION_RE, strip_boilerplate
from common.part_canon import canonical_part
from evaluation.bm25 import BM25Index
from evaluation.corpus import _normalise_part, load_sdr_raw
from evaluation.embeddings import BackendKind, EmbeddingBackend, cosine_scores_for_visible, load_or_build_corpus_matrix
from evaluation.graph_builder import build_eval_repository, visible_before
from evaluation.metrics import bootstrap_mean_ci, bootstrap_top1_ci, mrr, ndcg_at_k, recall_at_k, top_k_hit
from evaluation.protocol import assert_no_leak
from evaluation.rank_b0 import build_diagnostic_context_b0, rank_diagnostic_checks_b0
from evaluation.rank_b2 import _doc_text, rank_parts_bm25
from evaluation.rank_b3 import rank_parts_embed
from evaluation.rank_b4 import _model_key, rank_parts_graph
from evaluation.rank_b5 import rank_parts_hybrid
from evaluation.rank_b6 import DEFAULT_WEIGHTS, FittedWeights, _minmax, _recency, _scope_bonus, build_candidate_features, rank_parts_from_features
from evaluation.rank_b7 import V2Config, V2PreparedCorpus, rank_parts_v2
from evaluation.rerank import CrossEncoderReranker, RerankBackendKind
from evaluation.rrf import weighted_rrf
from evaluation.suite_b import _split_years
from services.diagnostic_retrieval import (
    RANK_SUPERSEDED_PENALTY,
    RANK_WEIGHT_ASSET_HISTORY,
    RANK_WEIGHT_FLEET_MATCH,
    _text_similarity,
    build_diagnostic_context,
    rank_diagnostic_checks,
)

SuiteARanker = Literal["b0", "b1", "b2", "b2_scoped", "b3", "b4", "b5", "b6", "b7_lite", "b7"]
ALL_SUITE_A_RANKERS: tuple[SuiteARanker, ...] = (
    "b0",
    "b1",
    "b2",
    "b2_scoped",
    "b3",
    "b4",
    "b5",
    "b6",
    "b7_lite",
    "b7",
)

DEFAULT_B7_CONFIG_PATH = Path("evaluation/params/b7_config_v1.json")
DEFAULT_B7_LITE_CONFIG_PATH = Path("evaluation/params/b7_lite_config_v1.json")
DEFAULT_B6_WEIGHTS_PATH = Path("evaluation/artifacts/b6_weights_2024.json")


@dataclass
class SuiteAConfig:
    raw_dir: Path
    splits_path: Path | None = None
    split: Literal["train", "tune", "test", "all"] = "test"
    sample_size: int = 2000
    seed: int = 42
    k: int = 10
    mask_part: bool = False
    fleet_cap: int = 2500
    embedding_backend: BackendKind = "fastembed"
    embedding_cache_dir: Path | None = None
    rerank_backend: RerankBackendKind = "fastembed"
    rerank_cache_dir: Path | None = None
    b6_weights_path: Path | None = None
    b7_config_path: Path | None = None
    b7_lite_config_path: Path | None = None
    b7_config: V2Config | None = None
    bootstrap_samples: int = 1000


def _mask_part_tokens(text: str, part_name: str) -> str:
    cleaned = strip_boilerplate(text)
    part_tokens = [re.escape(tok) for tok in re.findall(r"[A-Z0-9]+", (part_name or "").upper()) if len(tok) >= 2]
    if not part_tokens:
        return cleaned
    pattern = re.compile(r"\b(?:" + "|".join(part_tokens) + r")\b", re.IGNORECASE)
    return re.sub(r"\s+", " ", pattern.sub(" ", cleaned)).strip()


def stratified_sample_queries(
    corpus: pd.DataFrame,
    *,
    years: set[str],
    sample_size: int = 2000,
    seed: int = 42,
) -> pd.DataFrame:
    """Sample up to ``sample_size`` valid non-citation queries stratified by 2-digit ATA chapter."""
    df = corpus.copy()
    if years:
        sub_years = df["_submitted_dt"].map(lambda dt: str(dt.year) if pd.notna(dt) else "")
        diff_years = df["DifficultyDate"].astype(str).str.extract(r"(\d{4})")[0].fillna("")
        df = df[sub_years.isin(years) | diff_years.isin(years)]

    has_part = df["_part_norm"].astype(bool)
    has_jasc = df["JASCCode"].astype(str).str.strip().str.len() >= 2
    no_cite = ~df["Discrepancy"].astype(str).map(lambda s: bool(CITATION_RE.search(s)))
    eligible = df[has_part & has_jasc & no_cite & df["_submitted_dt"].notna()].copy()
    if eligible.empty or len(eligible) <= sample_size:
        return eligible.reset_index(drop=True)

    eligible["_ata"] = eligible["JASCCode"].astype(str).str.strip().str[:2]
    rng = random.Random(seed)
    groups = {ata: grp.index.tolist() for ata, grp in eligible.groupby("_ata")}
    chosen: list[int] = []
    remaining_quota = sample_size
    total = len(eligible)

    for ata, idxs in sorted(groups.items()):
        share = max(1, round(sample_size * (len(idxs) / total)))
        take = min(len(idxs), share, remaining_quota)
        if take > 0:
            picked = rng.sample(idxs, take)
            chosen.extend(picked)
            remaining_quota -= take
        if remaining_quota <= 0:
            break

    if remaining_quota > 0:
        leftover = [idx for idx in eligible.index.tolist() if idx not in set(chosen)]
        extra = rng.sample(leftover, min(remaining_quota, len(leftover)))
        chosen.extend(extra)

    return eligible.loc[chosen].drop(columns=["_ata"]).reset_index(drop=True)


def _graded_relevance(hit_part: str, hit_jasc: str, target_part_canon: str, target_jasc: str) -> int:
    if not target_jasc or hit_jasc.strip() != target_jasc:
        return 0
    return 2 if (target_part_canon and canonical_part(hit_part) == target_part_canon) else 1


def _graph_scoped_mask(visible: pd.DataFrame, tail: str, model_key: str) -> pd.Series:
    own = visible["RegistryNNumber"].astype(str).str.strip() == tail.strip()
    if model_key:
        models = visible.apply(_model_key, axis=1)
        return own | (models == model_key)
    return own


def _rank_parts_bm25_scoped(
    visible: pd.DataFrame,
    tail: str,
    model_key: str,
    query_text: str,
    top_records: int = 40,
) -> list[dict]:
    scoped = visible[_graph_scoped_mask(visible, tail, model_key)].copy()
    if scoped.empty:
        return []
    docs = [_doc_text(row) for _, row in scoped.iterrows()]
    scoped["_bm25"] = BM25Index(docs).score(query_text)

    own = scoped[scoped["RegistryNNumber"].astype(str).str.strip() == tail.strip()]
    peers = scoped[scoped["RegistryNNumber"].astype(str).str.strip() != tail.strip()].sort_values(
        "_bm25", ascending=False
    ).head(top_records)

    buckets: dict[str, dict] = {}

    def _add(part: str, weight: float, source: str, record_id: str) -> None:
        key = _normalise_part(part)
        if not key:
            return
        bucket = buckets.setdefault(
            key,
            {"part_name": key, "score": 0.0, "evidence_count": 0, "evidence_record_ids": [], "sources": []},
        )
        bucket["score"] += weight
        if record_id and record_id not in bucket["evidence_record_ids"]:
            bucket["evidence_count"] += 1
            bucket["evidence_record_ids"].append(record_id)
        if source not in bucket["sources"]:
            bucket["sources"].append(source)

    for i, (_, row) in enumerate(own.sort_values("_submitted_dt", ascending=False).iterrows()):
        sym = max(
            _text_similarity(query_text, row.get("Discrepancy", "")),
            _text_similarity(query_text, row.get("PartName", "")),
        )
        if sym < 0.05:
            continue
        _add(row.get("PartName", ""), (1.0 / (i + 1)) * sym * RANK_WEIGHT_ASSET_HISTORY, "same_aircraft", row["OperatorControlNumber"])

    max_bm25 = float(peers["_bm25"].max()) if not peers.empty else 0.0
    for _, row in peers.iterrows():
        norm = (float(row["_bm25"]) / max_bm25) if max_bm25 > 0 else 0.0
        if norm < 0.05:
            continue
        _add(row.get("PartName", ""), norm * RANK_WEIGHT_FLEET_MATCH, "same_model_bm25", row["OperatorControlNumber"])

    ranked = sorted(buckets.values(), key=lambda x: (-x["score"], -x["evidence_count"], x["part_name"]))
    for i, item in enumerate(ranked, start=1):
        item["rank"] = i
        item["score"] = round(item["score"], 4)
        item["evidence_record_ids"] = sorted(item["evidence_record_ids"])
        item["sources"] = sorted(item["sources"])
    return ranked


def _score_mid_context_docs(
    visible: pd.DataFrame,
    ctx: dict,
    query_text: str,
    *,
    is_b0: bool,
) -> pd.DataFrame:
    doc_scores: dict[str, float] = {}
    for i, rec in enumerate(ctx.get("asset_history") or []):
        rid = str(rec.get("record_id", ""))
        if not rid:
            continue
        penalty = RANK_SUPERSEDED_PENALTY if rec.get("is_superseded") else 1.0
        if is_b0:
            w = (1.0 / (i + 1)) * penalty * RANK_WEIGHT_ASSET_HISTORY
        else:
            sym = max(
                _text_similarity(query_text, rec.get("text", "")),
                _text_similarity(query_text, rec.get("part_name", "")),
            )
            if sym < 0.05:
                continue
            w = (1.0 / (i + 1)) * sym * penalty * RANK_WEIGHT_ASSET_HISTORY
        doc_scores[rid] = doc_scores.get(rid, 0.0) + w

    for rec in ctx.get("fleet_matches") or []:
        rid = str(rec.get("record_id", ""))
        if not rid:
            continue
        penalty = RANK_SUPERSEDED_PENALTY if rec.get("is_superseded") else 1.0
        w = float(rec.get("score") or 0.1) * penalty * RANK_WEIGHT_FLEET_MATCH
        doc_scores[rid] = doc_scores.get(rid, 0.0) + w

    if not doc_scores:
        return visible.iloc[0:0]
    matched = visible[visible["OperatorControlNumber"].isin(doc_scores)].copy()
    matched["_score"] = matched["OperatorControlNumber"].map(doc_scores).astype(float)
    return matched.sort_values(["_score", "_submitted_dt"], ascending=[False, False])


def _rank_visible_docs(
    corpus: pd.DataFrame,
    visible: pd.DataFrame,
    query_text: str,
    tail: str,
    model_key: str,
    query_time: datetime,
    ranker: SuiteARanker,
    corpus_vectors: np.ndarray | None,
    embed_backend: EmbeddingBackend | None,
    b6_weights: FittedWeights,
    mid_ctx: dict | None = None,
) -> pd.DataFrame:
    if visible.empty:
        return visible
    if ranker in ("b0", "b1"):
        assert mid_ctx is not None
        return _score_mid_context_docs(visible, mid_ctx, query_text, is_b0=(ranker == "b0"))

    scored = visible.copy()
    if ranker == "b2":
        docs = [_doc_text(row) for _, row in visible.iterrows()]
        scored["_score"] = BM25Index(docs).score(query_text)
    elif ranker == "b2_scoped":
        scoped = scored[_graph_scoped_mask(scored, tail, model_key)].copy()
        if scoped.empty:
            return scoped
        docs = [_doc_text(row) for _, row in scoped.iterrows()]
        scoped["_score"] = BM25Index(docs).score(query_text)
        return scoped.sort_values(["_score", "_submitted_dt"], ascending=[False, False])
    elif ranker == "b3":
        assert corpus_vectors is not None and embed_backend is not None
        scored["_score"] = cosine_scores_for_visible(
            corpus_vectors, corpus, visible, query_text, embed_backend
        )
    elif ranker == "b4":
        own = scored["RegistryNNumber"].astype(str).str.strip() == tail.strip()
        models = scored.apply(_model_key, axis=1)
        same_model = (~own) & bool(model_key) & (models == model_key)
        scored = scored[own | same_model].copy()
        if scored.empty:
            return scored
        own_sub = scored["RegistryNNumber"].astype(str).str.strip() == tail.strip()
        scored["_score"] = np.where(own_sub, 2.0, 1.0)
    elif ranker == "b5":
        assert corpus_vectors is not None and embed_backend is not None
        docs = [_doc_text(row) for _, row in visible.iterrows()]
        bm25 = np.asarray(BM25Index(docs).score(query_text), dtype=float)
        dense = np.asarray(
            cosine_scores_for_visible(corpus_vectors, corpus, visible, query_text, embed_backend),
            dtype=float,
        )
        own = scored["RegistryNNumber"].astype(str).str.strip() == tail.strip()
        models = scored.apply(_model_key, axis=1)
        graph_sig = np.where(own, 2.0, np.where((~own) & bool(model_key) & (models == model_key), 1.0, 0.0))

        bm25_order = np.argsort(-bm25, kind="mergesort")
        dense_order = np.argsort(-dense, kind="mergesort")
        graph_order = np.argsort(-graph_sig, kind="mergesort")
        rrf = np.zeros(len(visible), dtype=float)
        for rank_i, pos in enumerate(bm25_order, start=1):
            if bm25[pos] > 0:
                rrf[pos] += 1.0 / (60 + rank_i)
        for rank_i, pos in enumerate(dense_order, start=1):
            if dense[pos] > 0:
                rrf[pos] += 1.0 / (60 + rank_i)
        for rank_i, pos in enumerate(graph_order, start=1):
            if graph_sig[pos] > 0:
                rrf[pos] += 1.0 / (60 + rank_i)
        scored["_score"] = rrf
    elif ranker == "b6":
        assert corpus_vectors is not None and embed_backend is not None
        feats = build_candidate_features(
            corpus,
            corpus_vectors,
            embed_backend,
            tail,
            query_text,
            query_time,
            query_model_key=model_key,
            exclude_record_ids=None,
            fleet_cap=len(visible),
        )
        if feats is None or feats.empty:
            return visible.iloc[0:0]
        # Filter to records in visible to guarantee exact slice match
        feats = feats[feats["OperatorControlNumber"].isin(visible["OperatorControlNumber"])].copy()
        if feats.empty:
            return visible.iloc[0:0]
        w = b6_weights.normalised()
        scope = _scope_bonus(feats, tail, model_key, w)
        recency = _recency(feats, query_time, w.tau_days)
        bm25_n = _minmax(feats["_bm25"].to_numpy(dtype=np.float32))
        dense_n = _minmax(feats["_dense"].to_numpy(dtype=np.float32))
        scope_n = _minmax(scope)
        recency_n = _minmax(recency)
        feats["_score"] = (
            w.a_bm25 * bm25_n
            + w.b_dense * dense_n
            + w.c_scope * scope_n
            + w.e_recency * recency_n
        )
        return feats.sort_values(["_score", "_submitted_dt"], ascending=[False, False])
    return scored.sort_values(["_score", "_submitted_dt"], ascending=[False, False])


def _resolve_v2_config(config: SuiteAConfig, ranker: SuiteARanker) -> V2Config:
    if config.b7_config is not None:
        return config.b7_config
    if ranker == "b7_lite":
        p = config.b7_lite_config_path or DEFAULT_B7_LITE_CONFIG_PATH
        return V2Config.load(p) if p.is_file() else V2Config(use_dense=False, use_assoc=False, use_graph=False, use_rerank=False)
    p = config.b7_config_path or DEFAULT_B7_CONFIG_PATH
    return V2Config.load(p) if p.is_file() else V2Config(use_dense=False, use_assoc=False, use_graph=False, use_rerank=True)


def _rank_v2_docs(
    prep: V2PreparedCorpus,
    v2_cfg: V2Config,
    reranker: CrossEncoderReranker | None,
    query_text: str,
    start: int,
    end: int,
    excl_pos: set[int],
    k: int,
) -> list[int]:
    bm25 = prep.get_bm25(expand=v2_cfg.expand)
    bm25_scores = bm25.score_prefix(query_text, end, exclude_positions=excl_pos, start=start)
    sub = bm25_scores[start:end].copy()
    for p in excl_pos:
        if start <= p < end:
            sub[p - start] = -1.0
    pos_indices = np.flatnonzero(sub > 0.0)
    if not len(pos_indices):
        return []
    candidate_n = max(k, v2_cfg.rerank_pool if v2_cfg.use_rerank else k)
    take = min(candidate_n, len(pos_indices))
    sub_scores = sub[pos_indices]
    if take < len(pos_indices):
        part_idx = np.argpartition(-sub_scores, take - 1)[:take]
        top_rel = pos_indices[part_idx]
    else:
        top_rel = pos_indices
    top_abs = sorted((start + int(r) for r in top_rel), key=lambda p: (-float(bm25_scores[p]), -p))

    if v2_cfg.use_rerank and v2_cfg.w_rerank > 0 and reranker is not None and reranker.available:
        pool = top_abs[: v2_cfg.rerank_pool]
        records = [(prep.record_ids[p], prep.doc_texts[p]) for p in pool]
        ce_map = reranker.score_records(query_text, records)
        if ce_map:
            bm25_list = [
                {"part_name": str(p), "score": float(bm25_scores[p]), "rank": idx}
                for idx, p in enumerate(pool, start=1)
            ]
            ce_order = sorted(
                [(p, ce_map[prep.record_ids[p]]) for p in pool if prep.record_ids[p] in ce_map],
                key=lambda x: (-float(x[1]), -x[0]),
            )
            ce_list = [
                {"part_name": str(p), "score": float(s), "rank": idx}
                for idx, (p, s) in enumerate(ce_order, start=1)
            ]
            fused = weighted_rrf([bm25_list, ce_list], [v2_cfg.w_bm25, v2_cfg.w_rerank], k=v2_cfg.rrf_k)
            return [int(item["part_name"]) for item in fused[:k]]
    return top_abs[:k]


def _run_suite_a_with_corpus(
    corpus: pd.DataFrame,
    config: SuiteAConfig,
    ranker: SuiteARanker,
    *,
    corpus_vectors: np.ndarray | None = None,
    embed_backend: EmbeddingBackend | None = None,
    v2_prep: V2PreparedCorpus | None = None,
    reranker: CrossEncoderReranker | None = None,
) -> dict:
    years = _split_years(config.splits_path, config.split) if config.splits_path else set()
    queries = stratified_sample_queries(
        corpus, years=years, sample_size=config.sample_size, seed=config.seed
    )

    v2_cfg: V2Config | None = None
    if ranker in ("b7_lite", "b7"):
        v2_cfg = _resolve_v2_config(config, ranker)
        if v2_prep is None:
            v2_prep = V2PreparedCorpus(
                corpus,
                corpus_vectors,
                build_raw_bm25=not v2_cfg.expand,
                build_expanded_bm25=v2_cfg.expand,
            )
        if v2_cfg.use_rerank and v2_cfg.w_rerank > 0 and reranker is None:
            reranker = CrossEncoderReranker(backend=config.rerank_backend, cache_dir=config.rerank_cache_dir)
    elif ranker in ("b3", "b5", "b6") and (corpus_vectors is None or embed_backend is None):
        embed_backend = EmbeddingBackend(kind=config.embedding_backend)
        cache_dir = config.embedding_cache_dir or Path("data/evaluation")
        corpus_vectors = load_or_build_corpus_matrix(corpus, cache_dir, embed_backend)

    b6_weights = DEFAULT_WEIGHTS
    if ranker == "b6":
        wp = config.b6_weights_path or DEFAULT_B6_WEIGHTS_PATH
        if wp.is_file():
            payload = json.loads(wp.read_text(encoding="utf-8"))
            b6_weights = FittedWeights(**payload["weights"])

    recalls: list[float] = []
    mrrs: list[float] = []
    ndcgs: list[float] = []
    top1_hits: list[bool] = []
    top3_hits: list[bool] = []
    top5_hits: list[bool] = []

    jasc_series = corpus["JASCCode"].astype(str).str.strip().to_numpy()
    canon_arr = corpus["_part_canon"].to_numpy()
    total_q = len(queries)

    for q_idx, (_, q) in enumerate(queries.iterrows(), start=1):
        if total_q >= 200 and (q_idx == 1 or q_idx % 200 == 0 or q_idx == total_q):
            print(f"  [Suite A:{ranker}] {q_idx}/{total_q} queries...", flush=True)
        qid = str(q["OperatorControlNumber"])
        q_dt = q["_submitted_dt"]
        if hasattr(q_dt, "to_pydatetime"):
            q_dt = q_dt.to_pydatetime()
        if q_dt.tzinfo is None:
            q_dt = q_dt.replace(tzinfo=timezone.utc)
        target_part_raw = str(q.get("PartName", ""))
        target_part_norm = _normalise_part(target_part_raw)
        target_part_canon = canonical_part(target_part_raw)
        target_jasc = str(q.get("JASCCode", "")).strip()
        tail = str(q.get("RegistryNNumber", "")).strip()
        model_key = _model_key(q)
        q_text = (
            _mask_part_tokens(str(q.get("Discrepancy", "")), target_part_norm)
            if config.mask_part
            else strip_boilerplate(str(q.get("Discrepancy", "")))
        )
        if not q_text:
            continue

        if ranker in ("b7_lite", "b7"):
            assert v2_prep is not None and v2_cfg is not None
            start, end, excl_pos = v2_prep.visible_window(q_dt, {qid}, v2_cfg.fleet_cap)
            top_positions = _rank_v2_docs(v2_prep, v2_cfg, reranker, q_text, start, end, excl_pos, config.k)
            leak_rows = [
                {"record_id": v2_prep.record_ids[p], "_submitted_dt": corpus["_submitted_dt"].iloc[p]}
                for p in top_positions
            ]
            assert_no_leak(qid, q_dt, leak_rows, excluded_ids={qid})
            if end > start:
                max_vis_pos = max((p for p in range(start, end) if p not in excl_pos), default=-1)
                if max_vis_pos >= 0:
                    assert_no_leak(
                        qid,
                        q_dt,
                        [{"record_id": v2_prep.record_ids[max_vis_pos], "_submitted_dt": corpus["_submitted_dt"].iloc[max_vis_pos]}],
                        excluded_ids={qid},
                    )
            rels = [
                _graded_relevance(v2_prep.part_names_raw[p], str(jasc_series[p]), target_part_canon, target_jasc)
                for p in top_positions
            ]
            vis_slice = slice(start, end)
            vis_jasc = jasc_series[vis_slice] == target_jasc
            vis_part = canon_arr[vis_slice] == target_part_canon
            if excl_pos:
                excl_mask = np.ones(end - start, dtype=bool)
                for p in excl_pos:
                    if start <= p < end:
                        excl_mask[p - start] = False
                vis_jasc = vis_jasc & excl_mask
            g2 = int((vis_jasc & vis_part).sum())
            g1 = int((vis_jasc & ~vis_part).sum())
            part_ranks = rank_parts_v2(
                v2_prep,
                tail,
                q_text,
                q_dt,
                v2_cfg,
                embed_backend=embed_backend,
                reranker=reranker,
                query_model_key=model_key,
                exclude_record_ids={qid},
            )
        else:
            visible = visible_before(corpus, q_dt, exclude_record_ids={qid}, fleet_cap=config.fleet_cap)
            assert_no_leak(
                qid,
                q_dt,
                visible[["OperatorControlNumber", "_submitted_dt"]].to_dict("records"),
                excluded_ids={qid},
            )

            mid_ctx = None
            if ranker in ("b0", "b1"):
                repo, asset_id = build_eval_repository(
                    corpus, tail, q_dt, exclude_record_ids={qid}, fleet_cap=config.fleet_cap
                )
                mid_ctx = (
                    build_diagnostic_context_b0(repo, asset_id, q_text)
                    if ranker == "b0"
                    else build_diagnostic_context(repo, asset_id, q_text)
                )

            ranked_docs = _rank_visible_docs(
                corpus,
                visible,
                q_text,
                tail,
                model_key,
                q_dt,
                ranker,
                corpus_vectors,
                embed_backend,
                b6_weights,
                mid_ctx=mid_ctx,
            )
            top_docs = ranked_docs.head(config.k)
            rels = [
                _graded_relevance(str(row.get("PartName", "")), str(row.get("JASCCode", "")), target_part_canon, target_jasc)
                for _, row in top_docs.iterrows()
            ]
            jasc_match = visible["JASCCode"].astype(str).str.strip() == target_jasc
            part_match = visible["_part_canon"] == target_part_canon
            g2 = int((jasc_match & part_match).sum())
            g1 = int((jasc_match & ~part_match).sum())

            if ranker == "b0":
                assert mid_ctx is not None
                part_ranks = rank_diagnostic_checks_b0(mid_ctx)
            elif ranker == "b1":
                assert mid_ctx is not None
                part_ranks = rank_diagnostic_checks(mid_ctx)
            elif ranker == "b2":
                part_ranks = rank_parts_bm25(corpus, tail, q_text, q_dt, exclude_record_ids={qid}, fleet_cap=config.fleet_cap)
            elif ranker == "b2_scoped":
                part_ranks = _rank_parts_bm25_scoped(visible, tail, model_key, q_text)
            elif ranker == "b3":
                assert corpus_vectors is not None and embed_backend is not None
                part_ranks = rank_parts_embed(corpus, corpus_vectors, embed_backend, tail, q_text, q_dt, exclude_record_ids={qid}, fleet_cap=config.fleet_cap)
            elif ranker == "b4":
                part_ranks = rank_parts_graph(corpus, tail, q_dt, query_model_key=model_key, exclude_record_ids={qid}, fleet_cap=config.fleet_cap)
            elif ranker == "b5":
                assert corpus_vectors is not None and embed_backend is not None
                part_ranks = rank_parts_hybrid(corpus, corpus_vectors, embed_backend, tail, q_text, q_dt, exclude_record_ids={qid}, fleet_cap=config.fleet_cap)
            else:
                assert corpus_vectors is not None and embed_backend is not None
                part_ranks = rank_parts_from_features(
                    build_candidate_features(
                        corpus,
                        corpus_vectors,
                        embed_backend,
                        tail,
                        q_text,
                        q_dt,
                        query_model_key=model_key,
                        exclude_record_ids={qid},
                        fleet_cap=config.fleet_cap,
                    ),
                    b6_weights,
                )

        total_rel = g2 + g1
        recalls.append(recall_at_k(rels, total_rel, k=config.k))
        mrrs.append(mrr(rels))
        ndcgs.append(ndcg_at_k(rels, k=config.k, total_grade_counts=(g2, g1)))

        canon_parts = list(dict.fromkeys(canonical_part(r.get("part_name", "")) for r in part_ranks))
        canon_parts = [p for p in canon_parts if p]
        top1_hits.append(top_k_hit(canon_parts, target_part_canon, 1))
        top3_hits.append(top_k_hit(canon_parts, target_part_canon, 3))
        top5_hits.append(top_k_hit(canon_parts, target_part_canon, 5))

    n = len(recalls)
    bs = config.bootstrap_samples
    split_year = {"train": 2023, "tune": 2024, "test": 2025}.get(config.split)
    return {
        "suite": "A-masked" if config.mask_part else "A",
        "ranker": ranker,
        "split": config.split,
        "split_year": split_year,
        "seed": config.seed,
        "k": config.k,
        "queries_evaluated": n,
        "recall_at_10": round(sum(recalls) / n, 4) if n else 0.0,
        "recall_at_10_ci_95": list(bootstrap_mean_ci(recalls, samples=bs, seed=config.seed)) if recalls else [0.0, 0.0],
        "mrr": round(sum(mrrs) / n, 4) if n else 0.0,
        "mrr_ci_95": list(bootstrap_mean_ci(mrrs, samples=bs, seed=config.seed)) if mrrs else [0.0, 0.0],
        "ndcg_at_10": round(sum(ndcgs) / n, 4) if n else 0.0,
        "ndcg_at_10_ci_95": list(bootstrap_mean_ci(ndcgs, samples=bs, seed=config.seed)) if ndcgs else [0.0, 0.0],
        "top1_accuracy": round(sum(top1_hits) / n, 4) if n else 0.0,
        "top3_accuracy": round(sum(top3_hits) / n, 4) if n else 0.0,
        "top5_accuracy": round(sum(top5_hits) / n, 4) if n else 0.0,
        "top1_ci_95": list(bootstrap_top1_ci(top1_hits, samples=bs, seed=config.seed)) if top1_hits else [0.0, 0.0],
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def _prepare_corpus(raw_dir: Path) -> pd.DataFrame:
    corpus = load_sdr_raw(raw_dir)
    corpus = (
        corpus[corpus["_submitted_dt"].notna()]
        .sort_values("_submitted_dt")
        .reset_index(drop=True)
    )
    corpus["_part_canon"] = corpus["PartName"].map(canonical_part)
    return corpus


def run_suite_a(config: SuiteAConfig, ranker: SuiteARanker = "b2") -> dict:
    corpus = _prepare_corpus(config.raw_dir)
    return _run_suite_a_with_corpus(corpus, config, ranker)


def run_suite_a_multi(
    config: SuiteAConfig,
    rankers: Iterable[SuiteARanker] = ALL_SUITE_A_RANKERS,
    *,
    checkpoint_path: Path | None = None,
    resume: bool = False,
) -> list[dict]:
    ranker_list = list(rankers)
    existing_by_ranker: dict[str, dict] = {}
    if resume and checkpoint_path is not None and checkpoint_path.is_file():
        try:
            saved = json.loads(checkpoint_path.read_text(encoding="utf-8"))
            for row in saved.get("runs") or []:
                rk = str(row.get("ranker") or "")
                if rk:
                    existing_by_ranker[rk] = row
        except Exception:
            existing_by_ranker = {}

    pending_rankers = [r for r in ranker_list if r not in existing_by_ranker]
    if not pending_rankers:
        return [existing_by_ranker[r] for r in ranker_list]

    corpus = _prepare_corpus(config.raw_dir)

    needs_embed = any(r in ("b3", "b5", "b6") for r in pending_rankers)
    embed_backend = EmbeddingBackend(kind=config.embedding_backend) if needs_embed else None
    corpus_vectors = None
    if needs_embed and embed_backend is not None:
        cache_dir = config.embedding_cache_dir or Path("data/evaluation")
        corpus_vectors = load_or_build_corpus_matrix(corpus, cache_dir, embed_backend)

    needs_v2 = any(r in ("b7_lite", "b7") for r in pending_rankers)
    v2_prep = V2PreparedCorpus(corpus, corpus_vectors, build_raw_bm25=False, build_expanded_bm25=True) if needs_v2 else None
    reranker = CrossEncoderReranker(backend=config.rerank_backend, cache_dir=config.rerank_cache_dir) if ("b7" in pending_rankers) else None

    for r in ranker_list:
        if r in existing_by_ranker:
            print(f"[Suite A] skipping {r} (already in checkpoint)", flush=True)
            continue
        print(f"[Suite A] running {r} (split={config.split}, masked={config.mask_part})...", flush=True)
        existing_by_ranker[r] = _run_suite_a_with_corpus(
            corpus,
            config,
            r,
            corpus_vectors=corpus_vectors,
            embed_backend=embed_backend,
            v2_prep=v2_prep,
            reranker=reranker,
        )
        if checkpoint_path is not None:
            ordered = [existing_by_ranker[k] for k in ranker_list if k in existing_by_ranker]
            payload = {
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "suite": "A-masked" if config.mask_part else "A",
                "split": config.split,
                "seed": config.seed,
                "sample_size": config.sample_size,
                "runs": ordered,
            }
            checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
            checkpoint_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    return [existing_by_ranker[r] for r in ranker_list if r in existing_by_ranker]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Suite A system identification benchmark")
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--splits", type=Path, default=Path("data/evaluation/splits.json"))
    parser.add_argument("--split", choices=("train", "tune", "test", "all"), default="test")
    parser.add_argument(
        "--ranker",
        choices=(*ALL_SUITE_A_RANKERS, "all"),
        default="b2",
    )
    parser.add_argument("--sample-size", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--mask-part", action="store_true")
    parser.add_argument("--embedding-backend", choices=("fastembed", "hashing"), default="fastembed")
    parser.add_argument("--embedding-cache-dir", type=Path, default=Path("data/evaluation"))
    parser.add_argument("--rerank-backend", choices=("fastembed", "none"), default="fastembed")
    parser.add_argument("--rerank-cache-dir", type=Path, default=None)
    parser.add_argument("--bootstrap-samples", type=int, default=1000)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--out-masked", type=Path, default=None)
    args = parser.parse_args()

    cfg = SuiteAConfig(
        raw_dir=args.raw_dir,
        splits_path=args.splits if args.splits.is_file() else None,
        split=args.split,
        sample_size=args.sample_size,
        seed=args.seed,
        mask_part=args.mask_part,
        embedding_backend=args.embedding_backend,
        embedding_cache_dir=args.embedding_cache_dir,
        rerank_backend=args.rerank_backend,
        rerank_cache_dir=args.rerank_cache_dir,
        bootstrap_samples=args.bootstrap_samples,
    )
    rankers: tuple[SuiteARanker, ...] = ALL_SUITE_A_RANKERS if args.ranker == "all" else (args.ranker,)  # type: ignore[assignment]
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "suite": "A-masked" if cfg.mask_part else "A",
        "split": cfg.split,
        "seed": cfg.seed,
        "sample_size": cfg.sample_size,
        "runs": run_suite_a_multi(cfg, rankers=rankers, checkpoint_path=args.out, resume=args.resume),
    }
    text = json.dumps(payload, indent=2)
    print(text)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    if args.out_masked:
        masked_cfg = SuiteAConfig(
            raw_dir=cfg.raw_dir,
            splits_path=cfg.splits_path,
            split=cfg.split,
            sample_size=cfg.sample_size,
            seed=cfg.seed,
            mask_part=True,
            embedding_backend=cfg.embedding_backend,
            embedding_cache_dir=cfg.embedding_cache_dir,
            rerank_backend=cfg.rerank_backend,
            rerank_cache_dir=cfg.rerank_cache_dir,
            bootstrap_samples=cfg.bootstrap_samples,
        )
        masked_payload = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "suite": "A-masked",
            "split": masked_cfg.split,
            "seed": masked_cfg.seed,
            "sample_size": masked_cfg.sample_size,
            "runs": run_suite_a_multi(masked_cfg, rankers=rankers, checkpoint_path=args.out_masked, resume=args.resume),
        }
        masked_text = json.dumps(masked_payload, indent=2)
        args.out_masked.parent.mkdir(parents=True, exist_ok=True)
        args.out_masked.write_text(masked_text, encoding="utf-8")


if __name__ == "__main__":
    main()
