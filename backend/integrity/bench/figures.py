"""Report figures for the Record Integrity chapter, drawn from committed result files only.

Run from backend/:
  python -m integrity.bench.figures --results integrity/bench/results --out ../docs/work/shahmeer/figures

Every number drawn or tabled is read from a result JSON; nothing is typed here. A figure whose file is missing is
skipped and listed in index.md. The SVG is written by hand (no plotting library). Each figure is an .svg plus an .md
holding the plotted values; every table row names its source as `file:path`, and a row marked `1 - ` is one minus
that value (the old system's precision, derived from its wrong share among auto-links).
"""
from __future__ import annotations

import argparse
import json
import textwrap
from pathlib import Path
from xml.sax.saxutils import escape

# ---- style: the team's chart method ------------------------------------------------------------------
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e7e6e2"
FONT = "system-ui, -apple-system, 'Segoe UI', sans-serif"
WIDTH, MARGIN = 720, 16
MARK_R, LINE_W, CAP = 4, 2, 3  # 8px markers, 2px lines, 6px whisker caps
WHISKER_W = "1.5"
HEADER_H = 100
CAPTION_CHARS = 100
SELECT_STATUS = "Select year: not a test result"
HELDOUT_STATUS = "Held-out test, pre-registered"
SUBTITLE_TAIL = "95% bootstrap intervals clustered by new report"
RULE_NAME = "same_date_containment_0.95_new_longer"  # the rule baseline the protocol names
MODEL = "phi4-mini"


class Missing(Exception):
    """A figure's input file is not there; the figure is skipped."""


# ---- reading -----------------------------------------------------------------------------------------
def load(results: Path, name: str) -> dict:
    path = results / name
    if not path.is_file():
        raise Missing(name)
    return json.loads(path.read_text())


def try_load(results: Path, name: str):
    try:
        return load(results, name)
    except Missing:
        return None


def status_line(year: int, protocol: dict | None) -> str:
    if year >= (protocol or {}).get("test_year", year + 1):
        return f"{HELDOUT_STATUS} ({protocol['version']})"
    return SELECT_STATUS


def reports_for(n_pairs: int, *blocks) -> int | None:
    """n_reports for a set of pairs, only when a result file states it for exactly that many pairs."""
    for block in blocks:
        if isinstance(block, dict) and block.get("n") == n_pairs and block.get("n_reports"):
            return block["n_reports"]
    return None


def subtitle(year, masking, n_pairs, n_reports) -> str:
    reports = f"{n_reports} reports" if n_reports else "report count not in the file"
    return f"{year} · masking {masking} · n = {n_pairs} pairs ({reports}) · {SUBTITLE_TAIL}"


def calibration_pair_block(results: Path, year: int):
    """The all-pairs hand-weighted block of the calibration (2024) or held-out (later) file, used for the report count."""
    if year == 2024:
        doc = try_load(results, "calibration_2024_M2.json")
        return (doc or {}).get("handweighted")
    doc = try_load(results, f"heldout_{year}_M2.json")
    return ((doc or {}).get("calibration") or {}).get("handweighted")


