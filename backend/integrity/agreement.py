"""Reviewer agreement: export queue items for two reviewers, read their labels, compute Cohen's kappa.

Run from backend/:
  python -m integrity.agreement export --out-csv X.csv --key KEY.json [--n 60] [--seed S] [--allow-neo4j]
  python -m integrity.agreement kappa --a A.csv --b B.csv --out result.json [--key KEY.json]

The export is a seeded random sample of the records awaiting review, read the way the review queue reads them.
No model is called. The reviewers' CSV carries no score, label or confidence (blind); the stored values go to a
separate key file for the analyst. The CSVs hold report text and must stay out of git.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from integrity import dashboard
from integrity.proposal import changed_fields
from integrity.retriage import _all_records, _neo4j_configured, _open_graph

DEFAULT_N = 60
DEFAULT_SEED = 20261203
LABELS = ("accept", "reject", "unsure")
BOOTSTRAP_RESAMPLES = 1000
REVIEW_DIR = Path(__file__).resolve().parents[1] / "data" / "processed" / "integrity_review"
CSV_COLUMNS = (
    "item", "tail_number",
    "new_part_name", "new_jasc_code", "new_part_location", "new_part_condition", "new_occurred_at",
    "prior_part_name", "prior_jasc_code", "prior_part_location", "prior_part_condition", "prior_occurred_at",
    "changed_fields", "new_text", "prior_text", "label",
)
_FIELDS = ("part_name", "jasc_code", "part_location", "part_condition")


def waiting_records(graph_repo) -> list[dict]:
    """The records awaiting a person, in a stable order (record_id), read as the queue reads them."""
    candidates = (
        graph_repo.list_awaiting_review_records()
        if hasattr(graph_repo, "list_awaiting_review_records")
        else _all_records(graph_repo)
    )
    return sorted((r for r in candidates if dashboard._awaiting(r)), key=lambda r: r.get("record_id") or "")


def _changes(record: dict, prior: dict | None) -> str:
    if not prior:
        return ""
    return "; ".join(f"{c['field']}: {c['prior']} -> {c['new']}" for c in changed_fields(record, prior))


def export_items(graph_repo, *, n: int = DEFAULT_N, seed: int = DEFAULT_SEED) -> list[dict]:
    """A seeded random sample of up to n waiting records (all of them when fewer wait); never calls a model."""
    waiting = waiting_records(graph_repo)
    chosen = random.Random(seed).sample(waiting, min(n, len(waiting)))
    prior_ids = {r["record_id"]: dashboard._stored_prior_id(graph_repo, r) for r in chosen}
    wanted = sorted({p for p in prior_ids.values() if p})
    priors = {p["record_id"]: p for p in graph_repo.get_service_records_by_ids(wanted)} if wanted else {}
    width = max(2, len(str(len(chosen))))
    items = []
    for number, record in enumerate(chosen, start=1):
        prior = priors.get(prior_ids[record["record_id"]])
        score, kind = dashboard._score(record)
        item = {
            "item": f"Q{number:0{width}d}",
            "record_id": record["record_id"],
            "prior_record_id": prior["record_id"] if prior else "",
            "tail_number": record.get("tail_number") or record.get("asset_key") or "",
        }
        for field in _FIELDS:
            item[f"new_{field}"] = record.get(field) or ""
            item[f"prior_{field}"] = (prior or {}).get(field) or ""
        item.update({
            "new_occurred_at": record.get("occurred_at") or "",
            "prior_occurred_at": (prior or {}).get("occurred_at") or "",
            "new_text": record.get("text") or "",
            "prior_text": (prior or {}).get("text") or "",
            "changed_fields": _changes(record, prior),
            "label": "",
            # analyst only: kept out of the reviewers' file by write_export
            "stored_score": score, "stored_score_kind": kind,
            "stored_label": record.get("classification_label"),
            "stored_method": record.get("analysis_method"),
            "stored_model_version": record.get("integrity_model_version"),
        })
        items.append(item)
    return items


def _git_commit() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(Path(__file__).resolve().parent),
                              capture_output=True, text=True, check=True).stdout.strip() or None
    except (OSError, subprocess.CalledProcessError):
        return None


def _sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_export(items: list[dict], out_csv, key_json, *, seed: int = DEFAULT_SEED, waiting_total: int | None = None) -> dict:
    """The blind CSV for reviewers and the analyst's key (item -> record ids and the stored model answer)."""
    out_csv, key_json = Path(out_csv), Path(key_json)
    for path in (out_csv, key_json):
        path.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(items)
    key = {
        "meta": {
            "seed": seed, "n": len(items), "waiting_total": waiting_total,
            "created_at": datetime.now(timezone.utc).isoformat(), "git_commit": _git_commit(),
            "csv_sha256": _sha256(out_csv),
        },
        "items": {
            it["item"]: {
                "record_id": it["record_id"], "prior_record_id": it["prior_record_id"],
                "stored_score": it["stored_score"], "stored_score_kind": it["stored_score_kind"],
                "stored_label": it["stored_label"], "stored_method": it["stored_method"],
                "stored_model_version": it["stored_model_version"],
            }
            for it in items
        },
    }
    key_json.write_text(json.dumps(key, indent=2, sort_keys=True), encoding="utf-8")
    return key


