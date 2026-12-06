"""Greedy 2024-only tuning for B7 (`hybrid_v2`) and B7-lite (refuses test split)."""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from common.part_canon import canonical_part
from evaluation.assoc import SymptomPartAssociation
from evaluation.corpus import _normalise_part, load_sdr_raw
from evaluation.embeddings import EmbeddingBackend, load_or_build_corpus_matrix
from evaluation.metrics import bootstrap_top1_ci, top_k_hit
from evaluation.rank_b7 import (
    V2Config,
    V2PreparedCorpus,
    compute_dense_channel,
    compute_graph_channel,
    compute_lexical_channel,
    compute_rerank_channel,
)
from evaluation.rerank import CrossEncoderReranker
from evaluation.rrf import weighted_rrf
from evaluation.suite_b import _assoc_fit_years, _load_pairs, _model_key_from_row, _row_source_year, _split_years

DEFAULT_OUT = Path("../docs/work/umar/retrieval_v2/b7_tune_2024.json")
DEFAULT_FULL_PARAM = Path("evaluation/params/b7_config_v1.json")
DEFAULT_LITE_PARAM = Path("evaluation/params/b7_lite_config_v1.json")


def _extract_queries(
    corpus: pd.DataFrame,
    pairs: pd.DataFrame,
) -> list[dict[str, Any]]:
    corpus_index = corpus.set_index("OperatorControlNumber")
    queries: list[dict[str, Any]] = []
    for _, pair in pairs.iterrows():
        old_id = pair["superseded_record_id"]
        new_id = pair["superseding_record_id"]
        target = pair["_part_target"]
        canon_target = pair["_part_target_canon"] or canonical_part(target)
        if not target or old_id not in corpus_index.index:
            continue
        old_row = corpus_index.loc[old_id]
        query_time = old_row["_submitted_dt"]
        if query_time is None or pd.isna(query_time):
            continue
        if isinstance(query_time, pd.Timestamp):
            query_time = query_time.to_pydatetime()
        if query_time.tzinfo is None:
            query_time = query_time.replace(tzinfo=timezone.utc)
        tail = old_row["RegistryNNumber"].strip() or pair["tail_number"].strip()
        symptom = old_row["Discrepancy"].strip()
        if not tail or not symptom:
            continue
        queries.append(
            {
                "old_id": old_id,
                "new_id": new_id,
                "tail": tail,
                "symptom": symptom,
                "query_time": query_time,
                "query_model_key": _model_key_from_row(old_row),
                "target": target,
                "canon_target": canon_target,
            }
        )
    return queries


