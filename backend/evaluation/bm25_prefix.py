"""Leakage-safe prefix BM25 index over the time-sorted FAA SDR corpus."""
from __future__ import annotations

import math
from collections import Counter
from typing import Iterable, Sequence

import numpy as np

from common.faa_abbreviations import tokenize_expanded
from evaluation.bm25 import tokenize as tokenize_raw


class PrefixBM25:
    """Inverted-index Okapi BM25 supporting strict temporal prefixes ``[start, end)``."""

    def __init__(
        self,
        documents: Sequence[str],
        *,
        expand: bool = True,
        k1: float = 1.5,
        b: float = 0.75,
    ) -> None:
        self.expand = expand
        self.k1 = float(k1)
        self.b = float(b)
        self.n_total = len(documents)
        self._tok_fn = tokenize_expanded if expand else tokenize_raw

        doc_lens = np.zeros(self.n_total, dtype=np.int32)
        postings_docs: dict[str, list[int]] = {}
        postings_tfs: dict[str, list[int]] = {}

        for doc_id, text in enumerate(documents):
            toks = self._tok_fn(text)
            doc_lens[doc_id] = len(toks)
            counts = Counter(toks)
            for term, tf in counts.items():
                postings_docs.setdefault(term, []).append(doc_id)
                postings_tfs.setdefault(term, []).append(tf)

        self.doc_lens = doc_lens
        self.cum_dl = np.cumsum(doc_lens, dtype=np.int64)
        self.postings: dict[str, tuple[np.ndarray, np.ndarray]] = {
            term: (
                np.asarray(postings_docs[term], dtype=np.int32),
                np.asarray(postings_tfs[term], dtype=np.int32),
            )
            for term in postings_docs
        }

    def score_prefix(
        self,
        query: str,
        end: int,
        exclude_positions: Iterable[int] | None = None,
        *,
        start: int = 0,
    ) -> np.ndarray:
        """Return BM25 scores over docs in ``[start, end)`` using ONLY docs in ``[start, end)`` for IDF & avgdl.

        Output has length ``max(0, end)`` so callers can index directly by corpus row index.
        Entries outside ``[start, end)`` or inside ``exclude_positions`` are ``0.0``.
        """
        end = min(int(end), self.n_total)
        start = max(0, int(start))
        if end <= 0:
            return np.zeros(0, dtype=np.float64)
        scores = np.zeros(end, dtype=np.float64)
        if end <= start:
            return scores

        n_docs = end - start
        total_dl = int(self.cum_dl[end - 1] - (self.cum_dl[start - 1] if start > 0 else 0))
        avg_dl = total_dl / n_docs if n_docs > 0 else 0.0
        dl_scale = avg_dl if avg_dl > 0.0 else 1.0

        k1 = self.k1
        b = self.b
        q_terms = self._tok_fn(query)
        for term in q_terms:
            entry = self.postings.get(term)
            if entry is None:
                continue
            doc_ids, tfs = entry
            lo = int(np.searchsorted(doc_ids, start, side="left")) if start > 0 else 0
            hi = int(np.searchsorted(doc_ids, end, side="left"))
            df = hi - lo
            if df <= 0:
                continue
            idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
            if idf <= 0.0:
                continue
            sub_ids = doc_ids[lo:hi]
            sub_tf = tfs[lo:hi].astype(np.float64)
            sub_dl = self.doc_lens[sub_ids].astype(np.float64)
            denom = sub_tf + k1 * (1.0 - b + b * (sub_dl / dl_scale))
            contrib = idf * (sub_tf * (k1 + 1.0)) / denom
            np.add.at(scores, sub_ids, contrib)

        if exclude_positions:
            excl = [int(p) for p in exclude_positions if start <= int(p) < end]
            if excl:
                scores[excl] = 0.0
        return scores
