"""Symptom -> Part association model (offline-learned RESOLVED_BY prior)."""
from __future__ import annotations

import gzip
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable, Sequence

import numpy as np

from common.faa_abbreviations import tokenize_expanded
from common.faa_text import normalise_part_name
from common.part_canon import canonical_part

MODEL_VERSION = "assoc-v1"


class SymptomPartAssociation:
    """Pruned Multinomial Naive Bayes over expanded Discrepancy text (never PartName)."""

    def __init__(
        self,
        *,
        parts: list[str],
        part_doc_counts: np.ndarray,
        part_token_totals: np.ndarray,
        vocab: dict[str, tuple[np.ndarray, np.ndarray]],
        total_docs: int,
        fit_years: Sequence[int | str] = (),
        for_evaluation: bool = True,
        min_part_support: int = 5,
        min_token_df: int = 3,
        max_token_df_ratio: float = 0.30,
        beta: float = 0.1,
        top_parts_per_token: int = 30,
        canon: bool = True,
    ) -> None:
        self.parts = list(parts)
        self.part_doc_counts = np.asarray(part_doc_counts, dtype=np.int64)
        self.part_token_totals = np.asarray(part_token_totals, dtype=np.float64)
        self.vocab = vocab
        self.vocab_size = len(vocab)
        self.total_docs = max(1, int(total_docs))
        self.fit_years = [int(y) if str(y).isdigit() else str(y) for y in fit_years]
        self.for_evaluation = bool(for_evaluation)
        self.min_part_support = int(min_part_support)
        self.min_token_df = int(min_token_df)
        self.max_token_df_ratio = float(max_token_df_ratio)
        self.beta = float(beta)
        self.top_parts_per_token = int(top_parts_per_token)
        self.canon = bool(canon)

        # Precompute vector constants for fast query scoring.
        if self.parts:
            prior_probs = np.maximum(self.part_doc_counts.astype(np.float64), 1e-12) / float(self.total_docs)
            self._log_prior = np.log(prior_probs)
            denom_vals = np.maximum(self.part_token_totals + self.beta * max(1, self.vocab_size), 1e-12)
            self._log_denom = np.log(denom_vals)
            self._log_beta = math.log(self.beta)
        else:
            self._log_prior = np.zeros(0, dtype=np.float64)
            self._log_denom = np.zeros(0, dtype=np.float64)
            self._log_beta = 0.0

    @classmethod
    def fit(
        cls,
        discrepancies: Iterable[str],
        part_names: Iterable[str],
        *,
        fit_years: Sequence[int | str] = (),
        for_evaluation: bool = True,
        min_part_support: int = 5,
        min_token_df: int = 3,
        max_token_df_ratio: float = 0.30,
        beta: float = 0.1,
        top_parts_per_token: int = 30,
        canon: bool = True,
    ) -> "SymptomPartAssociation":
        norm_fn = canonical_part if canon else normalise_part_name

        raw_docs: list[tuple[str, list[str]]] = []
        raw_part_counts: Counter[str] = Counter()
        for disc, raw_part in zip(discrepancies, part_names):
            part = norm_fn(raw_part)
            if not part:
                continue
            toks = tokenize_expanded(disc)
            if not toks:
                continue
            raw_docs.append((part, toks))
            raw_part_counts[part] += 1

        kept_parts = sorted(p for p, cnt in raw_part_counts.items() if cnt >= min_part_support)
        if not kept_parts:
            return cls(
                parts=[],
                part_doc_counts=np.zeros(0, dtype=np.int64),
                part_token_totals=np.zeros(0, dtype=np.float64),
                vocab={},
                total_docs=0,
                fit_years=fit_years,
                for_evaluation=for_evaluation,
                min_part_support=min_part_support,
                min_token_df=min_token_df,
                max_token_df_ratio=max_token_df_ratio,
                beta=beta,
                top_parts_per_token=top_parts_per_token,
                canon=canon,
            )

        part_to_idx = {p: idx for idx, p in enumerate(kept_parts)}
        filtered_docs: list[tuple[int, list[str]]] = []
        token_df: Counter[str] = Counter()
        part_doc_counts = np.zeros(len(kept_parts), dtype=np.int64)

        for part, toks in raw_docs:
            p_idx = part_to_idx.get(part)
            if p_idx is None:
                continue
            filtered_docs.append((p_idx, toks))
            part_doc_counts[p_idx] += 1
            for tok in set(toks):
                token_df[tok] += 1

        total_docs = len(filtered_docs)
        max_df = max_token_df_ratio * total_docs
        kept_vocab = {
            tok
            for tok, df in token_df.items()
            if df >= min_token_df and df <= max_df
        }

        part_token_totals = np.zeros(len(kept_parts), dtype=np.float64)
        token_part_counts: dict[str, dict[int, float]] = defaultdict(lambda: defaultdict(float))

        for p_idx, toks in filtered_docs:
            for tok in toks:
                if tok not in kept_vocab:
                    continue
                part_token_totals[p_idx] += 1.0
                token_part_counts[tok][p_idx] += 1.0

        pruned_vocab: dict[str, tuple[np.ndarray, np.ndarray]] = {}
        for tok, counts_by_part in token_part_counts.items():
            ranked_pairs = sorted(counts_by_part.items(), key=lambda x: (-x[1], x[0]))[:top_parts_per_token]
            p_idxs = np.asarray([p for p, _ in ranked_pairs], dtype=np.int32)
            cnts = np.asarray([c for _, c in ranked_pairs], dtype=np.float32)
            pruned_vocab[tok] = (p_idxs, cnts)

        return cls(
            parts=kept_parts,
            part_doc_counts=part_doc_counts,
            part_token_totals=part_token_totals,
            vocab=pruned_vocab,
            total_docs=total_docs,
            fit_years=fit_years,
            for_evaluation=for_evaluation,
            min_part_support=min_part_support,
            min_token_df=min_token_df,
            max_token_df_ratio=max_token_df_ratio,
            beta=beta,
            top_parts_per_token=top_parts_per_token,
            canon=canon,
        )

    def score(self, query: str, *, assoc_lambda: float = 0.5, top_k: int = 50) -> list[dict]:
        """Rank parts using pruned MNB log-likelihood + weighted log prior."""
        if not self.parts or not self.vocab:
            return []
        q_tokens = list(dict.fromkeys(tokenize_expanded(query)))
        matched = [t for t in q_tokens if t in self.vocab]
        if not matched:
            return []

        m = len(matched)
        scores = (float(m) * (self._log_beta - self._log_denom)) + (float(assoc_lambda) * self._log_prior)

        beta = self.beta
        for tok in matched:
            p_idxs, cnts = self.vocab[tok]
            boost = np.log((cnts.astype(np.float64) + beta) / beta)
            scores[p_idxs] += boost

        k = min(max(1, int(top_k)), len(self.parts))
        top_indices = np.argpartition(-scores, k - 1)[:k]
        top_sorted = sorted(top_indices.tolist(), key=lambda idx: (-float(scores[idx]), self.parts[idx]))

        out: list[dict] = []
        for rank_idx, p_idx in enumerate(top_sorted, start=1):
            out.append(
                {
                    "part_name": self.parts[p_idx],
                    "score": round(float(scores[p_idx]), 6),
                    "rank": rank_idx,
                    "evidence_count": 0,
                    "evidence_record_ids": [],
                    "sources": ["assoc"],
                }
            )
        return out

    def metadata(self) -> dict:
        return {
            "model_version": MODEL_VERSION,
            "fit_years": self.fit_years,
            "n_docs": int(self.total_docs),
            "n_parts": len(self.parts),
            "vocab_size": int(self.vocab_size),
            "for_evaluation": self.for_evaluation,
            "hyperparameters": {
                "min_part_support": self.min_part_support,
                "min_token_df": self.min_token_df,
                "max_token_df_ratio": self.max_token_df_ratio,
                "beta": self.beta,
                "top_parts_per_token": self.top_parts_per_token,
                "canon": self.canon,
            },
        }

    def save(self, path: Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            **self.metadata(),
            "parts": self.parts,
            "part_doc_counts": self.part_doc_counts.tolist(),
            "part_token_totals": [int(x) if float(x).is_integer() else float(x) for x in self.part_token_totals.tolist()],
            "vocab": {
                tok: [
                    p_idxs.tolist(),
                    [int(v) if float(v).is_integer() else float(v) for v in cnts.tolist()],
                ]
                for tok, (p_idxs, cnts) in self.vocab.items()
            },
        }
        raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        with gzip.open(path, "wb", compresslevel=9) as fh:
            fh.write(raw)
        return path

    @classmethod
    def load(cls, path: Path) -> "SymptomPartAssociation":
        with gzip.open(Path(path), "rb") as fh:
            payload = json.loads(fh.read().decode("utf-8"))
        hp = payload.get("hyperparameters") or {}
        vocab: dict[str, tuple[np.ndarray, np.ndarray]] = {}
        for tok, pair in (payload.get("vocab") or {}).items():
            p_idxs = np.asarray(pair[0], dtype=np.int32)
            cnts = np.asarray(pair[1], dtype=np.float32)
            vocab[tok] = (p_idxs, cnts)
        return cls(
            parts=payload.get("parts") or [],
            part_doc_counts=np.asarray(payload.get("part_doc_counts") or [], dtype=np.int64),
            part_token_totals=np.asarray(payload.get("part_token_totals") or [], dtype=np.float64),
            vocab=vocab,
            total_docs=int(payload.get("n_docs") or 1),
            fit_years=payload.get("fit_years") or [],
            for_evaluation=bool(payload.get("for_evaluation", True)),
            min_part_support=int(hp.get("min_part_support", 5)),
            min_token_df=int(hp.get("min_token_df", 3)),
            max_token_df_ratio=float(hp.get("max_token_df_ratio", 0.30)),
            beta=float(hp.get("beta", 0.1)),
            top_parts_per_token=int(hp.get("top_parts_per_token", 30)),
            canon=bool(hp.get("canon", True)),
        )