class _ChannelCache:
    """Caches per-query channel ranked lists and windows so RRF weight sweeps are instant."""

    def __init__(
        self,
        prep: V2PreparedCorpus,
        queries: list[dict[str, Any]],
        embed_backend: EmbeddingBackend | None,
        q_vecs: Any,
        assoc_canon: SymptomPartAssociation,
        assoc_raw: SymptomPartAssociation,
        reranker: CrossEncoderReranker | None,
    ) -> None:
        self.prep = prep
        self.queries = queries
        self.embed_backend = embed_backend
        self.q_vecs = q_vecs
        self.assoc_canon = assoc_canon
        self.assoc_raw = assoc_raw
        self.reranker = reranker
        self._win: dict[int | None, list[tuple[int, int, set[int]]]] = {}
        self._lex: dict[tuple[bool, bool, int | None, int], tuple[list[list[dict]], list[list[tuple[str, str, str]]]]] = {}
        self._dense: dict[tuple[bool, int | None, int], tuple[list[list[dict]], list[list[tuple[str, str, str]]]]] = {}
        self._graph: dict[tuple[bool, int | None], list[list[dict]]] = {}
        self._assoc: dict[tuple[bool, float], list[list[dict]]] = {}
        self._rerank: dict[tuple[bool, bool, int | None, int], list[list[dict]]] = {}

    def windows(self, fleet_cap: int | None) -> list[tuple[int, int, set[int]]]:
        if fleet_cap not in self._win:
            self._win[fleet_cap] = [
                self.prep.visible_window(q["query_time"], {q["new_id"]}, fleet_cap)
                for q in self.queries
            ]
        return self._win[fleet_cap]

    def lexical(self, expand: bool, canon: bool, fleet_cap: int | None, top_records: int):
        key = (expand, canon, fleet_cap, top_records)
        if key not in self._lex:
            wins = self.windows(fleet_cap)
            lists, pools = [], []
            for q, (s, e, ex) in zip(self.queries, wins):
                lst, pool = compute_lexical_channel(
                    self.prep, q["tail"], q["symptom"], s, e, ex,
                    expand=expand, canon=canon, top_records=top_records, rerank_pool=50,
                )
                lists.append(lst)
                pools.append(pool)
            self._lex[key] = (lists, pools)
        return self._lex[key]

    def dense(self, canon: bool, fleet_cap: int | None, top_records: int):
        key = (canon, fleet_cap, top_records)
        if key not in self._dense:
            if self.prep.norm_vectors is None or self.q_vecs is None:
                empty = [[] for _ in self.queries]
                self._dense[key] = (empty, empty)
            else:
                wins = self.windows(fleet_cap)
                lists, pools = [], []
                for idx, (q, (s, e, ex)) in enumerate(zip(self.queries, wins)):
                    lst, pool = compute_dense_channel(
                        self.prep, self.embed_backend, q["tail"], q["symptom"], s, e, ex,
                        canon=canon, top_records=top_records, rerank_pool=50, query_vec=self.q_vecs[idx],
                    )
                    lists.append(lst)
                    pools.append(pool)
                self._dense[key] = (lists, pools)
        return self._dense[key]

    def graph(self, canon: bool, fleet_cap: int | None):
        key = (canon, fleet_cap)
        if key not in self._graph:
            wins = self.windows(fleet_cap)
            self._graph[key] = [
                compute_graph_channel(
                    self.prep, q["tail"], s, e, ex,
                    canon=canon, query_model_key=q["query_model_key"],
                )
                for q, (s, e, ex) in zip(self.queries, wins)
            ]
        return self._graph[key]

    def assoc(self, canon: bool, assoc_lambda: float):
        key = (canon, assoc_lambda)
        if key not in self._assoc:
            model = self.assoc_canon if canon else self.assoc_raw
            self._assoc[key] = [
                model.score(q["symptom"], assoc_lambda=assoc_lambda, top_k=50)
                for q in self.queries
            ]
        return self._assoc[key]

    def rerank(self, expand: bool, canon: bool, fleet_cap: int | None, top_records: int):
        key = (expand, canon, fleet_cap, top_records)
        if key not in self._rerank:
            if self.reranker is None or not self.reranker.available:
                self._rerank[key] = [[] for _ in self.queries]
            else:
                _, lex_pools = self.lexical(expand, canon, fleet_cap, top_records)
                _, dense_pools = self.dense(canon, fleet_cap, top_records)
                out = []
                t0 = time.perf_counter()
                n_q = len(self.queries)
                for idx, q in enumerate(self.queries):
                    out.append(
                        compute_rerank_channel(
                            self.reranker, q["symptom"], lex_pools[idx], dense_pools[idx]
                        )
                    )
                    if (idx + 1) % 50 == 0 or (idx + 1) == n_q:
                        print(f"    rerank {idx+1}/{n_q} in {time.perf_counter()-t0:.1f}s", flush=True)
                self._rerank[key] = out
        return self._rerank[key]