# ---- SVG pieces --------------------------------------------------------------------------------------
def text(x, y, s, size=12, fill=INK, anchor="start", weight="normal"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{weight}">{escape(str(s))}</text>')


def line(x1, y1, x2, y2, stroke=GRID, width=1, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" '
            f'stroke-width="{width}"{d}/>')


def dot(x, y, colour, hollow=False):
    fill = SURFACE if hollow else colour
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{MARK_R}" fill="{fill}" stroke="{colour}" stroke-width="{LINE_W}"/>'


def whisker(x_lo, x_hi, y, colour):
    return "".join([
        line(x_lo, y, x_hi, y, colour, WHISKER_W),
        line(x_lo, y - CAP, x_lo, y + CAP, colour, WHISKER_W),
        line(x_hi, y - CAP, x_hi, y + CAP, colour, WHISKER_W),
    ])


def legend(items, y):
    out, x = [], MARGIN
    for kind, colour, label in items:
        if kind in ("dash", "line"):
            out.append(line(x, y - 4, x + 18, y - 4, colour, LINE_W, "4 3" if kind == "dash" else None))
            x += 24
        else:
            out.append(dot(x + 5, y - 4, colour, hollow=kind == "hollow"))
            x += 16
        out.append(text(x, y, label, 12, INK2))
        x += len(label) * 7 + 22
    return "".join(out)


def frame(title, sub, status, legend_items, body, body_h, caption):
    wrapped = [row for para in caption for row in textwrap.wrap(para, CAPTION_CHARS)] or [""]
    caption_y = HEADER_H + body_h + 16
    height = caption_y + 15 * len(wrapped) + MARGIN
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" '
        f'font-family="{FONT}">',
        f"<title>{escape(title)}</title>",
        f'<rect width="{WIDTH}" height="{height}" fill="{SURFACE}"/>',
        text(MARGIN, 26, title, 14, INK, weight="600"),
        text(MARGIN, 46, sub, 12, INK2),
        text(MARGIN, 64, status, 12, INK, weight="600"),
        legend(legend_items, 86) if legend_items else "",
        body,
    ]
    parts += [text(MARGIN, caption_y + 15 * i, row, 12, INK2) for i, row in enumerate(wrapped)]
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def pct(v):
    return f"{v * 100:.1f}%"


def cell(v):
    if v is None:
        return "-"
    return f"{v:.4f}" if isinstance(v, float) else str(v)


def md_doc(title, sub, status, caption, columns, rows):
    out = [f"# {title}", "", sub, "", f"**{status}**", ""]
    out += [*caption, ""]
    out += ["| " + " | ".join(columns) + " |", "|" + "|".join(" --- " for _ in columns) + "|"]
    out += ["| " + " | ".join(cell(r.get(c)) for c in columns) + " |" for r in rows]
    return "\n".join(out) + "\n"


def bundle(title, year, masking, n, n_reports, protocol, legend_items, body, body_h, caption, rows, columns, short):
    sub, status = subtitle(year, masking, n, n_reports), status_line(year, protocol)
    return {
        "svg": frame(title, sub, status, legend_items, body, body_h, caption),
        "md": md_doc(title, sub, status, caption, columns, rows),
        "caption": short,
        "files": sorted({r["source"].split(":")[0].removeprefix("1 - ") for r in rows}),
    }


# ---- dot panels (figures 1, 4, 5) --------------------------------------------------------------------
LABEL_W, PANEL_W, PANEL_GAP, ROW_H, PANEL_TOP = 176, 140, 30, 36, 30
METRICS = [("precision", "Precision"), ("recall", "Recall"), ("false_link_rate", "False-link rate")]
TITLES = dict(METRICS)
TABLE_COLS = ["panel", "series", "value", "low", "high", "source"]


