"""Retrieval evaluation tables; imported by the model registry so create_all creates them."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .identity import Base, _uuid, utc_now


class EvaluationRun(Base):
    """Persisted metadata and summary metrics for one retrieval evaluation run."""

    __tablename__ = "evaluation_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    suite: Mapped[str] = mapped_column(String(16), index=True, nullable=False)
    ranker: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    split: Mapped[str] = mapped_column(String(16), index=True, nullable=False)
    pairs_evaluated: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    pairs_skipped: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    top1_accuracy: Mapped[float | None] = mapped_column(Float, nullable=True)
    top3_accuracy: Mapped[float | None] = mapped_column(Float, nullable=True)
    top5_accuracy: Mapped[float | None] = mapped_column(Float, nullable=True)
    top1_ci_low: Mapped[float | None] = mapped_column(Float, nullable=True)
    top1_ci_high: Mapped[float | None] = mapped_column(Float, nullable=True)
    metrics_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    commit_sha: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    corpus_fingerprint: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    generated_at: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
