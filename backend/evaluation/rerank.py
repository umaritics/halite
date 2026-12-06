"""Optional CPU cross-encoder reranker (offline evaluation only)."""
from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path
from typing import Literal, Sequence

logger = logging.getLogger(__name__)

DEFAULT_RERANK_MODEL = "Xenova/ms-marco-MiniLM-L-6-v2"
DEFAULT_CACHE_DIR = Path("data/evaluation/b7_cache")
RerankBackendKind = Literal["fastembed", "none"]


def _query_hash(query: str) -> str:
    return hashlib.sha256((query or "").encode("utf-8")).hexdigest()[:24]


class CrossEncoderReranker:
    """Lazy FastEmbed cross-encoder reranker with per-(query, record_id) disk caching."""

    def __init__(
        self,
        *,
        model_name: str = DEFAULT_RERANK_MODEL,
        backend: RerankBackendKind = "fastembed",
        cache_dir: Path | None = DEFAULT_CACHE_DIR,
    ) -> None:
        self.model_name = model_name
        self.backend = backend
        self.cache_dir = Path(cache_dir) if cache_dir is not None else None
        self._model = None
        self.available: bool = backend != "none"
        self.unavailable_reason: str | None = "disabled_backend_none" if backend == "none" else None

    def _lazy_model(self):
        if not self.available:
            return None
        if self._model is not None:
            return self._model
        try:
            from fastembed.rerank.cross_encoder import TextCrossEncoder

            self._model = TextCrossEncoder(model_name=self.model_name)
            return self._model
        except Exception as exc:
            self.available = False
            self.unavailable_reason = f"rerank unavailable ({type(exc).__name__}: {exc})"
            logger.warning("CrossEncoderReranker unavailable: %s", self.unavailable_reason)
            return None

    def _cache_file(self, query_key: str) -> Path | None:
        if self.cache_dir is None:
            return None
        slug = self.model_name.replace("/", "_")
        return self.cache_dir / f"{slug}_{query_key}.json"

    def score_records(
        self,
        query: str,
        records: Sequence[tuple[str, str]],
    ) -> dict[str, float]:
        """Return ``{record_id: ce_score}`` for ``[(record_id, text), ...]``."""
        if self.backend == "none" or not records or not query.strip():
            return {}

        qhash = _query_hash(query)
        cache_file = self._cache_file(qhash)
        cached: dict[str, float] = {}
        if cache_file is not None and cache_file.is_file():
            try:
                cached = {str(k): float(v) for k, v in json.loads(cache_file.read_text(encoding="utf-8")).items()}
            except Exception:
                cached = {}

        missing: list[tuple[str, str]] = [(rid, text) for rid, text in records if rid not in cached]
        if missing:
            model = self._lazy_model()
            if model is None:
                return {rid: cached[rid] for rid, _ in records if rid in cached}
            try:
                docs = [text[:1800] if text else "" for _, text in missing]
                ce_scores = list(model.rerank(query[:1000], docs, batch_size=16))
                for (rid, _), score in zip(missing, ce_scores):
                    cached[rid] = float(score)
                if cache_file is not None:
                    cache_file.parent.mkdir(parents=True, exist_ok=True)
                    cache_file.write_text(json.dumps(cached), encoding="utf-8")
            except Exception as exc:
                self.available = False
                self.unavailable_reason = f"rerank unavailable ({type(exc).__name__}: {exc})"
                logger.warning("CrossEncoderReranker failed mid-run: %s", self.unavailable_reason)

        return {rid: cached[rid] for rid, _ in records if rid in cached}
