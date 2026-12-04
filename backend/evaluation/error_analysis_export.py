"""Export blank human error-analysis / narrative inspection worksheets for Umar (§7 tooling)."""
from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from datetime import timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evaluation.corpus import _normalise_part, load_sdr_raw
from evaluation.embeddings import EmbeddingBackend, load_or_build_corpus_matrix
from evaluation.rank_b2 import rank_parts_bm25
from evaluation.rank_b5 import rank_parts_hybrid
from evaluation.suite_b import _load_pairs, _split_years


def collect_failure_worksheet(
    *,
    raw_dir: Path,
    pairs_path: Path,
    splits_path: Path | None,
    split: str = "test",
    ranker: str = "b5",
    limit: int = 30,
    embedding_backend: str = "fastembed",
    embedding_cache_dir: Path | None = None,
) -> list[dict]:
    """Return up to ``limit`` Suite B misses with blank human-judgement fields."""
    corpus = load_sdr_raw(raw_dir)
    corpus = (
        corpus[corpus["_submitted_dt"].notna()]
        .sort_values("_submitted_dt")
        .reset_index(drop=True)
    )
    corpus_index = corpus.set_index("OperatorControlNumber")

    backend: EmbeddingBackend | None = None
    vectors = None
    if ranker == "b5":
        backend = EmbeddingBackend(kind=embedding_backend)  # type: ignore[arg-type]
        vectors = load_or_build_corpus_matrix(
            corpus, embedding_cache_dir or Path("data/evaluation"), backend
        )

    pairs = _load_pairs(pairs_path)
    years = _split_years(splits_path if splits_path and splits_path.is_file() else None, split)
    if years:
        pairs = pairs[pairs["source_year"].isin(years)]

    rows: list[dict] = []
    for _, pair in pairs.iterrows():
        old_id = pair["superseded_record_id"]
        new_id = pair["superseding_record_id"]
        target = pair["_part_target"]
        if not target or old_id not in corpus_index.index or new_id not in corpus_index.index:
            continue
        old_row = corpus_index.loc[old_id]
        new_row = corpus_index.loc[new_id]
        qt = old_row["_submitted_dt"]
        if qt is None or pd.isna(qt):
            continue
        if hasattr(qt, "to_pydatetime"):
            qt = qt.to_pydatetime()
        if qt.tzinfo is None:
            qt = qt.replace(tzinfo=timezone.utc)
        tail = str(old_row["RegistryNNumber"]).strip() or str(pair.get("tail_number", "")).strip()
        symptom = str(old_row["Discrepancy"]).strip()
        if not tail or not symptom:
            continue

        if ranker == "b5":
            assert vectors is not None and backend is not None
            ranked = rank_parts_hybrid(
                corpus, vectors, backend, tail, symptom, qt, exclude_record_ids={new_id}
            )
        else:
            ranked = rank_parts_bm25(
                corpus, tail, symptom, qt, exclude_record_ids={new_id}
            )
        parts = [_normalise_part(r.get("part_name", "")) for r in ranked if _normalise_part(r.get("part_name", ""))]
        rank_of_target = (parts.index(target) + 1) if target in parts else None
        if rank_of_target == 1:
            continue

        rows.append(
            {
                "superseded_record_id": old_id,
                "superseding_record_id": new_id,
                "tail_number": tail,
                "original_part": _normalise_part(str(old_row.get("PartName", ""))),
                "target_part": target,
                "predicted_top5": ", ".join(parts[:5]),
                "target_rank": rank_of_target if rank_of_target is not None else "MISS",
                "original_text": symptom,
                "correction_text": str(new_row.get("Discrepancy", "")).strip(),
                "human_cause_category": "",
                "human_notes": "",
            }
        )
        if len(rows) >= limit:
            break
    return rows


def sample_narratives_for_review(raw_dir: Path, *, count: int = 100, seed: int = 42) -> list[dict]:
    """Sample ``count`` narratives with blank abbreviation notes for human inspection."""
    corpus = load_sdr_raw(raw_dir)
    if corpus.empty:
        return []
    rng = random.Random(seed)
    indices = corpus.index.tolist()
    picked = rng.sample(indices, min(count, len(indices)))
    out: list[dict] = []
    for idx in picked:
        row = corpus.loc[idx]
        out.append(
            {
                "record_id": str(row.get("OperatorControlNumber", "")),
                "part_name": str(row.get("PartName", "")),
                "jasc_code": str(row.get("JASCCode", "")),
                "discrepancy": str(row.get("Discrepancy", "")),
                "human_abbreviations_found": "",
            }
        )
    return out


def _write_csv(rows: list[dict], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        out_path.write_text("", encoding="utf-8")
        return
    with out_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Export Umar error-analysis worksheet")
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--pairs", type=Path, default=Path("data/processed/correction_pairs.csv"))
    parser.add_argument("--splits", type=Path, default=Path("data/evaluation/splits.json"))
    parser.add_argument("--split", choices=("tune", "test", "all"), default="test")
    parser.add_argument("--ranker", choices=("b2", "b5"), default="b5")
    parser.add_argument("--limit", type=int, default=30)
    parser.add_argument("--embedding-backend", choices=("fastembed", "hashing"), default="fastembed")
    parser.add_argument("--out", type=Path, default=Path("data/evaluation/error_analysis_sheet.csv"))
    parser.add_argument("--narratives-out", type=Path, default=None)
    parser.add_argument("--narrative-count", type=int, default=100)
    args = parser.parse_args()

    failures = collect_failure_worksheet(
        raw_dir=args.raw_dir,
        pairs_path=args.pairs,
        splits_path=args.splits,
        split=args.split,
        ranker=args.ranker,
        limit=args.limit,
        embedding_backend=args.embedding_backend,
    )
    if args.out.suffix.lower() == ".json":
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(failures, indent=2), encoding="utf-8")
    else:
        _write_csv(failures, args.out)
    print(f"Wrote {len(failures)} error-analysis cases to {args.out}")

    if args.narratives_out is not None:
        narratives = sample_narratives_for_review(args.raw_dir, count=args.narrative_count)
        _write_csv(narratives, args.narratives_out)
        print(f"Wrote {len(narratives)} narrative samples to {args.narratives_out}")


if __name__ == "__main__":
    main()
