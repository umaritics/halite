"""Report figures: drawn only from committed result files, every number traceable, skipped when a file is missing."""
from __future__ import annotations

import ast
import json
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from integrity.bench import figures

BENCH = Path(figures.__file__).parent
RESULTS = BENCH / "results"


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    out = tmp_path_factory.mktemp("figs")
    done = figures.generate(RESULTS, out)
    return out, done


def resolve(root, path: str):
    """Walk `a.b[3].c` where a key may itself hold dots (e.g. a rule named with 0.95)."""
    while path:
        if isinstance(root, list):
            m = re.match(r"\[(\d+)\]\.?", path)
            root, path = root[int(m.group(1))], path[m.end():]
            continue
        key = max((k for k in root if path == k or path.startswith((k + ".", k + "["))), key=len)
        root, path = root[key], path[len(key):].lstrip(".")
    return root


def table_rows(md: str):
    lines = [x for x in md.splitlines() if x.startswith("|")]
    header = [c.strip() for c in lines[0].strip("|").split("|")]
    return [dict(zip(header, [c.strip() for c in row.strip("|").split("|")])) for row in lines[2:]]


def test_every_figure_with_a_file_is_made_and_the_rest_listed_as_skipped(made):
    out, done = made
    index = (out / "index.md").read_text()
    for stem in done["made"]:
        assert (out / f"{stem}.svg").is_file() and (out / f"{stem}.md").is_file()
        assert f"[{stem}]" in index
    for stem, needs in done["skipped"]:
        assert not (out / f"{stem}.svg").exists()
        assert f"{stem}: needs {needs}" in index
    assert {"systems_2024", "reliability_2024", "risk_coverage_2024", "prompt_v1_v2_2024", "label_audit_2024"} <= set(done["made"])


def test_a_missing_file_skips_only_its_figures(tmp_path):
    results = tmp_path / "bench" / "results"
    results.mkdir(parents=True)
    shutil.copy(BENCH / "protocol_2025.json", tmp_path / "bench" / "protocol_2025.json")
    shutil.copy(RESULTS / "label_audit_2024_M2.json", results)
    done = figures.generate(results, tmp_path / "out")
    assert done["made"] == ["label_audit_2024"]
    assert ("systems_2024", "classify_2024_M2_phi4-mini_v1.json") in done["skipped"]
    assert "needs" in (tmp_path / "out" / "index.md").read_text()


def test_svg_is_well_formed_small_and_720_wide(made):
    out, done = made
    for stem in done["made"]:
        path = out / f"{stem}.svg"
        root = ET.parse(path).getroot()
        assert root.get("width") == "720"
        assert path.stat().st_size < 60 * 1024
        assert len(root.findall(".//{http://www.w3.org/2000/svg}text")) > 3


def test_every_tabled_number_equals_the_source_json(made):
    out, done = made
    checked = 0
    for stem in done["made"]:
        for row in table_rows((out / f"{stem}.md").read_text()):
            source = row["source"]
            derived = source.startswith("1 - ")
            fname, _, path = source.removeprefix("1 - ").partition(":")
            obj = resolve(json.loads((RESULTS / fname).read_text()), path)
            for column, text in row.items():
                if column in ("source", "panel", "series", "quantity", "bin", "field") or text == "-":
                    continue
                if "field" in row:  # label audit: one row per field of the source object
                    expected = obj[row["field"]]
                    column_value = float(text)
                    assert abs(column_value - expected) <= 5e-5 + 1e-12
                    checked += 1
                    break
                if column in ("low", "high") and derived:
                    expected = 1 - obj["high" if column == "low" else "low"]
                elif column == "value" and derived:
                    expected = 1 - obj["value"]
                elif column == "value" and "value" not in obj:
                    continue
                elif column == "auto_accepted_share":  # derived from the row's own counts
                    expected = obj["auto_accepted"] / (obj["auto_accepted"] + obj["needs_review"] + obj["no_action"])
                else:
                    expected = obj[column]
                assert abs(float(text) - expected) <= 5e-5 + 1e-12, (stem, row)
                checked += 1
    assert checked > 100


def test_2024_figures_say_not_a_test_result(made):
    out, done = made
    for stem in done["made"]:
        if stem.endswith("2024"):
            assert "Select year: not a test result" in (out / f"{stem}.svg").read_text()
            assert "Select year: not a test result" in (out / f"{stem}.md").read_text()
            assert "n = " in (out / f"{stem}.svg").read_text()


def test_2025_status_is_held_out_when_the_protocol_says_so():
    protocol = json.loads((BENCH / "protocol_2025.json").read_text())
    assert figures.status_line(2025, protocol) == f"Held-out test, pre-registered ({protocol['version']})"
    assert figures.status_line(2024, protocol) == figures.SELECT_STATUS
    assert figures.status_line(2023, protocol) == figures.SELECT_STATUS


def test_series_colours_are_fixed_per_entity(made):
    out, _ = made
    systems = (out / "systems_2024.svg").read_text()
    assert figures.BLUE in systems and figures.AQUA in systems and figures.ORANGE in systems
    versions = (out / "prompt_v1_v2_2024.svg").read_text()
    assert figures.BLUE in versions and figures.ORANGE in versions and figures.AQUA not in versions


def test_old_system_precision_is_one_minus_wrong_share(made):
    out, _ = made
    rows = [r for r in table_rows((out / "systems_2024.md").read_text())
            if r["series"] == "Old system as deployed" and r["panel"] == "Precision"]
    assert rows[0]["source"].startswith("1 - ")


def test_risk_coverage_skips_rows_without_accepted_pairs_and_marks_both_operating_points(made):
    out, _ = made
    rows = table_rows((out / "risk_coverage_2024.md").read_text())
    assert sum(1 for r in rows if r["series"].startswith("operating point")) == 2
    assert all(int(r["auto_accepted"]) > 0 for r in rows)
    assert "alpha 0.03" in (out / "risk_coverage_2024.svg").read_text()


def test_reliability_tables_skip_empty_bins_and_label_n(made):
    out, _ = made
    bins = [r for r in table_rows((out / "reliability_2024.md").read_text()) if r["bin"][0].isdigit()]
    assert bins and all(int(r["n"]) > 0 for r in bins)


def test_no_hand_typed_floats_in_the_module():
    tree = ast.parse(Path(figures.__file__).read_text())
    floats = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, float)]
    assert all(v in (0.0, 1.0) for v in floats), floats


def test_a_comparison_across_maskings_names_both_in_the_subtitle(made):
    out, done = made
    assert "masking_m1_m2_2024" in done["made"]
    md = (out / "masking_m1_m2_2024.md").read_text()
    assert "masking M2 and M1" in md
    assert "masking M2 ·" not in md
    # A comparison within one masking keeps the single name.
    assert "masking M2 ·" in (out / "prompt_v1_v2_2024.md").read_text()
