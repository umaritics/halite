"""Build the production SymptomPartAssociation gzip artifact on 2023-2025 FAA SDR data."""
from __future__ import annotations

import argparse
import json
import tracemalloc
from pathlib import Path

from evaluation.assoc import SymptomPartAssociation
from evaluation.corpus import load_sdr_raw
from evaluation.rank_b7 import V2Config

DEFAULT_RAW_DIR = Path("data/raw")
DEFAULT_CFG_PATH = Path("evaluation/params/b7_lite_config_v1.json")
DEFAULT_OUT_PATH = Path("retrieval/resources/assoc_v1.json.gz")


def _rss_mb() -> float | None:
    try:
        import psutil  # type: ignore

        return psutil.Process().memory_info().rss / (1024 * 1024)
    except Exception:
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Build assoc_v1.json.gz serving artifact")
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    parser.add_argument("--config", type=Path, default=DEFAULT_CFG_PATH)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_PATH)
    args = parser.parse_args()

    cfg = V2Config.load(args.config) if args.config.is_file() else V2Config()
    corpus = load_sdr_raw(args.raw_dir)
    model = SymptomPartAssociation.fit(
        corpus["Discrepancy"].tolist(),
        corpus["PartName"].tolist(),
        fit_years=[2023, 2024, 2025],
        for_evaluation=False,
        min_part_support=cfg.assoc_min_part_support,
        min_token_df=cfg.assoc_min_token_df,
        max_token_df_ratio=cfg.assoc_max_token_df_ratio,
        beta=cfg.assoc_beta,
        top_parts_per_token=cfg.assoc_top_parts_per_token,
        canon=cfg.canon,
    )
    out = model.save(args.out)
    size_mb = out.stat().st_size / (1024 * 1024)

    rss_before = _rss_mb()
    tracemalloc.start()
    reloaded = SymptomPartAssociation.load(out)
    current_b, peak_b = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    rss_after = _rss_mb()

    stats = {
        "path": str(out),
        "size_mb": round(size_mb, 3),
        "metadata": reloaded.metadata(),
        "tracemalloc_current_mb": round(current_b / (1024 * 1024), 3),
        "tracemalloc_peak_mb": round(peak_b / (1024 * 1024), 3),
        "rss_delta_mb": round(rss_after - rss_before, 3) if (rss_before is not None and rss_after is not None) else None,
    }
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