def _eval_config(cache: _ChannelCache, cfg: V2Config, label: str) -> dict[str, Any]:
    lex_lists, _ = cache.lexical(cfg.expand, cfg.canon, cfg.fleet_cap, cfg.top_records)
    dense_lists = (
        cache.dense(cfg.canon, cfg.fleet_cap, cfg.top_records)[0]
        if cfg.use_dense and cfg.w_dense > 0
        else [[] for _ in cache.queries]
    )
    assoc_lists = (
        cache.assoc(cfg.canon, cfg.assoc_lambda)
        if cfg.use_assoc and cfg.w_assoc > 0
        else [[] for _ in cache.queries]
    )
    graph_lists = (
        cache.graph(cfg.canon, cfg.fleet_cap)
        if cfg.use_graph and cfg.w_graph > 0
        else [[] for _ in cache.queries]
    )
    rerank_lists = (
        cache.rerank(cfg.expand, cfg.canon, cfg.fleet_cap, cfg.top_records)
        if cfg.use_rerank and cfg.w_rerank > 0
        else [[] for _ in cache.queries]
    )

    h1, h3, h5 = [], [], []
    ch1, ch3, ch5 = [], [], []
    for i, q in enumerate(cache.queries):
        lists = [lex_lists[i], dense_lists[i], assoc_lists[i], graph_lists[i], rerank_lists[i]]
        weights = [cfg.w_bm25, cfg.w_dense if cfg.use_dense else 0.0, cfg.w_assoc if cfg.use_assoc else 0.0, cfg.w_graph if cfg.use_graph else 0.0, cfg.w_rerank if cfg.use_rerank else 0.0]
        ranked = weighted_rrf(lists, weights, k=cfg.rrf_k)
        parts = [p for p in (_normalise_part(r["part_name"]) for r in ranked) if p]
        cparts = [p for p in dict.fromkeys(canonical_part(r["part_name"]) for r in ranked) if p]
        h1.append(top_k_hit(parts, q["target"], 1))
        h3.append(top_k_hit(parts, q["target"], 3))
        h5.append(top_k_hit(parts, q["target"], 5))
        ch1.append(top_k_hit(cparts, q["canon_target"], 1))
        ch3.append(top_k_hit(cparts, q["canon_target"], 3))
        ch5.append(top_k_hit(cparts, q["canon_target"], 5))

    n = len(h1)
    return {
        "label": label,
        "n": n,
        "top1_accuracy": round(sum(h1) / n, 4) if n else 0.0,
        "top3_accuracy": round(sum(h3) / n, 4) if n else 0.0,
        "top5_accuracy": round(sum(h5) / n, 4) if n else 0.0,
        "top1_ci_95": list(bootstrap_top1_ci(h1)),
        "canonical_top1_accuracy": round(sum(ch1) / n, 4) if n else 0.0,
        "canonical_top3_accuracy": round(sum(ch3) / n, 4) if n else 0.0,
        "canonical_top5_accuracy": round(sum(ch5) / n, 4) if n else 0.0,
        "canonical_top1_ci_95": list(bootstrap_top1_ci(ch1)),
        "config": cfg.to_dict(),
    }


def _better(cand: dict[str, Any], incumbent: dict[str, Any]) -> bool:
    """Accept only if exact Top-5 strictly improves (or ties w/ better Top-1) and Top-1 drops <= 1 pp."""
    if cand["top1_accuracy"] < incumbent["top1_accuracy"] - 0.01 - 1e-9:
        return False
    if cand["top5_accuracy"] > incumbent["top5_accuracy"] + 1e-9:
        return True
    if abs(cand["top5_accuracy"] - incumbent["top5_accuracy"]) <= 1e-9 and cand["top1_accuracy"] > incumbent["top1_accuracy"] + 1e-9:
        return True
    return False


