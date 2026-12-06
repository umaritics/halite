"""Suite B — resolution prediction on citation-valid correction pairs."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Literal

import pandas as pd

from evaluation.assoc import SymptomPartAssociation
from evaluation.corpus import _normalise_part, load_sdr_raw
from evaluation.graph_builder import build_eval_repository
from evaluation.metrics import bootstrap_top1_ci, top_k_hit
from evaluation.rank_b0 import build_diagnostic_context_b0, rank_diagnostic_checks_b0
from common.part_canon import canonical_part
from evaluation.embeddings import (
    BackendKind,
    EmbeddingBackend,
    load_or_build_corpus_matrix,
)
from evaluation.rank_b2 import rank_parts_bm25
from evaluation.rank_b3 import rank_parts_embed
from evaluation.rank_b4 import rank_parts_graph
from evaluation.rank_b5 import rank_parts_hybrid
from evaluation.rank_b6 import FittedWeights, DEFAULT_WEIGHTS, rank_parts_fitted
from evaluation.rank_b7 import V2Config, V2PreparedCorpus, rank_parts_v2
from evaluation.rerank import CrossEncoderReranker, RerankBackendKind
from services.diagnostic_retrieval import build_diagnostic_context, rank_diagnostic_checks

RankerId = Literal["b0", "b1", "b2", "b3", "b4", "b5", "b6", "b7"]

_BUILDERS: dict[RankerId, tuple[Callable, Callable]] = {
    "b0": (build_diagnostic_context_b0, rank_diagnostic_checks_b0),
    "b1": (build_diagnostic_context, rank_diagnostic_checks),
}

DEFAULT_B7_CONFIG_PATH = Path("evaluation/params/b7_config_v1.json")


@dataclass
class SuiteBConfig:
    raw_dir: Path
    pairs_path: Path
    splits_path: Path | None = None
    split: Literal["train", "tune", "test", "all"] = "test"
    max_pairs: int | None = None
    embedding_backend: BackendKind = "fastembed"
    embedding_cache_dir: Path | None = None
    b6_weights_path: Path | None = None
    b7_config_path: Path | None = None
    b7_config: V2Config | None = None
    assoc_model_path: Path | None = None
    rerank_backend: RerankBackendKind = "fastembed"


def _load_pairs(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str).fillna("")
    df["_part_target"] = df["superseding_part"].map(_normalise_part)
    df["_part_target_canon"] = df["superseding_part"].map(canonical_part)
    return df


def _model_key_from_row(row: pd.Series) -> str:
    make = str(row.get("AircraftMake", "") or "").strip().upper()
    model = str(row.get("AircraftModel", "") or "").strip().upper()
    if not make and not model:
        return ""
    return f"{make}|{model}"


def _split_years(splits_path: Path | None, split: str) -> set[str]:
    if split == "all" or not splits_path or not splits_path.is_file():
        return set()
    data = json.loads(splits_path.read_text(encoding="utf-8"))
    key = {"train": "train_years", "tune": "tune_years", "test": "test_years"}[split]
    return {str(y) for y in data.get(key, [])}


def _assoc_fit_years(splits_path: Path | None, split: str) -> list[str]:
    if splits_path and splits_path.is_file():
        data = json.loads(splits_path.read_text(encoding="utf-8"))
        train_y = [str(y) for y in data.get("train_years", [2023])]
        tune_y = [str(y) for y in data.get("tune_years", [2024])]
        if split == "tune":
            return train_y
        if split == "test":
            return [*train_y, *tune_y]
        return train_y
    if split == "test":
        return ["2023", "2024"]
    return ["2023"]


def _row_source_year(row: pd.Series) -> str:
    sf = str(row.get("_source_file") or "")
    for tok in sf.replace(".csv", "").split("-"):
        if tok.isdigit() and len(tok) == 4:
            return tok
    dt = row.get("_submitted_dt")
    if dt is not None and not pd.isna(dt):
        return str(pd.Timestamp(dt).year)
    return ""


def _resolve_b7_config(config: SuiteBConfig) -> V2Config:
    if config.b7_config is not None:
        return config.b7_config
    cfg_path = config.b7_config_path or DEFAULT_B7_CONFIG_PATH
    if cfg_path and cfg_path.is_file():
        return V2Config.load(cfg_path)
    return V2Config()


def _load_or_fit_assoc(
    corpus: pd.DataFrame,
    config: SuiteBConfig,
    v2_cfg: V2Config,
) -> SymptomPartAssociation | None:
    if not v2_cfg.use_assoc or v2_cfg.w_assoc <= 0:
        return None
    if config.assoc_model_path and config.assoc_model_path.is_file():
        return SymptomPartAssociation.load(config.assoc_model_path)
    years = set(_assoc_fit_years(config.splits_path, config.split))
    row_years = corpus.apply(_row_source_year, axis=1)
    fit_df = corpus[row_years.isin(years)]
    if fit_df.empty:
        return None
    return SymptomPartAssociation.fit(
        fit_df["Discrepancy"].tolist(),
        fit_df["PartName"].tolist(),
        fit_years=sorted(years),
        for_evaluation=True,
        min_part_support=v2_cfg.assoc_min_part_support,
        min_token_df=v2_cfg.assoc_min_token_df,
        max_token_df_ratio=v2_cfg.assoc_max_token_df_ratio,
        beta=v2_cfg.assoc_beta,
        top_parts_per_token=v2_cfg.assoc_top_parts_per_token,
        canon=v2_cfg.canon,
    )


def run_suite_b(config: SuiteBConfig, ranker: RankerId = "b1") -> dict:
    corpus = load_sdr_raw(config.raw_dir)
    corpus = (
        corpus[corpus["_submitted_dt"].notna()]
        .sort_values("_submitted_dt")
        .reset_index(drop=True)
    )
    corpus_index = corpus.set_index("OperatorControlNumber")

    embed_backend: EmbeddingBackend | None = None
    corpus_vectors = None
    b6_weights = DEFAULT_WEIGHTS
    v2_cfg: V2Config | None = None
    v2_prep: V2PreparedCorpus | None = None
    assoc_model: SymptomPartAssociation | None = None
    reranker: CrossEncoderReranker | None = None

    if ranker == "b7":
        v2_cfg = _resolve_b7_config(config)
        if v2_cfg.use_dense and v2_cfg.w_dense > 0:
            embed_backend = EmbeddingBackend(kind=config.embedding_backend)
            cache_dir = config.embedding_cache_dir or Path("data/evaluation")
            corpus_vectors = load_or_build_corpus_matrix(
                corpus, cache_dir, embed_backend
            )
        v2_prep = V2PreparedCorpus(
            corpus,
            corpus_vectors,
            build_raw_bm25=not v2_cfg.expand,
            build_expanded_bm25=v2_cfg.expand,
        )
        assoc_model = _load_or_fit_assoc(corpus, config, v2_cfg)
        if v2_cfg.use_rerank and v2_cfg.w_rerank > 0:
            reranker = CrossEncoderReranker(backend=config.rerank_backend)
    elif ranker in ("b3", "b5", "b6"):
        embed_backend = EmbeddingBackend(kind=config.embedding_backend)
        cache_dir = config.embedding_cache_dir or Path("data/evaluation")
        corpus_vectors = load_or_build_corpus_matrix(
            corpus, cache_dir, embed_backend
        )
    if ranker == "b6":
        weights_path = config.b6_weights_path or Path("data/evaluation/b6_weights.json")
        if weights_path.is_file():
            payload = json.loads(weights_path.read_text(encoding="utf-8"))
            b6_weights = FittedWeights(**payload["weights"])

    pairs = _load_pairs(config.pairs_path)
    years = _split_years(config.splits_path, config.split)
    if years:
        pairs = pairs[pairs["source_year"].isin(years)]

    if config.max_pairs is not None:
        pairs = pairs.head(config.max_pairs)

    build_ctx, rank_fn = _BUILDERS.get(ranker, (None, None))
    hits1: list[bool] = []
    hits3: list[bool] = []
    hits5: list[bool] = []
    canon_hits1: list[bool] = []
    canon_hits3: list[bool] = []
    canon_hits5: list[bool] = []
    skipped = 0

    for _, pair in pairs.iterrows():
        old_id = pair["superseded_record_id"]
        new_id = pair["superseding_record_id"]
        target = pair["_part_target"]
        canon_target = pair["_part_target_canon"] or canonical_part(target)
        if not target:
            skipped += 1
            continue
        if old_id not in corpus_index.index:
            skipped += 1
            continue
        old_row = corpus_index.loc[old_id]
        query_time = old_row["_submitted_dt"]
        if query_time is None or pd.isna(query_time):
            skipped += 1
            continue
        if isinstance(query_time, pd.Timestamp):
            query_time = query_time.to_pydatetime()
        if query_time.tzinfo is None:
            query_time = query_time.replace(tzinfo=timezone.utc)

        tail = old_row["RegistryNNumber"].strip() or pair["tail_number"].strip()
        symptom = old_row["Discrepancy"].strip()
        if not tail or not symptom:
            skipped += 1
            continue

        if ranker == "b7":
            assert v2_cfg is not None and v2_prep is not None
            ranked = rank_parts_v2(
                v2_prep,
                tail,
                symptom,
                query_time,
                v2_cfg,
                embed_backend=embed_backend,
                assoc_model=assoc_model,
                reranker=reranker,
                query_model_key=_model_key_from_row(old_row),
                exclude_record_ids={new_id},
            )
        elif ranker == "b2":
            ranked = rank_parts_bm25(
                corpus,
                tail,
                symptom,
                query_time,
                exclude_record_ids={new_id},
            )
        elif ranker == "b3":
            assert corpus_vectors is not None and embed_backend is not None
            ranked = rank_parts_embed(
                corpus,
                corpus_vectors,
                embed_backend,
                tail,
                symptom,
                query_time,
                exclude_record_ids={new_id},
            )
        elif ranker == "b4":
            ranked = rank_parts_graph(
                corpus,
                tail,
                query_time,
                query_model_key=_model_key_from_row(old_row),
                exclude_record_ids={new_id},
            )
        elif ranker == "b5":
            assert corpus_vectors is not None and embed_backend is not None
            ranked = rank_parts_hybrid(
                corpus,
                corpus_vectors,
                embed_backend,
                tail,
                symptom,
                query_time,
                exclude_record_ids={new_id},
            )
        elif ranker == "b6":
            assert corpus_vectors is not None and embed_backend is not None
            ranked = rank_parts_fitted(
                corpus,
                corpus_vectors,
                embed_backend,
                tail,
                symptom,
                query_time,
                b6_weights,
                query_model_key=_model_key_from_row(old_row),
                exclude_record_ids={new_id},
            )
        else:
            repo, asset_id = build_eval_repository(
                corpus,
                tail,
                query_time,
                exclude_record_ids={new_id},
            )
            ctx = build_ctx(repo, asset_id, symptom)
            ranked = rank_fn(ctx)
        parts = [_normalise_part(r.get("part_name", "")) for r in ranked]
        parts = [p for p in parts if p]
        canon_parts = list(dict.fromkeys(canonical_part(r.get("part_name", "")) for r in ranked))
        canon_parts = [p for p in canon_parts if p]

        hits1.append(top_k_hit(parts, target, 1))
        hits3.append(top_k_hit(parts, target, 3))
        hits5.append(top_k_hit(parts, target, 5))
        canon_hits1.append(top_k_hit(canon_parts, canon_target, 1))
        canon_hits3.append(top_k_hit(canon_parts, canon_target, 3))
        canon_hits5.append(top_k_hit(canon_parts, canon_target, 5))

    n = len(hits1)
    ci = bootstrap_top1_ci(hits1) if hits1 else (0.0, 0.0)
    canon_ci = bootstrap_top1_ci(canon_hits1) if canon_hits1 else (0.0, 0.0)
    out = {
        "suite": "B",
        "ranker": ranker,
        "split": config.split,
        "pairs_evaluated": n,
        "pairs_skipped": skipped,
        "top1_accuracy": round(sum(hits1) / n, 4) if n else 0.0,
        "top3_accuracy": round(sum(hits3) / n, 4) if n else 0.0,
        "top5_accuracy": round(sum(hits5) / n, 4) if n else 0.0,
        "top1_ci_95": list(ci),
        "canonical_top1_accuracy": round(sum(canon_hits1) / n, 4) if n else 0.0,
        "canonical_top3_accuracy": round(sum(canon_hits3) / n, 4) if n else 0.0,
        "canonical_top5_accuracy": round(sum(canon_hits5) / n, 4) if n else 0.0,
        "canonical_top1_ci_95": list(canon_ci),
    }
    if ((ranker in ("b3", "b5", "b6")) or (ranker == "b7" and v2_cfg and v2_cfg.use_dense)) and embed_backend is not None:
        out["embedding_backend"] = embed_backend.kind
        out["embedding_model"] = embed_backend.model_name
    if ranker == "b6":
        out["weights"] = b6_weights.to_dict()
    if ranker == "b7" and v2_cfg is not None:
        out["v2_config"] = v2_cfg.to_dict()
        if assoc_model is not None:
            out["assoc_metadata"] = assoc_model.metadata()
        if reranker is not None:
            out["rerank_available"] = reranker.available
            if not reranker.available:
                out["rerank_note"] = reranker.unavailable_reason or "rerank unavailable"
    return out