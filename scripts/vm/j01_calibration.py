#!/usr/bin/env python3
"""J01 calibration night benchmark inside the capped VM container.

Measures four real rates on the VM without touching 2025:
1. 1,000 BAAI/bge-small-en-v1.5 embeddings (fastembed ONNX)
2. 1 full-corpus PrefixBM25 build (~196k rows)
3. 50 phi4-mini integrity classifications (masked 2024 pairs via halite-ollama)
4. 50 B7 (hybrid_v2) rankings on 2024 tune pairs
"""
from __future__ import annotations

import argparse
import json
import os
import resource
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

BACKEND_ROOT = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from evaluation.bm25_prefix import PrefixBM25
from evaluation.corpus import load_sdr_raw
from evaluation.embeddings import DEFAULT_MODEL, EmbeddingBackend, doc_text
from evaluation.rank_b7 import V2Config, V2PreparedCorpus, rank_parts_v2
from evaluation.rerank import CrossEncoderReranker
from integrity.bench.masking import mask_text
from integrity.classify import classify_pair
from services.groq_service import GroqService

PKT = timezone(timedelta(hours=5))


def _rss_mb() -> float:
    """Current process peak RSS in MiB (Linux ru_maxrss is in KiB)."""
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 2)


def _save_summary(out_path: Path, summary: dict) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


def _ensure_fastembed() -> None:
    try:
        import fastembed  # noqa: F401
        return
    except ImportError:
        req = BACKEND_ROOT / "requirements-eval.txt"
        print(f"[J01] installing offline eval dependencies from {req}...", flush=True)
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", str(req)], check=True)