def _run_greedy_sweep(
    cache: _ChannelCache,
    *,
    name: str,
    use_dense: bool,
    allow_rerank: bool,
) -> tuple[V2Config, dict[str, Any], list[dict[str, Any]]]:
    history: list[dict[str, Any]] = []
    # Step 1: B5-replica when use_dense=True; clean B2 baseline when dense is absent
    # (Graph B4 is 0.064 Top-1 alone, so equal 1:1 fusion with B2 without dense drops B2 by -10 pp;
    # Step 7 still sweeps w_graph in {0.0, 0.5, 1.0} cleanly.)
    cur = V2Config(
        expand=False,
        canon=False,
        fleet_cap=2500,
        top_records=40,
        use_dense=use_dense,
        use_assoc=False,
        use_graph=use_dense,
        use_rerank=False,
        w_bm25=1.0,
        w_dense=1.0 if use_dense else 0.0,
        w_assoc=0.0,
        w_graph=1.0 if use_dense else 0.0,
        w_rerank=0.0,
    )
    best = _eval_config(cache, cur, f"{name}:step1_base")
    history.append({**best, "accepted": True})
    print(f"[{name}] step1 base: top1={best['top1_accuracy']:.4f} top5={best['top5_accuracy']:.4f} (canon5={best['canonical_top5_accuracy']:.4f})", flush=True)

    # Step 2: +expand
    cand_cfg = dataclasses.replace(cur, expand=True)
    res = _eval_config(cache, cand_cfg, f"{name}:step2_expand")
    acc = _better(res, best)
    history.append({**res, "accepted": acc})
    if acc:
        cur, best = cand_cfg, res
    print(f"[{name}] step2 expand -> acc={acc} top1={res['top1_accuracy']:.4f} top5={res['top5_accuracy']:.4f}", flush=True)

    # Step 3: +canon
    cand_cfg = dataclasses.replace(cur, canon=True)
    res = _eval_config(cache, cand_cfg, f"{name}:step3_canon")
    acc = _better(res, best)
    history.append({**res, "accepted": acc})
    if acc:
        cur, best = cand_cfg, res
    print(f"[{name}] step3 canon -> acc={acc} top1={res['top1_accuracy']:.4f} top5={res['top5_accuracy']:.4f} canon5={res['canonical_top5_accuracy']:.4f}", flush=True)

    # Step 4: fleet_cap x top_records
    best_step4_cfg, best_step4_res = cur, best
    for fc in (2500, 20000, None):
        for tr in (40, 100, 200):
            if fc == cur.fleet_cap and tr == cur.top_records:
                continue
            cand_cfg = dataclasses.replace(cur, fleet_cap=fc, top_records=tr)
            res = _eval_config(cache, cand_cfg, f"{name}:step4_fc{fc}_tr{tr}")
            better_than_step = _better(res, best_step4_res)
            history.append({**res, "accepted": False})
            if better_than_step:
                best_step4_cfg, best_step4_res = cand_cfg, res
    if best_step4_cfg != cur:
        cur, best = best_step4_cfg, best_step4_res
        history[-1]  # mark last winning entry separately in summary
        for row in reversed(history):
            if row["config"] == cur.to_dict():
                row["accepted"] = True
                break
    print(f"[{name}] step4 window: fc={cur.fleet_cap} tr={cur.top_records} top1={best['top1_accuracy']:.4f} top5={best['top5_accuracy']:.4f}", flush=True)

    # Step 5: +assoc (w_assoc x assoc_lambda)
    best_step5_cfg, best_step5_res = cur, best
    for wa in (0.5, 1.0, 2.0):
        for lam in (0.0, 0.5, 1.0):
            cand_cfg = dataclasses.replace(cur, use_assoc=True, w_assoc=wa, assoc_lambda=lam)
            res = _eval_config(cache, cand_cfg, f"{name}:step5_assoc_w{wa}_lam{lam}")
            better_than_step = _better(res, best_step5_res)
            history.append({**res, "accepted": False})
            if better_than_step:
                best_step5_cfg, best_step5_res = cand_cfg, res
    if best_step5_cfg != cur:
        cur, best = best_step5_cfg, best_step5_res
        for row in reversed(history):
            if row["config"] == cur.to_dict():
                row["accepted"] = True
                break
    print(f"[{name}] step5 assoc: use={cur.use_assoc} w={cur.w_assoc} lam={cur.assoc_lambda} top1={best['top1_accuracy']:.4f} top5={best['top5_accuracy']:.4f}", flush=True)

    # Step 6: +rerank (if allowed & available)
    if allow_rerank and cache.reranker is not None and cache.reranker.available:
        best_step6_cfg, best_step6_res = cur, best
        for wr in (0.5, 1.0, 2.0):
            cand_cfg = dataclasses.replace(cur, use_rerank=True, w_rerank=wr)
            res = _eval_config(cache, cand_cfg, f"{name}:step6_rerank_w{wr}")
            if not cache.reranker.available:
                history.append({**res, "accepted": False, "note": cache.reranker.unavailable_reason})
                break
            better_than_step = _better(res, best_step6_res)
            history.append({**res, "accepted": False})
            if better_than_step:
                best_step6_cfg, best_step6_res = cand_cfg, res
        if best_step6_cfg != cur:
            cur, best = best_step6_cfg, best_step6_res
            for row in reversed(history):
                if row["config"] == cur.to_dict():
                    row["accepted"] = True
                    break
        print(f"[{name}] step6 rerank: use={cur.use_rerank} w={cur.w_rerank} top1={best['top1_accuracy']:.4f} top5={best['top5_accuracy']:.4f}", flush=True)

    # Step 7: w_graph in {0, 0.5, 1}
    best_step7_cfg, best_step7_res = cur, best
    for wg in (0.0, 0.5, 1.0):
        if wg == cur.w_graph:
            continue
        cand_cfg = dataclasses.replace(cur, use_graph=(wg > 0), w_graph=wg)
        res = _eval_config(cache, cand_cfg, f"{name}:step7_graph_w{wg}")
        better_than_step = _better(res, best_step7_res)
        history.append({**res, "accepted": False})
        if better_than_step:
            best_step7_cfg, best_step7_res = cand_cfg, res
    if best_step7_cfg != cur:
        cur, best = best_step7_cfg, best_step7_res
        for row in reversed(history):
            if row["config"] == cur.to_dict():
                row["accepted"] = True
                break
    print(f"[{name}] step7 final: wg={cur.w_graph} top1={best['top1_accuracy']:.4f} top3={best['top3_accuracy']:.4f} top5={best['top5_accuracy']:.4f} canon5={best['canonical_top5_accuracy']:.4f}", flush=True)
    return cur, best, history


