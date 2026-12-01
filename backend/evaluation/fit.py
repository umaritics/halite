"""Fit B6 hybrid weights on the 2024 tune split only (never touch 2025 labels)."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evaluation.corpus import _normalise_part, load_sdr_raw
from evaluation.embeddings import EmbeddingBackend, load_or_build_corpus_matrix
from evaluation.rank_b4 import _model_key
from evaluation.rank_b6 import (
    FittedWeights,
    build_candidate_features,
    rank_parts_from_features,
    reciprocal_rank,
)
from evaluation.suite_b import _load_pairs, _split_years


WEIGHT_GRID = (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)
TAU_GRID = (90.0, 365.0, 1095.0)
SAME_MODEL_GRID = (0.25, 0.5, 0.75)


def _prepare_cases(
    *,
    raw_dir: Path,
    pairs_path: Path,
    splits_path: Path,
    embedding_backend: str,
    embedding_cache_dir: Path,
    max_pairs: int | None,
) -> tuple[list[dict], EmbeddingBackend]:
    corpus = load_sdr_raw(raw_dir)
    corpus = (
        corpus[corpus["_submitted_dt"].notna()]
        .sort_values("_submitted_dt")
        .reset_index(drop=True)
    )
    corpus_index = corpus.set_index("OperatorControlNumber")
    backend = EmbeddingBackend(kind=embedding_backend)  # type: ignore[arg-type]
    vectors = load_or_build_corpus_matrix(corpus, embedding_cache_dir, backend)

    pairs = _load_pairs(pairs_path)
    years = _split_years(splits_path if splits_path.is_file() else None, "tune")
    if years:
        pairs = pairs[pairs["source_year"].isin(years)]
    if max_pairs is not None:
        pairs = pairs.head(max_pairs)

    cases: list[dict] = []
    for _, pair in pairs.iterrows():
        old_id = pair["superseded_record_id"]
        new_id = pair["superseding_record_id"]
        target = pair["_part_target"]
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
        feats = build_candidate_features(
            corpus,
            vectors,
            backend,
            tail,
            symptom,
            query_time,
            query_model_key=_model_key(old_row),
            exclude_record_ids={new_id},
        )
        if feats is None or feats.empty:
            continue
        cases.append({"target": target, "features": feats})
    return cases, backend


def mean_mrr(cases: list[dict], weights: FittedWeights) -> float:
    if not cases:
        return 0.0
    total = 0.0
    for case in cases:
        ranked = rank_parts_from_features(case["features"], weights)
        parts = [_normalise_part(r["part_name"]) for r in ranked]
        total += reciprocal_rank(parts, case["target"])
    return total / len(cases)


def fit_weights(cases: list[dict], rounds: int = 3) -> tuple[FittedWeights, float]:
    """Coordinate ascent on the weight simplex + discrete tau / same_model."""
    best = FittedWeights()
    best_score = mean_mrr(cases, best)

    for _ in range(rounds):
        improved = False
        # Cycle primary mixture weights with renormalisation.
        for axis in ("a_bm25", "b_dense", "c_scope", "e_recency"):
            for value in WEIGHT_GRID:
                kwargs = best.to_dict()
                kwargs[axis] = value
                candidate = FittedWeights(**kwargs).normalised()
                score = mean_mrr(cases, candidate)
                if score > best_score + 1e-9:
                    best, best_score = candidate, score
                    improved = True
        for tau in TAU_GRID:
            candidate = FittedWeights(**{**best.to_dict(), "tau_days": tau})
            score = mean_mrr(cases, candidate)
            if score > best_score + 1e-9:
                best, best_score = candidate, score
                improved = True
        for sm in SAME_MODEL_GRID:
            candidate = FittedWeights(**{**best.to_dict(), "same_model": sm})
            score = mean_mrr(cases, candidate)
            if score > best_score + 1e-9:
                best, best_score = candidate, score
                improved = True
        if not improved:
            break
    return best, best_score


def main() -> None:
    parser = argparse.ArgumentParser(description="Fit B6 weights on 2024 tune split")
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument(
        "--pairs", type=Path, default=Path("data/processed/correction_pairs.csv")
    )
    parser.add_argument(
        "--splits", type=Path, default=Path("data/evaluation/splits.json")
    )
    parser.add_argument(
        "--embedding-backend", choices=("fastembed", "hashing"), default="fastembed"
    )
    parser.add_argument(
        "--embedding-cache-dir", type=Path, default=Path("data/evaluation")
    )
    parser.add_argument("--max-pairs", type=int, default=None)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("data/evaluation/b6_weights.json"),
    )
    args = parser.parse_args()

    cases, backend = _prepare_cases(
        raw_dir=args.raw_dir,
        pairs_path=args.pairs,
        splits_path=args.splits,
        embedding_backend=args.embedding_backend,
        embedding_cache_dir=args.embedding_cache_dir,
        max_pairs=args.max_pairs,
    )
    weights, mrr = fit_weights(cases, rounds=args.rounds)
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "split": "tune",
        "tune_years": [2024],
        "pairs_used": len(cases),
        "mean_mrr": round(mrr, 6),
        "embedding_backend": backend.kind,
        "embedding_model": backend.model_name,
        "weights": weights.to_dict(),
        "note": "Fit on 2024 only; evaluate once on 2025 without retuning.",
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