def read_labels(path) -> dict[str, str]:
    """item -> accept, reject or unsure; anything else, a missing item or a duplicate item raises ValueError."""
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or "item" not in reader.fieldnames or "label" not in reader.fieldnames:
            raise ValueError(f"{path}: the file needs the columns item and label")
        labels: dict[str, str] = {}
        for number, row in enumerate(reader, start=2):
            item = (row.get("item") or "").strip()
            raw = (row.get("label") or "").strip()
            if not item:
                if not raw:
                    continue  # a blank line
                raise ValueError(f"{path}: line {number} has a label but no item")
            if item in labels:
                raise ValueError(f"{path}: item {item} appears more than once")
            label = raw.casefold()
            if label not in LABELS:
                raise ValueError(f"{path}: item {item} has label {raw!r}; expected one of {', '.join(LABELS)}")
            labels[item] = label
    return labels


def _kappa(pairs: list[tuple[str, str]]) -> tuple[float, float, float | None]:
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    pe = sum((sum(a == c for a, _ in pairs) / n) * (sum(b == c for _, b in pairs) / n) for c in LABELS)
    return po, pe, None if pe >= 1 - 1e-12 else (po - pe) / (1 - pe)


def cohens_kappa(a: dict, b: dict, *, seed: int = DEFAULT_SEED, resamples: int = BOOTSTRAP_RESAMPLES) -> dict:
    """Cohen's kappa over the items both files label, with a 95% bootstrap interval (items resampled)."""
    common = sorted(set(a) & set(b))
    result = {
        "n": len(common), "labels": list(LABELS), "items_only_in_a": sorted(set(a) - set(b)),
        "items_only_in_b": sorted(set(b) - set(a)), "bootstrap_resamples": resamples, "seed": seed,
    }
    if not common:
        raise ValueError("the two files label no item in common")
    pairs = [(a[item], b[item]) for item in common]
    po, pe, kappa = _kappa(pairs)
    matrix = [[sum(1 for x, y in pairs if x == r and y == c) for c in LABELS] for r in LABELS]
    result.update({
        "observed_agreement": po, "expected_agreement": pe, "kappa": kappa,
        "kappa_reason": None if kappa is not None else "expected agreement is 1, so kappa is undefined",
        "confusion_matrix": matrix, "confusion_rows": "reviewer A", "confusion_columns": "reviewer B",
    })
    rng = random.Random(seed)
    draws = []
    for _ in range(resamples):
        k = _kappa([pairs[rng.randrange(len(pairs))] for _ in pairs])[2]
        if k is not None:
            draws.append(k)
    draws.sort()
    if kappa is None or len(draws) < resamples / 2:
        result.update({"kappa_ci95": None, "kappa_ci95_reason": "too few resamples with a defined kappa"})
    else:
        result.update({"kappa_ci95": [draws[int(0.025 * len(draws))], draws[min(len(draws) - 1, int(0.975 * len(draws)))]],
                       "kappa_ci95_reason": None, "bootstrap_defined": len(draws)})
    return result


