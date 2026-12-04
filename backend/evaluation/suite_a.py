"""Suite A — system identification at scale (BENCHMARK_PROTOCOL.md & AGENT_GUIDE_UMAR.md §5.1)."""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from common.faa_text import CITATION_RE, strip_boilerplate
from evaluation.bm25 import BM25Index
from evaluation.corpus import _normalise_part, load_sdr_raw
from evaluation.embeddings import BackendKind, EmbeddingBackend, cosine_scores_for_visible, load_or_build_corpus_matrix
from evaluation.graph_builder import visible_before
from evaluation.metrics import bootstrap_top1_ci, mrr, ndcg_at_k, recall_at_k, top_k_hit
from evaluation.protocol import assert_no_leak
from evaluation.rank_b2 import _doc_text, rank_parts_bm25
from evaluation.rank_b3 import rank_parts_embed
from evaluation.rank_b4 import _model_key, rank_parts_graph
from evaluation.rank_b5 import rank_parts_hybrid
from evaluation.suite_b import _split_years

SuiteARanker = Literal["b2", "b3", "b4", "b5"]


@dataclass
class SuiteAConfig:
    raw_dir: Path
    splits_path: Path | None = None
    split: Literal["tune", "test", "all"] = "test"
    sample_size: int = 2000
    seed: int = 42
    k: int = 10
    mask_part: bool = False
    fleet_cap: int = 2500
    embedding_backend: BackendKind = "fastembed"
    embedding_cache_dir: Path | None = None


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


def _graded_relevance(hit_row: pd.Series, target_part: str, target_jasc: str) -> int:
    hit_part = _normalise_part(str(hit_row.get("PartName", "")))
    hit_jasc = str(hit_row.get("JASCCode", "")).strip()
    if not target_jasc or hit_jasc != target_jasc:
        return 0
    return 2 if (target_part and hit_part == target_part) else 1


def _rank_visible_docs(
    corpus: pd.DataFrame,
    visible: pd.DataFrame,
    query_text: str,
    tail: str,
    model_key: str,
    ranker: SuiteARanker,
    corpus_vectors: np.ndarray | None,
    embed_backend: EmbeddingBackend | None,
) -> pd.DataFrame:
    if visible.empty:
        return visible
    scored = visible.copy()
    if ranker == "b2":
        docs = [_doc_text(row) for _, row in visible.iterrows()]
        scored["_score"] = BM25Index(docs).score(query_text)
    elif ranker == "b3":
        assert corpus_vectors is not None and embed_backend is not None
        scored["_score"] = cosine_scores_for_visible(
            corpus_vectors, corpus, visible, query_text, embed_backend
        )
    elif ranker == "b4":
        own = scored["RegistryNNumber"].astype(str).str.strip() == tail
        models = scored.apply(_model_key, axis=1)
        same_model = (~own) & bool(model_key) & (models == model_key)
        scored["_score"] = np.where(own, 2.0, np.where(same_model, 1.0, 0.0))
    else:
        assert corpus_vectors is not None and embed_backend is not None
        docs = [_doc_text(row) for _, row in visible.iterrows()]
        bm25 = np.asarray(BM25Index(docs).score(query_text), dtype=float)
        dense = np.asarray(
            cosine_scores_for_visible(corpus_vectors, corpus, visible, query_text, embed_backend),
            dtype=float,
        )
        bm25_order = np.argsort(-bm25, kind="mergesort")
        dense_order = np.argsort(-dense, kind="mergesort")
        rrf = np.zeros(len(visible), dtype=float)
        for rank_i, pos in enumerate(bm25_order, start=1):
            if bm25[pos] > 0:
                rrf[pos] += 1.0 / (60 + rank_i)
        for rank_i, pos in enumerate(dense_order, start=1):
            if dense[pos] > 0:
                rrf[pos] += 1.0 / (60 + rank_i)
        scored["_score"] = rrf
    return scored.sort_values(["_score", "_submitted_dt"], ascending=[False, False])


