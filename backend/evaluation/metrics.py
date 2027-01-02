"""Benchmark metrics for Suite A and Suite B."""
from __future__ import annotations

import math
import random
from typing import Iterable


def top_k_hit(ranked_parts: list[str], target: str, k: int) -> bool:
    if not target:
        return False
    return target in ranked_parts[:k]


def summarise_hits(hits: list[bool]) -> dict:
    n = len(hits)
    if n == 0:
        return {"n": 0, "top1": 0.0, "top3": 0.0, "top5": 0.0}
    top1 = sum(hits) / n
    return {"n": n, "top1": round(top1, 4)}


def bootstrap_mean_ci(
    values: list[float], samples: int = 1000, seed: int = 42
) -> tuple[float, float]:
    """Bootstrap 95% confidence interval for the mean of ``values``."""
    if not values:
        return (0.0, 0.0)
    rng = random.Random(seed)
    n = len(values)
    stats: list[float] = []
    for _ in range(samples):
        draw = [float(values[rng.randrange(n)]) for _ in range(n)]
        stats.append(sum(draw) / n)
    stats.sort()
    lo = stats[int(0.025 * samples)]
    hi = stats[int(0.975 * samples) - 1]
    return (round(lo, 4), round(hi, 4))


def bootstrap_top1_ci(hits: list[bool], samples: int = 1000, seed: int = 42) -> tuple[float, float]:
    return bootstrap_mean_ci([1.0 if h else 0.0 for h in hits], samples=samples, seed=seed)


def recall_at_k(relevances: Iterable[int], total_relevant: int, k: int = 10) -> float:
    """Fraction of all relevant docs (grade >= 1) appearing in top-k hits."""
    if total_relevant <= 0 or k <= 0:
        return 0.0
    found = sum(1 for rel in list(relevances)[:k] if rel >= 1)
    return min(1.0, found / total_relevant)


def mrr(relevances: Iterable[int]) -> float:
    """Reciprocal rank of the first relevant hit (grade >= 1)."""
    for idx, rel in enumerate(relevances, start=1):
        if rel >= 1:
            return 1.0 / idx
    return 0.0


def ndcg_at_k(relevances: Iterable[int], k: int = 10, *, total_grade_counts: tuple[int, int] | None = None) -> float:
    """Normalized discounted cumulative gain at k with graded relevance (0, 1, 2)."""
    rels = [max(0, int(r)) for r in list(relevances)[:k]]
    if not rels:
        return 0.0
    dcg = sum(((2 ** rel) - 1) / math.log2(idx + 1) for idx, rel in enumerate(rels, start=1))
    if dcg <= 0:
        return 0.0
    if total_grade_counts is not None:
        g2, g1 = total_grade_counts
        ideal = ([2] * min(k, max(0, g2))) + ([1] * max(0, min(k - min(k, max(0, g2)), max(0, g1))))
    else:
        ideal = sorted(rels, reverse=True)
    idcg = sum(((2 ** rel) - 1) / math.log2(idx + 1) for idx, rel in enumerate(ideal[:k], start=1))
    return (dcg / idcg) if idcg > 0 else 0.0


def paired_bootstrap_ci(
    scores_a: list[float],
    scores_b: list[float],
    samples: int = 1000,
    seed: int = 42,
) -> tuple[float, float, float]:
    """Paired bootstrap CI on (scores_a - scores_b). Returns (mean_diff, ci_low, ci_high)."""
    n = min(len(scores_a), len(scores_b))
    if n == 0:
        return (0.0, 0.0, 0.0)
    diffs = [float(scores_a[i]) - float(scores_b[i]) for i in range(n)]
    mean_diff = sum(diffs) / n
    rng = random.Random(seed)
    boot: list[float] = []
    for _ in range(samples):
        boot.append(sum(diffs[rng.randrange(n)] for _ in range(n)) / n)
    boot.sort()
    lo = boot[int(0.025 * samples)]
    hi = boot[int(0.975 * samples) - 1]
    return (round(mean_diff, 4), round(lo, 4), round(hi, 4))