def dot_panels(rows, series):
    """rows: [{series, metric, value, low, high}]; series: [(name, colour)] top to bottom. One 0-100% scale per panel."""
    x0 = MARGIN + LABEL_W
    height = PANEL_TOP + ROW_H * len(series) + 22
    body = []
    for m, (key, mtitle) in enumerate(METRICS):
        px = x0 + m * (PANEL_W + PANEL_GAP)
        body.append(text(px, HEADER_H + 14, mtitle, 12, INK, weight="600"))
        for tick, lab in ((0, "0%"), (PANEL_W // 2, "50%"), (PANEL_W, "100%")):
            body.append(line(px + tick, HEADER_H + PANEL_TOP - 8, px + tick, HEADER_H + height - 22))
            body.append(text(px + tick, HEADER_H + height - 6, lab, 11, INK2, "middle"))
        for r, (name, colour) in enumerate(series):
            row = next(x for x in rows if x["metric"] == key and x["series"] == name)
            y = HEADER_H + PANEL_TOP + ROW_H * r + ROW_H // 2 - 8
            body.append(line(px, y, px + PANEL_W, y))
            lo, hi, v = (px + row[k] * PANEL_W for k in ("low", "high", "value"))
            body.append(whisker(lo, hi, y, colour) + dot(v, y, colour))
            if hi + 44 <= px + PANEL_W + PANEL_GAP // 2:
                body.append(text(hi + 7, y + 4, pct(row["value"]), 11, INK))
            else:
                body.append(text(lo - 7, y + 4, pct(row["value"]), 11, INK, "end"))
    for r, (name, _) in enumerate(series):
        y = HEADER_H + PANEL_TOP + ROW_H * r + ROW_H // 2 - 8
        body.append(text(MARGIN, y + 4, name, 12, INK))
    return "".join(body), height


def make_row(series_name, metric, block, key, src):
    v = block[key]
    return {"series": series_name, "metric": metric, "value": v["value"], "low": v["low"], "high": v["high"],
            "source": f"{src}.{key}"}


def with_panel(rows):
    return [{"panel": TITLES[r["metric"]], **r} for r in rows]


def fig_systems(results, year, protocol):
    v1_name, base_name = f"classify_{year}_M2_{MODEL}_v1.json", f"baselines_{year}_M2.json"
    cl, base = load(results, v1_name), load(results, base_name)
    n = cl["n_pairs_scored"]
    rule = base["rules"][RULE_NAME]["top_candidate_only"]
    dep, old = cl["systems"]["deployed_end_to_end"], cl["handweighted_v0"]["as_deployed"]
    series = [("Deployed pipeline (model)", BLUE), ("Best rule (top candidate)", AQUA), ("Old system as deployed", ORANGE)]
    src_dep = f"{v1_name}:systems.deployed_end_to_end"
    src_rule = f"{base_name}:rules.{RULE_NAME}.top_candidate_only"
    src_old = f"{v1_name}:handweighted_v0.as_deployed"
    rows = [make_row(series[0][0], k, dep, k, src_dep) for k, _ in METRICS]
    rows += [make_row(series[1][0], k, rule, k, src_rule) for k, _ in METRICS]
    wrong = old["wrong_among_auto_links"]
    rows.append({"series": series[2][0], "metric": "precision", "value": 1 - wrong["value"], "low": 1 - wrong["high"],
                 "high": 1 - wrong["low"], "source": f"1 - {src_old}.wrong_among_auto_links"})
    rows.append(make_row(series[2][0], "recall", old, "positives_auto_linked", src_old))
    rows.append(make_row(series[2][0], "false_link_rate", old, "false_link_rate", src_old))
    body, h = dot_panels(rows, series)
    caption = [
        f"Files: {v1_name} (deployed pipeline and old system), {base_name} (best rule, top candidate only). "
        f"Old system as deployed (threshold {old['threshold']}): precision = 1 - wrong_among_auto_links, "
        "recall = positives_auto_linked, false-link rate as recorded. Each panel runs 0-100%; dots are point "
        "estimates, whiskers 95% intervals.",
    ]
    return bundle(f"Systems compared, {year}", year, cl["meta"]["masking"], n, reports_for(n, calibration_pair_block(results, year)),
                  protocol, [("dot", c, name) for name, c in series], body, h, caption, with_panel(rows), TABLE_COLS,
                  f"Precision, recall and false-link rate of the deployed pipeline, the best rule and the old system, {year}.")


def fig_versions(results, year, protocol, a_name, b_name, labels, title, short):
    a, b = load(results, a_name), load(results, b_name)
    n = a["n_pairs_scored"]
    series = [(labels[0], BLUE), (labels[1], ORANGE)]
    rows = []
    for (label, _), doc, fname in zip(series, (a, b), (a_name, b_name)):
        block = doc["systems"]["deployed_end_to_end"]
        rows += [make_row(label, k, block, k, f"{fname}:systems.deployed_end_to_end") for k, _ in METRICS]
    body, h = dot_panels(rows, series)
    caption = [f"Files: {a_name} (n = {n} pairs) and {b_name} (n = {b['n_pairs_scored']} pairs), deployed pipeline "
               "(systems.deployed_end_to_end). Each panel runs 0-100%; dots are point estimates, whiskers 95% intervals."]
    # When the two files differ in masking, name both, so the subtitle never claims one masking for both.
    maskings = a["meta"]["masking"] if a["meta"]["masking"] == b["meta"]["masking"] else \
        f'{a["meta"]["masking"]} and {b["meta"]["masking"]}'
    return bundle(title, year, maskings, n, reports_for(n, calibration_pair_block(results, year)), protocol,
                  [("dot", c, name) for name, c in series], body, h, caption, with_panel(rows), TABLE_COLS, short)


# ---- reliability (figure 2) --------------------------------------------------------------------------
PLOT = 400
PLOT_X, PLOT_Y = 72, HEADER_H + 14


def axes(body, x_ticks, y_ticks, x_label, y_label):
    """Square plot frame with a grid; ticks are (fraction_of_axis, label)."""
    for f, lab in x_ticks:
        body.append(line(PLOT_X + f * PLOT, PLOT_Y, PLOT_X + f * PLOT, PLOT_Y + PLOT))
        body.append(text(PLOT_X + f * PLOT, PLOT_Y + PLOT + 16, lab, 11, INK2, "middle"))
    for f, lab in y_ticks:
        body.append(line(PLOT_X, PLOT_Y + PLOT - f * PLOT, PLOT_X + PLOT, PLOT_Y + PLOT - f * PLOT))
        body.append(text(PLOT_X - 8, PLOT_Y + PLOT - f * PLOT + 4, lab, 11, INK2, "end"))
    body.append(text(PLOT_X + PLOT // 2, PLOT_Y + PLOT + 34, x_label, 12, INK2, "middle"))
    body.append(f'<text transform="translate(18 {PLOT_Y + PLOT // 2}) rotate(-90)" font-size="12" fill="{INK2}" '
                f'text-anchor="middle">{escape(y_label)}</text>')


def spread_labels(slots):
    """[[y, label]] -> labels pushed apart so none overlap."""
    slots.sort()
    for i in range(1, len(slots)):
        slots[i][0] = max(slots[i][0], slots[i - 1][0] + 16)
    return slots


def fig_reliability(results, year, protocol):
    if year == 2024:
        name = "calibration_2024_M2.json"
        doc = load(results, name)
        blocks = {k: (doc[k], k) for k in ("logistic", "handweighted")}
    else:
        name = f"heldout_{year}_M2.json"
        doc = load(results, name)
        blocks = {k: (doc["calibration"][k], f"calibration.{k}") for k in ("logistic", "handweighted")}
    series = [("Fitted logistic", BLUE, "logistic"), ("Hand-weighted", ORANGE, "handweighted")]
    body, rows, stats, slots, plotted = [], [], [], [], []
    quarters = [(i / 4, f"{i / 4:.2f}") for i in range(5)]
    axes(body, quarters, quarters, "mean predicted score in the bin", "observed rate of true corrections")
    body.append(line(PLOT_X, PLOT_Y + PLOT, PLOT_X + PLOT, PLOT_Y, INK2, 1, "5 4"))
    for label, colour, key in series:
        block, path = blocks[key]
        staging = block.get("as_staging_scores_them")
        used, used_path = (staging, f"{path}.as_staging_scores_them") if staging else (block, path)
        plotted.append(used)
        pts = [(i, b) for i, b in enumerate(used["reliability"]) if b["n"] and b["mean_p"] is not None]
        coords = [(PLOT_X + b["mean_p"] * PLOT, PLOT_Y + PLOT - b["observed_rate"] * PLOT) for _, b in pts]
        body.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in coords)}" fill="none" '
                    f'stroke="{colour}" stroke-width="{LINE_W}"/>')
        body.extend(dot(x, y, colour) for x, y in coords)
        slots.append([coords[-1][1], label])
        rows += [{"series": label, "bin": f"{b['bin_low']:.1f}-{b['bin_high']:.1f}", "n": b["n"], "mean_p": b["mean_p"],
                  "observed_rate": b["observed_rate"], "source": f"{name}:{used_path}.reliability[{i}]"} for i, b in pts]
        stats.append((label, used["ece"], used["brier"], f"{name}:{used_path}", "rank-1 pairs" if staging else "all pairs"))
    for y, label in spread_labels(slots):
        body.append(text(PLOT_X + PLOT + 10, y + 4, label, 12, INK))
    caption = [f"{label} ({scope}): ECE {e['value']:.3f} ({e['low']:.3f}-{e['high']:.3f}), "
               f"Brier {b['value']:.3f} ({b['low']:.3f}-{b['high']:.3f})." for label, e, b, _, scope in stats]
    caption.append(f"File: {name}, the rank-1 block as_staging_scores_them. ECE is expected calibration error. Bins with no "
                   "pairs are skipped. Point size encodes nothing; per-bin n is in the table. The dashed line is perfect calibration.")
    for label, e, b, path, _ in stats:
        rows += [{"series": label, "bin": metric, "value": v["value"], "low": v["low"], "high": v["high"],
                  "source": f"{path}.{metric.lower()}"} for metric, v in (("ECE", e), ("Brier", b))]
    full = plotted[0]  # the plotted block: rank-1 pairs where the file has them
    return bundle(f"Reliability of the score, {year}", year, doc["meta"]["masking"], full["n"], full.get("n_reports"),
                  protocol, [("line", c, lab) for lab, c, _ in series] + [("dash", INK2, "Perfect calibration")],
                  "".join(body), PLOT + 48, caption, rows,
                  ["series", "bin", "n", "mean_p", "observed_rate", "value", "low", "high", "source"],
                  f"Reliability of the fitted and hand-weighted scores on rank-1 pairs, {year}: observed rate against mean score.")


# ---- risk against coverage (figure 3) ----------------------------------------------------------------
def fig_risk_coverage(results, year, protocol):
    if protocol is None:
        raise Missing("protocol_2025.json")
    name, curve_path = ("policy_2024_M2.json", "curve") if year == 2024 else (f"heldout_{year}_M2.json", "curve_descriptive_only")
    doc = load(results, name)
    pts = [(i, r) for i, r in enumerate(doc[curve_path]) if r["auto_accepted"] and r["wrong_link_share"] is not None]

    def share(r):
        # x is the share of all pairs auto-accepted: it depends on t_high alone, unlike "coverage", which also counts
        # pairs dismissed below whatever t_low the curve was computed with.
        return r["auto_accepted"] / (r["auto_accepted"] + r["needs_review"] + r["no_action"])
    ops = protocol["operating_points"]
    y_max = max(o["alpha"] for o in ops) * 4  # the axis shows the part that matters; rows above it run off the top

    def py(v):
        return PLOT_Y + PLOT - min(v, y_max) / y_max * PLOT

    body = []
    axes(body, [(i / 4, pct(i / 4)) for i in range(5)], [(i / 4, pct(y_max * i / 4)) for i in range(5)],
         "share of all pairs auto-accepted", "wrong-link share among auto-accepted")
    slots = []
    for o in ops:
        body.append(line(PLOT_X, py(o["alpha"]), PLOT_X + PLOT, py(o["alpha"]), INK2, 1, "5 4"))
        slots.append([py(o["alpha"]), f"alpha {o['alpha']}"])
    for y, label in spread_labels(slots):
        body.append(text(PLOT_X + PLOT + 10, y + 4, label, 12, INK2))
    coords = [(PLOT_X + share(r) * PLOT, PLOT_Y + PLOT - r["wrong_link_share"] / y_max * PLOT)
              for _, r in sorted(pts, key=lambda p: p[1]["t_high"])]
    clip = f"clip{year}"
    body.append(f'<clipPath id="{clip}"><rect x="{PLOT_X}" y="{PLOT_Y}" width="{PLOT}" height="{PLOT}"/></clipPath>')
    body.append(f'<polyline clip-path="url(#{clip})" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in coords)}" '
                f'fill="none" stroke="{BLUE}" stroke-width="{LINE_W}"/>')
    rows = [{"series": "curve", "t_high": r["t_high"], "auto_accepted_share": share(r), "wrong_link_share": r["wrong_link_share"],
             "auto_accepted": r["auto_accepted"], "source": f"{name}:{curve_path}[{i}]"} for i, r in pts]
    for o in ops:
        i, r = min(pts, key=lambda p: abs(p[1]["t_high"] - o["t_high"]))
        x, y = PLOT_X + share(r) * PLOT, py(r["wrong_link_share"])
        body.append(dot(x, y, BLUE, hollow=True))
        # Right of and below the point: the curve rises steeply to the right above it, and the left edge clips.
        body.append(text(x + 10, y + 16, f"{o['name']}: t_high {o['t_high']:.3f}", 12, INK, "start"))
        rows.append({"series": f"operating point {o['name']} (nearest curve row, t_high {r['t_high']})", "t_high": r["t_high"],
                     "auto_accepted_share": share(r), "wrong_link_share": r["wrong_link_share"],
                     "auto_accepted": r["auto_accepted"], "source": f"{name}:{curve_path}[{i}]"})
    off = sum(1 for _, r in pts if r["wrong_link_share"] > y_max)
    caption = [
        f"Files: {name} ({curve_path}), protocol_2025.json (operating points, alpha). The vertical axis stops at {pct(y_max)}, "
        f"four times the larger alpha; {off} curve rows above it run off the top. Operating points sit on the curve row "
        "whose threshold is nearest the protocol's t_high, because the curve is on a coarser grid. Rows with no "
        "auto-accepted pairs are skipped. The horizontal axis is the share of all pairs auto-accepted at each t_high "
        "(auto_accepted / pairs in the row), which does not depend on the dismissal threshold." + (" This curve is descriptive only." if year != 2024 else ""),
    ]
    n = doc["meta"]["n_rows"]
    return bundle(f"Wrong links against the share auto-accepted, {year}", year, doc["meta"]["masking"], n, reports_for(n, calibration_pair_block(results, year)),
                  protocol, [("line", BLUE, "Wrong-link share against share auto-accepted"), ("hollow", BLUE, "Protocol operating point"),
                             ("dash", INK2, "alpha")], "".join(body), PLOT + 48, caption, rows,
                  ["series", "t_high", "auto_accepted_share", "wrong_link_share", "auto_accepted", "source"],
                  f"Wrong-link share against the share auto-accepted as the auto-accept threshold moves, {year}, with the protocol's operating points.")


# ---- label audit (figure 6) --------------------------------------------------------------------------
def fig_label_audit(results, protocol):
    name = "label_audit_2024_M2.json"
    doc = load(results, name)
    ag, rs, hs, meta = doc["agreement"], doc["random_sample"], doc["high_score_set"], doc["meta"]
    items = [
        ("Raters agreeing", f"{ag['agreed']} of {ag['n']} pairs ({pct(ag['share'])})", "agreement", ["agreed", "n", "share"]),
        ("Cohen's kappa", f"{ag['cohens_kappa']:.3f}", "agreement", ["cohens_kappa"]),
        ("Random sample: really corrections", f"{rs['really_corrections']} of {rs['n']} ({pct(rs['share'])}); one-sided 95% "
         f"upper bound {pct(rs['upper_95_one_sided'])}", "random_sample", ["really_corrections", "n", "share", "upper_95_one_sided"]),
        ("High-score set: really corrections", f"{hs['really_corrections']} of {hs['n']}", "high_score_set", ["really_corrections", "n"]),
    ]
    body = [line(MARGIN, HEADER_H, WIDTH - MARGIN, HEADER_H)]
    for i, (label, value, _, _) in enumerate(items):
        y = HEADER_H + 26 + 40 * i
        body += [text(MARGIN, y, label, 13, INK2), text(MARGIN + 290, y, value, 13, INK, weight="600"),
                 line(MARGIN, y + 14, WIDTH - MARGIN, y + 14)]
    caption = [f"File: {name}. Two blind raters ({'AI models' if meta.get('raters_are_ai_models') else 'people'}); a third reader "
               "settled disagreements. The random sample is of presumed negatives. The high-score set was picked because the "
               "fitted score was at least 0.95 while labelled negative, so it is not a random sample."]
    sub = (f"{meta['year']} · masking {meta['masking']} · n = {ag['n']} audited pairs ({rs['n']} random, {hs['n']} high-score) · "
           "upper bound is one-sided 95% Clopper-Pearson")
    status, title = status_line(meta["year"], protocol), f"Label audit, {meta['year']}"
    rows = [{"quantity": label, "field": f, "value": doc[key][f], "source": f"{name}:{key}"} for label, _, key, fields in items for f in fields]
    return {"svg": frame(title, sub, status, [], "".join(body), 40 * len(items) + 30, caption),
            "md": md_doc(title, sub, status, caption, ["quantity", "field", "value", "source"], rows),
            "caption": "Blind relabelling check: rater agreement, kappa, the random-sample share with its upper bound, the high-score set.",
            "files": [name]}


# ---- driver ------------------------------------------------------------------------------------------
def figure_plan(results: Path, protocol):
    plan = []
    for year in (2024, 2025):
        plan += [
            (f"systems_{year}", lambda y=year: fig_systems(results, y, protocol)),
            (f"reliability_{year}", lambda y=year: fig_reliability(results, y, protocol)),
            (f"risk_coverage_{year}", lambda y=year: fig_risk_coverage(results, y, protocol)),
            (f"prompt_v1_v2_{year}", lambda y=year: fig_versions(
                results, y, protocol, f"classify_{y}_M2_{MODEL}_v1.json", f"classify_{y}_M2_{MODEL}_v2-unannounced.json",
                ("Prompt v1", "Prompt v2-unannounced"), f"Prompt v1 against v2, {y}",
                f"Deployed pipeline precision, recall and false-link rate, prompt v1 against v2-unannounced, {y}.")),
        ]
    plan.append(("masking_m1_m2_2024", lambda: fig_versions(
        results, 2024, protocol, f"classify_2024_M2_{MODEL}_v1.json", f"classify_2024_M1_{MODEL}_v1.json",
        ("Masking M2", "Masking M1"), "Masking M2 against M1, 2024",
        "Deployed pipeline precision, recall and false-link rate, masking M2 against M1, 2024.")))
    plan.append(("label_audit_2024", lambda: fig_label_audit(results, protocol)))
    return plan


def generate(results: Path, out: Path) -> dict:
    results, out = Path(results), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    protocol_path = results.parent / "protocol_2025.json"
    protocol = json.loads(protocol_path.read_text()) if protocol_path.is_file() else None
    made, skipped = [], []
    for stem, build in figure_plan(results, protocol):
        try:
            fig = build()
        except Missing as gone:
            skipped.append((stem, str(gone)))
            continue
        (out / f"{stem}.svg").write_text(fig["svg"])
        (out / f"{stem}.md").write_text(fig["md"])
        made.append((stem, fig))
    lines = ["# Report figures", "",
             "Generated by `python -m integrity.bench.figures` from committed result files. Do not edit by hand.", "",
             "## Figures", ""]
    lines += [f"- [{stem}]({stem}.svg) ([values]({stem}.md)): {fig['caption']} Files: {', '.join(fig['files'])}." for stem, fig in made]
    lines += ["", "## Skipped", ""]
    lines += [f"- {stem}: needs {gone}, which is not committed yet" for stem, gone in skipped] or ["- none"]
    (out / "index.md").write_text("\n".join(lines) + "\n")
    return {"made": [s for s, _ in made], "skipped": skipped}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Draw the Record Integrity report figures from committed result files.")
    parser.add_argument("--results", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    done = generate(args.results, args.out)
    print(f"wrote {len(done['made'])} figures; skipped {len(done['skipped'])}: " + ", ".join(s for s, _ in done["skipped"]))


if __name__ == "__main__":
    main()