def run_suite_a(config: SuiteAConfig, ranker: SuiteARanker = "b2") -> dict:
    corpus = load_sdr_raw(config.raw_dir)
    corpus = (
        corpus[corpus["_submitted_dt"].notna()]
        .sort_values("_submitted_dt")
        .reset_index(drop=True)
    )
    years = _split_years(config.splits_path, config.split) if config.splits_path else set()
    queries = stratified_sample_queries(
        corpus, years=years, sample_size=config.sample_size, seed=config.seed
    )

    embed_backend: EmbeddingBackend | None = None
    corpus_vectors = None
    if ranker in ("b3", "b5"):
        embed_backend = EmbeddingBackend(kind=config.embedding_backend)
        cache_dir = config.embedding_cache_dir or Path("data/evaluation")
        corpus_vectors = load_or_build_corpus_matrix(corpus, cache_dir, embed_backend)

    recalls: list[float] = []
    mrrs: list[float] = []
    ndcgs: list[float] = []
    top1_hits: list[bool] = []
    top3_hits: list[bool] = []
    top5_hits: list[bool] = []

    for _, q in queries.iterrows():
        qid = str(q["OperatorControlNumber"])
        q_dt = q["_submitted_dt"]
        if hasattr(q_dt, "to_pydatetime"):
            q_dt = q_dt.to_pydatetime()
        if q_dt.tzinfo is None:
            q_dt = q_dt.replace(tzinfo=timezone.utc)
        target_part = _normalise_part(str(q.get("PartName", "")))
        target_jasc = str(q.get("JASCCode", "")).strip()
        tail = str(q.get("RegistryNNumber", "")).strip()
        q_text = (
            _mask_part_tokens(str(q.get("Discrepancy", "")), target_part)
            if config.mask_part
            else strip_boilerplate(str(q.get("Discrepancy", "")))
        )
        if not q_text:
            continue

        visible = visible_before(
            corpus, q_dt, exclude_record_ids={qid}, fleet_cap=config.fleet_cap
        )
        assert_no_leak(qid, q_dt, visible.to_dict("records"), excluded_ids={qid})

        ranked_docs = _rank_visible_docs(
            corpus,
            visible,
            q_text,
            tail,
            _model_key(q),
            ranker,
            corpus_vectors,
            embed_backend,
        )
        top_docs = ranked_docs.head(config.k)
        rels = [_graded_relevance(row, target_part, target_jasc) for _, row in top_docs.iterrows()]

        jasc_match = visible["JASCCode"].astype(str).str.strip() == target_jasc
        part_match = visible["_part_norm"] == target_part
        g2 = int((jasc_match & part_match).sum())
        g1 = int((jasc_match & ~part_match).sum())
        total_rel = g2 + g1

        recalls.append(recall_at_k(rels, total_rel, k=config.k))
        mrrs.append(mrr(rels))
        ndcgs.append(ndcg_at_k(rels, k=config.k, total_grade_counts=(g2, g1)))

        if ranker == "b2":
            part_ranks = rank_parts_bm25(corpus, tail, q_text, q_dt, exclude_record_ids={qid}, fleet_cap=config.fleet_cap)
        elif ranker == "b3":
            assert corpus_vectors is not None and embed_backend is not None
            part_ranks = rank_parts_embed(corpus, corpus_vectors, embed_backend, tail, q_text, q_dt, exclude_record_ids={qid}, fleet_cap=config.fleet_cap)
        elif ranker == "b4":
            part_ranks = rank_parts_graph(corpus, tail, q_dt, query_model_key=_model_key(q), exclude_record_ids={qid}, fleet_cap=config.fleet_cap)
        else:
            assert corpus_vectors is not None and embed_backend is not None
            part_ranks = rank_parts_hybrid(corpus, corpus_vectors, embed_backend, tail, q_text, q_dt, exclude_record_ids={qid}, fleet_cap=config.fleet_cap)
        parts = [_normalise_part(r.get("part_name", "")) for r in part_ranks if _normalise_part(r.get("part_name", ""))]
        top1_hits.append(top_k_hit(parts, target_part, 1))
        top3_hits.append(top_k_hit(parts, target_part, 3))
        top5_hits.append(top_k_hit(parts, target_part, 5))

    n = len(recalls)
    return {
        "suite": "A-masked" if config.mask_part else "A",
        "ranker": ranker,
        "split": config.split,
        "seed": config.seed,
        "queries_evaluated": n,
        "recall_at_10": round(sum(recalls) / n, 4) if n else 0.0,
        "mrr": round(sum(mrrs) / n, 4) if n else 0.0,
        "ndcg_at_10": round(sum(ndcgs) / n, 4) if n else 0.0,
        "top1_accuracy": round(sum(top1_hits) / n, 4) if n else 0.0,
        "top3_accuracy": round(sum(top3_hits) / n, 4) if n else 0.0,
        "top5_accuracy": round(sum(top5_hits) / n, 4) if n else 0.0,
        "top1_ci_95": list(bootstrap_top1_ci(top1_hits)) if top1_hits else [0.0, 0.0],
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Suite A system identification benchmark")
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--splits", type=Path, default=Path("data/evaluation/splits.json"))
    parser.add_argument("--split", choices=("tune", "test", "all"), default="test")
    parser.add_argument("--ranker", choices=("b2", "b3", "b4", "b5", "all"), default="b2")
    parser.add_argument("--sample-size", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--mask-part", action="store_true")
    parser.add_argument("--embedding-backend", choices=("fastembed", "hashing"), default="fastembed")
    parser.add_argument("--embedding-cache-dir", type=Path, default=Path("data/evaluation"))
    parser.add_argument("--out", type=Path, default=None)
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
    )
    rankers: tuple[SuiteARanker, ...] = ("b2", "b3", "b4", "b5") if args.ranker == "all" else (args.ranker,)  # type: ignore[assignment]
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "runs": [run_suite_a(cfg, ranker=r) for r in rankers],
    }
    text = json.dumps(payload, indent=2)
    print(text)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
