"""Verify 2023 corpus support (>= 20 occurrences) for every entry in ABBREVIATIONS."""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

from common.faa_abbreviations import ABBREVIATIONS
from evaluation.bm25 import tokenize

DEFAULT_RAW_2023 = Path("data/raw/SDR-2023.csv")
DEFAULT_OUT = Path("../docs/work/umar/retrieval_v2/abbreviation_support_2023.json")
MIN_SUPPORT = 20


def check_support(raw_2023_path: Path = DEFAULT_RAW_2023, min_support: int = MIN_SUPPORT) -> dict:
    if not raw_2023_path.is_file():
        raise FileNotFoundError(f"Missing 2023 raw SDR CSV: {raw_2023_path}")

    df = pd.read_csv(raw_2023_path, dtype=str, usecols=["Discrepancy"]).fillna("")
    counts: Counter[str] = Counter()
    for text in df["Discrepancy"]:
        counts.update(tokenize(text))

    entries: list[dict] = []
    unsupported: list[dict] = []
    for abbr, expansion in sorted(ABBREVIATIONS.items()):
        cnt = int(counts.get(abbr, 0))
        row = {"abbr": abbr, "expansion": expansion, "count_2023": cnt, "supported": cnt >= min_support}
        entries.append(row)
        if cnt < min_support:
            unsupported.append(row)

    return {
        "source": str(raw_2023_path),
        "rows_scanned": int(len(df)),
        "min_support": min_support,
        "abbreviation_count": len(entries),
        "unsupported_count": len(unsupported),
        "unsupported": unsupported,
        "entries": sorted(entries, key=lambda r: (-r["count_2023"], r["abbr"])),
    }


def main() -> None:
    report = check_support()
    DEFAULT_OUT.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(
        f"Checked {report['abbreviation_count']} abbreviations on {report['rows_scanned']} 2023 rows; "
        f"unsupported={report['unsupported_count']}"
    )
    if report["unsupported_count"] > 0:
        for row in report["unsupported"]:
            print("  UNSUPPORTED:", row, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