def run_calibration(
    *,
    raw_dir: Path,
    pairs_path: Path,
    out_path: Path,
    ollama_base_url: str,
    n_embed: int = 1000,
    n_classify: int = 50,
    n_rank: int = 50,
    resume: bool = False,
) -> dict:
    if resume and out_path.is_file():
        summary = json.loads(out_path.read_text(encoding="utf-8"))
        summary["resumed_at"] = datetime.now(PKT).isoformat()
    else:
        summary = {
            "job_id": "J01-20261230-calibration",
            "started_at": datetime.now(PKT).isoformat(),
            "split_used": "2023+2024 only for queries/pairs; full raw corpus for BM25/embed speed",
            "tasks": {},
        }
    _save_summary(out_path, summary)

    print(f"[J01] Loading raw corpus from {raw_dir}...", flush=True)
    t0 = time.perf_counter()
    corpus = load_sdr_raw(raw_dir)
    corpus = corpus[corpus["_submitted_dt"].notna()].sort_values("_submitted_dt").reset_index(drop=True)
    corpus_load_s = round(time.perf_counter() - t0, 2)
    n_corpus = len(corpus)
    summary["corpus_rows"] = n_corpus
    summary["corpus_load_seconds"] = corpus_load_s
    print(f"[J01] Loaded {n_corpus} rows in {corpus_load_s:.2f}s (rss={_rss_mb():.1f} MB)", flush=True)

    # Task 1: 1,000 embeddings (fastembed BAAI/bge-small-en-v1.5)
    _ensure_fastembed()
    if "embeddings_1000" not in summary["tasks"]:
        print(f"[J01] Task 1: timing {n_embed} embeddings ({DEFAULT_MODEL})...", flush=True)
        embed_backend = EmbeddingBackend(kind="fastembed", model_name=DEFAULT_MODEL)
        t_warm = time.perf_counter()
        _ = embed_backend.encode([doc_text(corpus.iloc[0])])
        model_init_s = round(time.perf_counter() - t_warm, 2)

        embed_texts = [doc_text(row) for _, row in corpus.iloc[:n_embed].iterrows()]
        t_emb = time.perf_counter()
        vecs = embed_backend.encode(embed_texts)
        emb_s = round(time.perf_counter() - t_emb, 2)
        docs_per_sec = round(n_embed / max(emb_s, 1e-6), 2)
        full_embed_hours = round((n_corpus / max(docs_per_sec, 1e-6)) / 3600.0, 2)
        summary["tasks"]["embeddings_1000"] = {
            "n": n_embed,
            "shape": list(vecs.shape),
            "model_init_seconds": model_init_s,
            "encode_seconds": emb_s,
            "docs_per_sec": docs_per_sec,
            "extrapolated_full_corpus_hours": full_embed_hours,
            "rss_mb": _rss_mb(),
        }
        _save_summary(out_path, summary)
        print(f"[J01] Task 1 done: {emb_s:.2f}s ({docs_per_sec:.1f} docs/s -> ~{full_embed_hours:.2f}h full)", flush=True)
    else:
        print("[J01] Task 1 skipped (already recorded in summary)", flush=True)

    # Task 2: 1 full-corpus PrefixBM25 build
    if "bm25_full_build" not in summary["tasks"]:
        print(f"[J01] Task 2: building PrefixBM25 over {n_corpus} rows...", flush=True)
        doc_texts_all = [
            f"{p} {d}".strip()
            for p, d in zip(corpus["PartName"].astype(str), corpus["Discrepancy"].astype(str))
        ]
        t_bm25 = time.perf_counter()
        bm25_idx = PrefixBM25(doc_texts_all, expand=True)
        bm25_build_s = round(time.perf_counter() - t_bm25, 2)
        summary["tasks"]["bm25_full_build"] = {
            "n_docs": bm25_idx.n_total,
            "vocab_size": len(bm25_idx.postings),
            "build_seconds": bm25_build_s,
            "rss_mb": _rss_mb(),
        }
        _save_summary(out_path, summary)
        print(f"[J01] Task 2 done: {bm25_build_s:.2f}s (vocab={len(bm25_idx.postings)}, rss={_rss_mb():.1f} MB)", flush=True)
        del bm25_idx, doc_texts_all
        import gc
        gc.collect()
    else:
        print("[J01] Task 2 skipped (already recorded in summary)", flush=True)

    pairs_df = pd.read_csv(pairs_path, dtype=str).fillna("")
    pairs_2024 = pairs_df[pairs_df["source_year"].astype(str) == "2024"].reset_index(drop=True)
    by_id = corpus.set_index("OperatorControlNumber", drop=False)

    # Task 3: 50 phi4-mini classifications on masked 2024 pairs
    if "phi4_mini_classify_50" not in summary["tasks"]:
        print(f"[J01] Task 3: timing {n_classify} phi4-mini classifications against {ollama_base_url}...", flush=True)
        llm = GroqService(
            api_key="ollama",
            model="phi4-mini",
            demo_mode=False,
            provider="openai_compatible",
            openai_compat_base_url=ollama_base_url,
            request_timeout_s=120.0,
        )
        pair_latencies: list[float] = []
        votes_total = 0
        parse_failures = 0
        tested_pairs = 0
        for _, prow in pairs_2024.iterrows():
            if tested_pairs >= n_classify:
                break
            sup_id = prow["superseding_record_id"]
            prior_id = prow["superseded_record_id"]
            if sup_id not in by_id.index or prior_id not in by_id.index:
                continue
            new_row = by_id.loc[sup_id]
            prior_row = by_id.loc[prior_id]
            if isinstance(new_row, pd.DataFrame):
                new_row = new_row.iloc[0]
            if isinstance(prior_row, pd.DataFrame):
                prior_row = prior_row.iloc[0]
            new_rec = {
                "record_id": sup_id,
                "occurred_at": str(new_row["DifficultyDate"]),
                "text": mask_text(str(new_row["Discrepancy"]), "M2", extra_ids=(prior_id,)),
            }
            prior_rec = {
                "record_id": prior_id,
                "occurred_at": str(prior_row["DifficultyDate"]),
                "text": mask_text(str(prior_row["Discrepancy"]), "M2", extra_ids=(sup_id,)),
            }
            t_c = time.perf_counter()
            res = classify_pair(llm, new_rec, prior_rec, analysis_mode="cascade")
            pair_latencies.append(time.perf_counter() - t_c)
            votes_total += int(res.get("passes", 0) or 0)
            if res.get("parse_failed"):
                parse_failures += 1
            tested_pairs += 1
            if tested_pairs % 10 == 0:
                print(f"[J01] Task 3 progress: {tested_pairs}/{n_classify}", flush=True)

        cls_total_s = round(sum(pair_latencies), 2)
        cls_mean_s = round(cls_total_s / max(tested_pairs, 1), 2)
        cls_p95_s = round(float(np.percentile(pair_latencies, 95)), 2) if pair_latencies else 0.0
        summary["tasks"]["phi4_mini_classify_50"] = {
            "n_pairs": tested_pairs,
            "total_votes": votes_total,
            "parse_failures": parse_failures,
            "total_seconds": cls_total_s,
            "mean_seconds_per_pair": cls_mean_s,
            "p95_seconds_per_pair": cls_p95_s,
            "extrapolated_1000_pairs_hours": round((cls_mean_s * 1000) / 3600.0, 2),
            "rss_mb": _rss_mb(),
        }
        _save_summary(out_path, summary)
        print(f"[J01] Task 3 done: {cls_total_s:.2f}s for {tested_pairs} pairs (mean={cls_mean_s:.2f}s)", flush=True)
    else:
        print("[J01] Task 3 skipped (already recorded in summary)", flush=True)

    # Task 4: 50 B7 rankings on 2024 tune pairs (V2PreparedCorpus + B7-lite config)
    print(f"[J01] Task 4: preparing V2PreparedCorpus and timing {n_rank} B7 rankings on 2024...", flush=True)
    t_prep = time.perf_counter()
    prep = V2PreparedCorpus(corpus, build_raw_bm25=False, build_expanded_bm25=True)
    prep_s = round(time.perf_counter() - t_prep, 2)
    b7_cfg = V2Config.load(BACKEND_ROOT / "evaluation" / "params" / "b7_lite_config_v1.json")

    rank_latencies: list[float] = []
    ranked_count = 0
    for _, prow in pairs_2024.iterrows():
        if ranked_count >= n_rank:
            break
        orig_id = prow["superseded_record_id"]
        sup_id = prow["superseding_record_id"]
        if orig_id not in prep.ocn_to_pos:
            continue
        pos = prep.ocn_to_pos[orig_id]
        query_dt = corpus["_submitted_dt"].iloc[pos]
        if isinstance(query_dt, pd.Timestamp):
            query_dt = query_dt.to_pydatetime()
        symptom = prep.discrepancies[pos]
        tail = prep.tails[pos]
        model_key = prep.model_keys[pos]
        t_r = time.perf_counter()
        _ = rank_parts_v2(
            prep,
            tail,
            symptom,
            query_dt,
            b7_cfg,
            query_model_key=model_key,
            exclude_record_ids={orig_id, sup_id},
        )
        rank_latencies.append(time.perf_counter() - t_r)
        ranked_count += 1
        if ranked_count % 10 == 0:
            print(f"[J01] Task 4 progress: {ranked_count}/{n_rank}", flush=True)

    rank_total_s = round(sum(rank_latencies), 2)
    rank_mean_ms = round((rank_total_s / max(ranked_count, 1)) * 1000.0, 2)
    rank_p95_ms = round(float(np.percentile(rank_latencies, 95)) * 1000.0, 2) if rank_latencies else 0.0
    summary["tasks"]["b7_rankings_50"] = {
        "n_queries": ranked_count,
        "config": "b7_lite_config_v1",
        "prep_seconds": prep_s,
        "query_total_seconds": rank_total_s,
        "mean_ms_per_query": rank_mean_ms,
        "p95_ms_per_query": rank_p95_ms,
        "extrapolated_2000_queries_minutes": round((prep_s + (rank_mean_ms / 1000.0) * 2000) / 60.0, 2),
        "rss_mb": _rss_mb(),
    }

    # Also measure B7 full (with cross-encoder reranker) on 20 queries for Suite A/B estimates
    rerank_cfg = V2Config.load(BACKEND_ROOT / "evaluation" / "params" / "b7_config_v1.json")
    reranker = CrossEncoderReranker(backend="fastembed", cache_dir=None)
    rerank_latencies: list[float] = []
    rerank_count = 0
    for _, prow in pairs_2024.iterrows():
        if rerank_count >= 20:
            break
        orig_id = prow["superseded_record_id"]
        sup_id = prow["superseding_record_id"]
        if orig_id not in prep.ocn_to_pos:
            continue
        pos = prep.ocn_to_pos[orig_id]
        query_dt = corpus["_submitted_dt"].iloc[pos]
        if isinstance(query_dt, pd.Timestamp):
            query_dt = query_dt.to_pydatetime()
        t_r = time.perf_counter()
        _ = rank_parts_v2(
            prep,
            prep.tails[pos],
            prep.discrepancies[pos],
            query_dt,
            rerank_cfg,
            reranker=reranker,
            query_model_key=prep.model_keys[pos],
            exclude_record_ids={orig_id, sup_id},
        )
        rerank_latencies.append(time.perf_counter() - t_r)
        rerank_count += 1
    rr_total_s = round(sum(rerank_latencies), 2)
    rr_mean_ms = round((rr_total_s / max(rerank_count, 1)) * 1000.0, 2)
    summary["tasks"]["b7_rerank_20"] = {
        "n_queries": rerank_count,
        "config": "b7_config_v1",
        "query_total_seconds": rr_total_s,
        "mean_ms_per_query": rr_mean_ms,
        "extrapolated_2000_queries_minutes": round((prep_s + (rr_mean_ms / 1000.0) * 2000) / 60.0, 2),
        "rss_mb": _rss_mb(),
    }
    summary["finished_at"] = datetime.now(PKT).isoformat()
    _save_summary(out_path, summary)
    print(f"[J01] Task 4 done: prep={prep_s:.2f}s, {ranked_count} queries={rank_total_s:.2f}s ({rank_mean_ms:.1f} ms/q)", flush=True)
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run J01 VM calibration tasks")
    parser.add_argument("--raw-dir", type=Path, default=Path("/data/raw"))
    parser.add_argument("--pairs", type=Path, default=Path("/data/processed/correction_pairs.csv"))
    parser.add_argument("--out", type=Path, default=Path("/outputs/j01_summary.json"))
    parser.add_argument("--ollama-url", default=os.environ.get("OLLAMA_BASE_URL", "http://halite-ollama:11434/v1"))
    parser.add_argument("--n-embed", type=int, default=1000)
    parser.add_argument("--n-classify", type=int, default=50)
    parser.add_argument("--n-rank", type=int, default=50)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args(argv)
    run_calibration(
        raw_dir=args.raw_dir,
        pairs_path=args.pairs,
        out_path=args.out,
        ollama_base_url=args.ollama_url,
        n_embed=args.n_embed,
        n_classify=args.n_classify,
        n_rank=args.n_rank,
        resume=args.resume,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