def adjudication_sheet(a: dict, b: dict, key: dict) -> list[dict]:
    """One row per item the two reviewers labelled differently, for a third reader (no model answer shown)."""
    items = key.get("items", key)
    rows = []
    for item in sorted(set(a) & set(b)):
        if a[item] != b[item]:
            ids = items.get(item, {})
            rows.append({
                "item": item, "label_a": a[item], "label_b": b[item],
                "record_id": ids.get("record_id", ""), "prior_record_id": ids.get("prior_record_id", ""), "label": "",
            })
    return rows


def _refuse(message: str) -> int:
    print(f"refused: {message}", file=sys.stderr)
    return 2


def _export_main(args, graph_repo) -> int:
    if args.n < 1:
        return _refuse("--n must be at least 1")
    if graph_repo is None:
        use_neo4j = _neo4j_configured()
        if use_neo4j and not args.allow_neo4j:
            return _refuse("the settings point at a Neo4j graph; pass --allow-neo4j to read it (nothing is written to it)")
        print(f"reading from the {'Neo4j' if use_neo4j else 'in-memory'} graph (nothing is written to it)")
        graph_repo = _open_graph(use_neo4j)
    else:
        print(f"reading from the {'in-memory' if graph_repo.is_memory else 'Neo4j'} graph (nothing is written to it)")
    total = len(waiting_records(graph_repo))
    items = export_items(graph_repo, n=args.n, seed=args.seed)
    write_export(items, args.out_csv, args.key, seed=args.seed, waiting_total=total)
    note = "" if len(items) == args.n else f" (fewer than the {args.n} asked for: only {total} wait for review, so all are exported)"
    print(f"exported {len(items)} of {total} waiting records{note}\n  reviewers' file: {args.out_csv}\n  key (analyst only): {args.key}")
    print("these files hold report text: keep them out of git")
    return 0


def _kappa_main(args) -> int:
    try:
        a, b = read_labels(args.a), read_labels(args.b)
        key = json.loads(Path(args.key).read_text(encoding="utf-8")) if args.key else None
        result = cohens_kappa(a, b, seed=args.seed)
    except (ValueError, OSError) as error:  # json.JSONDecodeError is a ValueError
        return _refuse(str(error))
    result["meta"] = {
        "a_sha256": _sha256(args.a), "b_sha256": _sha256(args.b), "n": result["n"], "seed": args.seed,
        "git_commit": _git_commit(), "created_at": datetime.now(timezone.utc).isoformat(),
        "key_seed": (key or {}).get("meta", {}).get("seed"),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, sort_keys=True), encoding="utf-8")
    if key is not None:
        rows = adjudication_sheet(a, b, key)
        sheet = out.with_name(out.stem + "_adjudication.csv")
        with sheet.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["item", "label_a", "label_b", "record_id", "prior_record_id", "label"])
            writer.writeheader()
            writer.writerows(rows)
        print(f"{len(rows)} disagreements written to {sheet}")
    ci = result["kappa_ci95"]
    kappa = "undefined" if result["kappa"] is None else f"{result['kappa']:.3f}"
    interval = "n/a" if ci is None else f"{ci[0]:.3f} to {ci[1]:.3f}"
    print(f"n={result['n']} observed={result['observed_agreement']:.3f} expected={result['expected_agreement']:.3f} "
          f"kappa={kappa} (95% bootstrap interval {interval})")
    return 0


def main(argv=None, *, graph_repo=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    export = sub.add_parser("export", help="write the blind CSV for reviewers and the analyst's key")
    export.add_argument("--out-csv", default=str(REVIEW_DIR / "review_items.csv"))
    export.add_argument("--key", default=str(REVIEW_DIR / "review_key.json"))
    export.add_argument("--n", type=int, default=DEFAULT_N)
    export.add_argument("--seed", type=int, default=DEFAULT_SEED)
    export.add_argument("--allow-neo4j", action="store_true", help="read the Neo4j the settings point at; without it only the in-memory graph is opened")
    kappa = sub.add_parser("kappa", help="Cohen's kappa from two label files")
    kappa.add_argument("--a", required=True)
    kappa.add_argument("--b", required=True)
    kappa.add_argument("--out", required=True)
    kappa.add_argument("--key", default=None)
    kappa.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args(argv)
    return _export_main(args, graph_repo) if args.command == "export" else _kappa_main(args)


if __name__ == "__main__":
    sys.exit(main())