def main() -> None:
    parser = argparse.ArgumentParser(description="Tune B7 / B7-lite strictly on 2024 tune split.")
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--pairs", type=Path, default=Path("data/processed/correction_pairs.csv"))
    parser.add_argument("--splits", type=Path, default=Path("data/evaluation/splits.json"))
    parser.add_argument("--split", default="tune", help="Only 'tune' (2024) allowed; 'test' is refused.")
    parser.add_argument("--embedding-cache-dir", type=Path, default=Path("data/evaluation"))
    parser.add_argument(
        "--dense-mode",
        choices=("auto", "on", "off"),
        default="auto",
        help="Use dense cache if present ('auto'), force build/load ('on'), or disable ('off').",
    )
    parser.add_argument("--rerank-backend", choices=("fastembed", "none"), default="fastembed")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--full-out", type=Path, default=DEFAULT_FULL_PARAM)
    parser.add_argument("--lite-out", type=Path, default=DEFAULT_LITE_PARAM)
    args = parser.parse_args()

    if args.split.strip().lower() == "test":
        raise ValueError("Refusing to run tune_b7.py on the held-out 2025 'test' split.")
    if args.split.strip().lower() != "tune":
        raise ValueError(f"tune_b7.py only supports --split tune (got {args.split!r}).")

    corpus = load_sdr_raw(args.raw_dir)
    corpus = corpus[corpus["_submitted_dt"].notna()].sort_values("_submitted_dt").reset_index(drop=True)
    pairs = _load_pairs(args.pairs)
    years = _split_years(args.splits, "tune")
    if years:
        pairs = pairs[pairs["source_year"].isin(years)]
    queries = _extract_queries(corpus, pairs)

    cache_npy = args.embedding_cache_dir / "embeddings_fastembed_BAAI_bge-small-en-v1.5.npy"
    dense_used = (args.dense_mode == "on") or (args.dense_mode == "auto" and cache_npy.is_file())
    dense_note = None
    embed_backend = None
    corpus_vectors = None
    q_vecs = None
    if dense_used:
        embed_backend = EmbeddingBackend(kind="fastembed")
        corpus_vectors = load_or_build_corpus_matrix(corpus, args.embedding_cache_dir, embed_backend)
        q_vecs = embed_backend.encode([q["symptom"] for q in queries])
    else:
        dense_note = (
            "Skipped dense channel on local CPU (196k embedding cache absent); "
            "compared against committed B5 fastembed baseline."
        )
        print(f"Note: {dense_note}", flush=True)

    prep = V2PreparedCorpus(corpus, corpus_vectors, build_raw_bm25=True, build_expanded_bm25=True)

    fit_years = set(_assoc_fit_years(args.splits, "tune"))  # {'2023'}
    row_years = corpus.apply(_row_source_year, axis=1)
    fit_df = corpus[row_years.isin(fit_years)]
    print(f"Fitting 2023 assoc models on {len(fit_df)} rows...", flush=True)
    assoc_canon = SymptomPartAssociation.fit(
        fit_df["Discrepancy"].tolist(), fit_df["PartName"].tolist(), fit_years=sorted(fit_years), canon=True
    )
    assoc_raw = SymptomPartAssociation.fit(
        fit_df["Discrepancy"].tolist(), fit_df["PartName"].tolist(), fit_years=sorted(fit_years), canon=False
    )

    reranker = CrossEncoderReranker(backend=args.rerank_backend)
    cache = _ChannelCache(prep, queries, embed_backend, q_vecs, assoc_canon, assoc_raw, reranker)

    full_cfg, full_best, full_history = _run_greedy_sweep(
        cache, name="B7", use_dense=dense_used, allow_rerank=(args.rerank_backend != "none")
    )
    lite_cfg, lite_best, lite_history = _run_greedy_sweep(
        cache, name="B7-lite", use_dense=False, allow_rerank=False
    )

    full_cfg.save(args.full_out)
    lite_cfg.save(args.lite_out)

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "split": "tune",
        "assoc_fit_years": sorted(fit_years),
        "queries_evaluated": len(queries),
        "dense_used": dense_used,
        "dense_note": dense_note,
        "rerank_available": reranker.available,
        "rerank_note": reranker.unavailable_reason,
        "b7_best": full_best,
        "b7_lite_best": lite_best,
        "b7_best_config": full_cfg.to_dict(),
        "b7_lite_best_config": lite_cfg.to_dict(),
        "b7_sweep": full_history,
        "b7_lite_sweep": lite_history,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Saved sweep to {args.out}, configs to {args.full_out} & {args.lite_out}")


if __name__ == "__main__":
    main()
