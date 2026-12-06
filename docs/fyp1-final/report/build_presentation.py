#!/usr/bin/env python3
"""Build the FYP-1 Final Evaluation Presentation Deck for Halite (F26-131).

Generates: docs/fyp1-final/FYP1-FinalPresentation-F26-131-Halite.pptx
Format:    16:9 widescreen (13.333" x 7.5"), 12 slides (~6:30 min uninterrupted pitch + Live Demo)
Alignment: FAST-NUCES BS FYP Handbook (3rd Ed., Aug 2026) Forms 4, 5, 10, 13
           and FYP Committee GCR announcement (6 required presentation sections).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable, Sequence

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
REPO_ROOT = Path(__file__).resolve().parents[3]
ASSETS_DIR = REPO_ROOT / "docs" / "fyp1-final" / "report" / "assets"
OUTPUT_PPTX = REPO_ROOT / "docs" / "fyp1-final" / "FYP1-FinalPresentation-F26-131-Halite.pptx"

LOGO_HALITE = REPO_ROOT / "docs" / "halite_logo_nobg.png"
LOGO_FAST = REPO_ROOT / "docs" / "fyp1-final" / "latex" / "ThesisFigs" / "FASTLogo.jpg"
FIG_POSTER = ASSETS_DIR / "fig_fyp_poster.png"
FIG_ARCH = ASSETS_DIR / "fig_system_architecture.png"
FIG_CICD = ASSETS_DIR / "fig_cicd_pipeline.png"
FIG_V1 = ASSETS_DIR / "fig_v1_suite_b_2025.png"
FIG_V2_SYS = ASSETS_DIR / "fig_v2_systems_2025.png"
FIG_V2_REL = ASSETS_DIR / "fig_v2_reliability_2025.png"
FIG_V3_P1 = ASSETS_DIR / "fig_v3_frozen_2025_p1.png"
FIG_V3_P2 = ASSETS_DIR / "fig_v3_frozen_2025_p2.png"

# ---------------------------------------------------------------------------
# Brand Palette (matched to Halite Poster & Volcanic Emblem)
# ---------------------------------------------------------------------------
C_OBSIDIAN = RGBColor(0x11, 0x18, 0x27)   # Dark hero background / primary ink
C_CHARCOAL = RGBColor(0x1F, 0x29, 0x37)   # Dark card surface
C_NAVY = RGBColor(0x1B, 0x36, 0x5D)       # Academic navy (table headers / report charts)
C_ORANGE = RGBColor(0xE6, 0x5C, 0x00)     # Primary Halite volcanic orange accent
C_ORANGE_SOFT = RGBColor(0xFF, 0xF3, 0xEB)
C_ORANGE_DARK = RGBColor(0xB8, 0x47, 0x00)
C_BG_LIGHT = RGBColor(0xF8, 0xFA, 0xFC)   # Crisp light slide canvas
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_BORDER = RGBColor(0xE2, 0xE8, 0xF0)
C_BORDER_DARK = RGBColor(0x33, 0x41, 0x55)
C_SLATE = RGBColor(0x47, 0x55, 0x69)      # Secondary body text
C_MUTED = RGBColor(0x64, 0x74, 0x8B)      # Captions / footers
C_GREEN = RGBColor(0x15, 0x80, 0x3D)      # Verified / Done badge
C_GREEN_BG = RGBColor(0xEC, 0xFD, 0xF5)
C_AMBER = RGBColor(0xB4, 0x53, 0x09)      # Partial / Carry-forward badge
C_AMBER_BG = RGBColor(0xFF, 0xFB, 0xEB)
C_BLUE_SOFT = RGBColor(0xEF, 0xF6, 0xFF)
C_BLUE_INK = RGBColor(0x1D, 0x4E, 0xD8)
C_ROW_ALT = RGBColor(0xF1, 0xF5, 0xF9)

FONT_HEAD = "Arial"
FONT_BODY = "Calibri"
FONT_MONO = "Consolas"

SLIDE_W = 13.333
SLIDE_H = 7.5
TOTAL_SLIDES = 12


# ---------------------------------------------------------------------------
# Low-level XML & Layout Helpers
# ---------------------------------------------------------------------------
def set_slide_bg(slide, color: RGBColor) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def set_cell_border(cell, color_hex: str = "CBD5E1", width_emu: int = 6350) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for edge in ("lnL", "lnR", "lnT", "lnB"):
        for existing in tcPr.findall(qn(f"a:{edge}")):
            tcPr.remove(existing)
        ln = OxmlElement(f"a:{edge}")
        ln.set("w", str(width_emu))
        ln.set("cap", "flat")
        ln.set("cmpd", "sng")
        ln.set("algn", "ctr")
        solidFill = OxmlElement("a:solidFill")
        srgbClr = OxmlElement("a:srgbClr")
        srgbClr.set("val", color_hex)
        solidFill.append(srgbClr)
        ln.append(solidFill)
        tcPr.append(ln)


def set_cell_margins(cell, left: float = 0.06, right: float = 0.06, top: float = 0.035, bottom: float = 0.035) -> None:
    cell.margin_left = Inches(left)
    cell.margin_right = Inches(right)
    cell.margin_top = Inches(top)
    cell.margin_bottom = Inches(bottom)


def add_rect(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    fill_color: RGBColor | None = C_WHITE,
    border_color: RGBColor | None = C_BORDER,
    border_pt: float = 0.75,
    rounded: bool = False,
    radius: float = 0.04,
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, Inches(left), Inches(top), Inches(width), Inches(height))
    if rounded and shape.adjustments:
        shape.adjustments[0] = radius
    if fill_color is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill_color
    if border_color is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = border_color
        shape.line.width = Pt(border_pt)
    shape.shadow.inherit = False
    return shape


def add_textbox(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str = "",
    font_name: str = FONT_BODY,
    font_size: float = 12,
    bold: bool = False,
    italic: bool = False,
    color: RGBColor = C_OBSIDIAN,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
    line_spacing: float = 1.15,
):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.03)
    tf.margin_right = Inches(0.03)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    if text:
        p = tf.paragraphs[0]
        p.alignment = align
        p.line_spacing = line_spacing
        run = p.add_run()
        run.text = text
        run.font.name = font_name
        run.font.size = Pt(font_size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color
    return tb


def add_bullets(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    items: Sequence[tuple[str, str]],
    font_size: float = 11.5,
    space_after: float = 5.0,
    text_color: RGBColor = C_SLATE,
    lead_color: RGBColor = C_OBSIDIAN,
    bullet_char: str = "• ",
    line_spacing: float = 1.12,
):
    """Render clean bold-lead bullet points inside a single text box."""
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.03)
    tf.margin_right = Inches(0.03)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for idx, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = line_spacing

        r_b = p.add_run()
        r_b.text = bullet_char
        r_b.font.name = FONT_BODY
        r_b.font.size = Pt(font_size)
        r_b.font.bold = True
        r_b.font.color.rgb = C_ORANGE

        if lead:
            r_l = p.add_run()
            r_l.text = lead + (" " if body else "")
            r_l.font.name = FONT_BODY
            r_l.font.size = Pt(font_size)
            r_l.font.bold = True
            r_l.font.color.rgb = lead_color

        if body:
            r_t = p.add_run()
            r_t.text = body
            r_t.font.name = FONT_BODY
            r_t.font.size = Pt(font_size)
            r_t.font.color.rgb = text_color
    return tb


def add_picture_fit(
    slide,
    img_path: Path,
    box_left: float,
    box_top: float,
    box_width: float,
    box_height: float,
    pad: float = 0.0,
    center_h: bool = True,
    center_v: bool = True,
):
    """Embed an image cleanly inside a bounding box with exact aspect ratio preserved."""
    assert img_path.exists(), f"Missing asset: {img_path}"
    with Image.open(img_path) as im:
        iw, ih = im.size
    ar = iw / ih
    avail_w = box_width - 2 * pad
    avail_h = box_height - 2 * pad
    if avail_w / avail_h > ar:
        h = avail_h
        w = h * ar
    else:
        w = avail_w
        h = w / ar
    x = box_left + pad + ((avail_w - w) / 2 if center_h else 0.0)
    y = box_top + pad + ((avail_h - h) / 2 if center_v else 0.0)
    return slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def add_pill(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str,
    bg_color: RGBColor,
    text_color: RGBColor,
    font_size: float = 9.5,
    bold: bool = True,
):
    sh = add_rect(slide, left, top, width, height, fill_color=bg_color, border_color=None, rounded=True, radius=0.35)
    tf = sh.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.01)
    tf.margin_bottom = Inches(0.01)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    r.font.name = FONT_HEAD
    r.font.size = Pt(font_size)
    r.font.bold = bold
    r.font.color.rgb = text_color
    return sh


def add_kpi_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    value: str,
    label: str,
    sub: str = "",
    accent: RGBColor = C_ORANGE,
    value_size: float = 21.0,
):
    add_rect(slide, left, top, width, height, fill_color=C_WHITE, border_color=C_BORDER, border_pt=0.75, rounded=True, radius=0.06)
    add_rect(slide, left, top, width, 0.06, fill_color=accent, border_color=None)
    add_textbox(
        slide,
        left + 0.10,
        top + 0.10,
        width - 0.20,
        0.40,
        value,
        font_name=FONT_HEAD,
        font_size=value_size,
        bold=True,
        color=accent,
    )
    add_textbox(
        slide,
        left + 0.10,
        top + 0.48,
        width - 0.20,
        0.26,
        label,
        font_name=FONT_HEAD,
        font_size=9.5,
        bold=True,
        color=C_OBSIDIAN,
    )
    if sub:
        add_textbox(
            slide,
            left + 0.10,
            top + 0.72,
            width - 0.20,
            max(0.24, height - 0.76),
            sub,
            font_name=FONT_BODY,
            font_size=8.8,
            color=C_MUTED,
            line_spacing=1.08,
        )


def add_accent_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    title: str,
    body_items: Sequence[tuple[str, str]] | None = None,
    body_text: str | None = None,
    accent: RGBColor = C_ORANGE,
    fill: RGBColor = C_WHITE,
    title_size: float = 11.5,
    body_size: float = 10.5,
    space_after: float = 3.5,
):
    add_rect(slide, left, top, width, height, fill_color=fill, border_color=C_BORDER, border_pt=0.75, rounded=True, radius=0.04)
    add_rect(slide, left, top + 0.06, 0.06, height - 0.12, fill_color=accent, border_color=None)
    add_textbox(
        slide,
        left + 0.16,
        top + 0.08,
        width - 0.24,
        0.28,
        title,
        font_name=FONT_HEAD,
        font_size=title_size,
        bold=True,
        color=C_OBSIDIAN,
    )
    if body_items:
        add_bullets(
            slide,
            left + 0.16,
            top + 0.36,
            width - 0.24,
            height - 0.42,
            body_items,
            font_size=body_size,
            space_after=space_after,
            line_spacing=1.10,
        )
    elif body_text:
        add_textbox(
            slide,
            left + 0.16,
            top + 0.36,
            width - 0.24,
            height - 0.42,
            body_text,
            font_name=FONT_BODY,
            font_size=body_size,
            color=C_SLATE,
            line_spacing=1.14,
        )


def add_chrome(
    slide,
    slide_num: int,
    section_tag: str,
    title: str,
    subtitle: str,
    speaker_badge: str,
) -> None:
    """Apply consistent executive Halite header + footer chrome to light content slides."""
    set_slide_bg(slide, C_BG_LIGHT)
    # Top volcanic orange accent bar
    add_rect(slide, 0.0, 0.0, SLIDE_W, 0.07, fill_color=C_ORANGE, border_color=None)
    # Header bar background
    add_rect(slide, 0.0, 0.07, SLIDE_W, 0.96, fill_color=C_WHITE, border_color=None)
    add_rect(slide, 0.0, 1.03, SLIDE_W, 0.015, fill_color=C_BORDER, border_color=None)

    # Small Halite mark on top-left
    add_picture_fit(slide, LOGO_HALITE, 0.36, 0.17, 0.56, 0.68)

    # Section tag & Title
    add_textbox(
        slide,
        1.00,
        0.13,
        8.6,
        0.22,
        section_tag.upper(),
        font_name=FONT_HEAD,
        font_size=8.5,
        bold=True,
        color=C_ORANGE,
    )
    add_textbox(
        slide,
        1.00,
        0.33,
        9.4,
        0.38,
        title,
        font_name=FONT_HEAD,
        font_size=20.0,
        bold=True,
        color=C_OBSIDIAN,
    )
    add_textbox(
        slide,
        1.00,
        0.70,
        9.6,
        0.26,
        subtitle,
        font_name=FONT_BODY,
        font_size=10.5,
        color=C_SLATE,
    )

    # Right speaker/rubric pill
    add_pill(slide, 10.62, 0.34, 2.35, 0.34, speaker_badge, C_ORANGE_SOFT, C_ORANGE_DARK, font_size=9.0)

    # Footer separator and metadata
    add_rect(slide, 0.40, 7.08, SLIDE_W - 0.80, 0.012, fill_color=C_BORDER, border_color=None)
    add_textbox(
        slide,
        0.40,
        7.13,
        9.5,
        0.28,
        "Halite (F26-131)  |  FAST-NUCES Islamabad BS CS  |  FYP-1 Final Evaluation (Dec 2026)",
        font_name=FONT_BODY,
        font_size=8.5,
        color=C_MUTED,
    )
    add_textbox(
        slide,
        11.60,
        7.13,
        1.33,
        0.28,
        f"{slide_num:02d} / {TOTAL_SLIDES:02d}",
        font_name=FONT_HEAD,
        font_size=9.0,
        bold=True,
        color=C_NAVY,
        align=PP_ALIGN.RIGHT,
    )


def set_notes(slide, notes_text: str) -> None:
    notes_slide = slide.notes_slide
    tf = notes_slide.notes_text_frame
    tf.text = notes_text.strip()


def style_table(
    table,
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    col_widths: Sequence[float],
    header_font_size: float = 9.0,
    body_font_size: float = 8.4,
    status_col: int | None = None,
    bold_cols: Iterable[int] = (0,),
) -> None:
    bold_set = set(bold_cols)
    for c_idx, w in enumerate(col_widths):
        table.columns[c_idx].width = Inches(w)

    # Header row
    for c_idx, text in enumerate(headers):
        cell = table.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        set_cell_margins(cell, 0.06, 0.06, 0.04, 0.04)
        set_cell_border(cell, "1B365D", 6350)
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run()
        r.text = text
        r.font.name = FONT_HEAD
        r.font.size = Pt(header_font_size)
        r.font.bold = True
        r.font.color.rgb = C_WHITE

    # Data rows
    for r_idx, row_vals in enumerate(rows, start=1):
        bg = C_WHITE if r_idx % 2 == 1 else C_ROW_ALT
        for c_idx, val in enumerate(row_vals):
            cell = table.cell(r_idx, c_idx)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            set_cell_margins(cell, 0.06, 0.06, 0.03, 0.03)
            set_cell_border(cell, "CBD5E1", 6350)

            cell_bg = bg
            text_color = C_OBSIDIAN if c_idx in bold_set else C_SLATE
            is_bold = c_idx in bold_set

            if status_col is not None and c_idx == status_col:
                up = val.upper()
                if "DONE" in up:
                    cell_bg = C_GREEN_BG
                    text_color = C_GREEN
                    is_bold = True
                elif "PART" in up or "OPEN" in up or "CARRY" in up:
                    cell_bg = C_AMBER_BG
                    text_color = C_AMBER
                    is_bold = True

            cell.fill.solid()
            cell.fill.fore_color.rgb = cell_bg
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            p.line_spacing = 1.06
            r = p.add_run()
            r.text = val
            r.font.name = FONT_BODY
            r.font.size = Pt(body_font_size)
            r.font.bold = is_bold
            r.font.color.rgb = text_color


# ---------------------------------------------------------------------------
# Slide Builders (1 to 12)
# ---------------------------------------------------------------------------
def build_slide_01_cover(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, C_OBSIDIAN)

    # Volcanic orange top stripe & subtle right architectural accent band
    add_rect(slide, 0.0, 0.0, SLIDE_W, 0.12, fill_color=C_ORANGE, border_color=None)
    add_rect(slide, 8.85, 0.12, 4.483, 7.38, fill_color=C_CHARCOAL, border_color=None)
    add_rect(slide, 8.85, 0.12, 0.05, 7.38, fill_color=C_ORANGE, border_color=None)

    # Top metadata badge
    add_pill(slide, 0.65, 0.58, 3.35, 0.36, "FYP-1 FINAL EVALUATION  |  F26-131", C_ORANGE, C_WHITE, font_size=10.0)

    # Title & Subtitle
    add_textbox(
        slide,
        0.65,
        1.15,
        7.85,
        0.95,
        "HALITE",
        font_name=FONT_HEAD,
        font_size=50.0,
        bold=True,
        color=C_WHITE,
    )
    add_textbox(
        slide,
        0.65,
        2.08,
        7.85,
        1.15,
        "AI-Powered Maintenance Diagnostics &\nAsset Intelligence Platform",
        font_name=FONT_HEAD,
        font_size=24.0,
        bold=True,
        color=RGBColor(0xFF, 0xB3, 0x80),
        line_spacing=1.18,
    )
    add_textbox(
        slide,
        0.65,
        3.25,
        7.75,
        0.68,
        "Graph-Grounded Diagnostics, Calibrated Record Integrity & Uncertainty-Aware\nTroubleshooting over FAA Service Difficulty Reports (SDR)",
        font_name=FONT_BODY,
        font_size=13.5,
        color=RGBColor(0xCB, 0xD5, 0xE1),
        line_spacing=1.22,
    )

    # Divider line
    add_rect(slide, 0.65, 4.10, 7.50, 0.025, fill_color=C_BORDER_DARK, border_color=None)

    # Team Cards (3 members in a neat row on left dark panel)
    members = [
        ("Muhammad Umar", "23I-0782", "V1: Retrieval & Ranking"),
        ("Shahmeer Atif", "23I-0711", "V2: Record Integrity & Shell"),
        ("Muhammad Usman Al Haq", "23I-0585", "V3: Investigations & CI/CD"),
    ]
    for i, (name, roll, role) in enumerate(members):
        x = 0.65 + i * 2.60
        add_rect(slide, x, 4.32, 2.45, 1.18, fill_color=C_CHARCOAL, border_color=C_BORDER_DARK, border_pt=0.8, rounded=True, radius=0.07)
        add_rect(slide, x, 4.32, 2.45, 0.05, fill_color=C_ORANGE, border_color=None)
        add_textbox(slide, x + 0.12, 4.44, 2.22, 0.34, name, font_name=FONT_HEAD, font_size=10.5, bold=True, color=C_WHITE)
        add_textbox(slide, x + 0.12, 4.78, 2.22, 0.24, roll, font_name=FONT_MONO, font_size=10.0, bold=True, color=RGBColor(0xFF, 0x9F, 0x5A))
        add_textbox(slide, x + 0.12, 5.04, 2.22, 0.38, role, font_name=FONT_BODY, font_size=9.5, color=RGBColor(0xCB, 0xD5, 0xE1))

    # Supervisor + Live Deployment footer strip
    add_textbox(
        slide,
        0.65,
        5.72,
        7.80,
        0.34,
        "Supervisor: Syed Muhammad Saad Salman   |   FAST School of Computing, NUCES Islamabad",
        font_name=FONT_HEAD,
        font_size=11.0,
        bold=True,
        color=C_WHITE,
    )
    add_textbox(
        slide,
        0.65,
        6.10,
        7.80,
        0.58,
        "Live App: https://halite-mu.vercel.app   |   Staging API: https://dev1.corp.curatech.pk/halite-api\nBS Computer Science (Session 2023–2027)   |   December 2026   |   Baseline Commit: e02fb26",
        font_name=FONT_MONO,
        font_size=9.5,
        color=RGBColor(0x94, 0xA3, 0xB8),
        line_spacing=1.30,
    )

    # Right hero panel: Halite emblem + FAST-NUCES seal + quick 3-stat proof strip
    add_picture_fit(slide, LOGO_HALITE, 9.65, 0.72, 2.85, 2.45)

    # FAST Logo cleanly mounted on a crisp white circular-style rounded plaque
    add_rect(slide, 10.37, 3.45, 1.42, 1.42, fill_color=C_WHITE, border_color=C_ORANGE, border_pt=1.5, rounded=True, radius=0.14)
    add_picture_fit(slide, LOGO_FAST, 10.45, 3.53, 1.26, 1.26)

    # 3 crisp hero summary tiles on right column
    hero_stats = [
        ("8 / 9 Modules", "5 full (M01–M05) + 3 vertical slices"),
        ("1,043 Pytest + 359 Vitest", "81.72% backend cov  |  323 commits"),
        ("2,079 Live FAA Records", "Neo4j Aura + PostgreSQL + Local Ollama"),
    ]
    for idx, (head, desc) in enumerate(hero_stats):
        y = 5.12 + idx * 0.68
        add_rect(slide, 9.20, y, 3.75, 0.56, fill_color=C_OBSIDIAN, border_color=C_BORDER_DARK, border_pt=0.75, rounded=True, radius=0.10)
        add_rect(slide, 9.20, y + 0.08, 0.06, 0.40, fill_color=C_ORANGE, border_color=None)
        add_textbox(slide, 9.38, y + 0.05, 3.45, 0.25, head, font_name=FONT_HEAD, font_size=10.5, bold=True, color=C_WHITE)
        add_textbox(slide, 9.38, y + 0.28, 3.45, 0.22, desc, font_name=FONT_BODY, font_size=8.8, color=RGBColor(0x94, 0xA3, 0xB8))

    set_notes(
        slide,
        """[TIME: 0:00 - 0:20 | SPEAKER: Usman]
Good morning/afternoon panel. We are team F26-131 presenting Halite — an AI-Powered Maintenance Diagnostics and Asset Intelligence Platform built over real FAA Service Difficulty Reports (SDR).
I am Muhammad Usman Al Haq (V3 Investigations & CI/CD), joined by Shahmeer Atif (V2 Record Integrity & Shell) and Muhammad Umar (V1 Retrieval & Ranking), supervised by Syed Muhammad Saad Salman.
Over the next 6 minutes we will walk through our submitted project poster, Mid-I feedback and actions, our iteration plan, Iteration 2 results across all three verticals, official Forms 10 and 13, and then transition directly into our live end-to-end demonstration.""",
    )


def build_slide_02_poster(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide,
        2,
        "1. Project Poster  |  Form 4 Criterion 9 (10 pts)",
        "Halite FYP-1 Project Poster Overview",
        "Official F26-131 submission poster (docs/FYPPoster-F26-131-Halite.pdf) summarizing problem, architecture, and live metrics",
        "Speaker: Usman (0:35)",
    )

    # Left: Framed Poster Preview
    add_rect(slide, 0.45, 1.20, 4.00, 5.72, fill_color=C_WHITE, border_color=C_BORDER, border_pt=1.2, rounded=True, radius=0.02)
    add_picture_fit(slide, FIG_POSTER, 0.52, 1.26, 3.86, 5.60)

    # Right: 4 structured highlight cards matching poster narrative
    cards = [
        (
            "Problem Statement & Motivation (Complex Computing Problem)",
            [
                ("Noisy, Superseded Logs:", "Technicians face thousands of historical FAA SDR maintenance records where superseded entries remain active and contradict later fixes."),
                ("Hallucination Risk:", "Off-the-shelf LLMs overconfident on sparse symptoms fabricate citations or recommend wrong parts instead of asking clarifying questions."),
            ],
            C_ORANGE,
        ),
        (
            "Dual-Store, Three-Vertical Solution Architecture",
            [
                ("V1 Retrieval & Ranking (Umar):", "Leakage-free Hybrid RRF (BM25 + FastEmbed ONNX BGE-small) + Neo4j graph ranking with sub-300 ms p95 latency."),
                ("V2 Record Integrity (Shahmeer):", "Deterministic supersede rules + L2 logistic calibration + RBAC human review queue replacing noisy raw LLM classification."),
                ("V3 Investigation Sessions (Usman):", "Bayesian Answer/Ask/Abstain gate + Expected Information Gain (EIG) + UTF-16 source-word grounding over local Ollama LLMs."),
            ],
            C_NAVY,
        ),
        (
            "Delivered FYP-1 Scope & Empirical Rigor",
            [
                ("8 of 9 Modules Delivered:", "5 full modules (M01–M05) + 3 vertical slices (M06/M08/M09); 27 Met + 4 Partial across 35 FRs (>60% gate exceeded)."),
                ("Strict Temporal Hygiene:", "3-year FAA split (2023 fit / 2024 tune / 2025 locked test) with CI-enforced zero-leakage tests and live staging parity."),
            ],
            C_GREEN,
        ),
        (
            "Industry Impact & UN SDG 9 Alignment",
            [
                ("SDG 9 (Industry, Innovation & Infrastructure):", "Resilient, auditable industrial maintenance intelligence running on local open-weight models with zero SaaS data egress."),
            ],
            C_ORANGE_DARK,
        ),
    ]

    y_cursor = 1.20
    heights = [1.34, 1.72, 1.32, 0.98]
    for (title, items, accent), h in zip(cards, heights):
        add_accent_card(
            slide,
            4.70,
            y_cursor,
            8.18,
            h,
            title,
            body_items=items,
            accent=accent,
            title_size=11.0,
            body_size=10.0,
            space_after=3.0,
        )
        y_cursor += h + 0.12

    set_notes(
        slide,
        """[TIME: 0:20 - 0:55 | SPEAKER: Usman]
Here is our submitted FYP-1 project poster (F26-131).
Halite addresses a classic Complex Computing Problem in aviation maintenance: technicians searching historical FAA Service Difficulty Reports encounter noisy, superseded records and overconfident LLMs that fabricate citations instead of asking clarifying questions.
Our solution separates concerns across a Neo4j asset/event knowledge graph and a PostgreSQL operational database, engineered across three independent end-to-end verticals: V1 Hybrid Retrieval, V2 Calibrated Record Integrity, and V3 Uncertainty-Aware Investigation Sessions.
We have delivered 8 of 9 proposal modules (well above the 60% FYP-1 scope gate) aligned to UN SDG 9 for resilient industrial infrastructure.""",
    )


def build_slide_03_feedback(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide,
        3,
        "2. Mid Evaluation Feedback & Actions Taken  |  Form 4 Criterion 3 (10 pts)",
        "Feedback Traceability & Post-Mid-I Engineering Actions",
        "Official panel baseline (MID-001) combined with our proactive Mid-I → Final audit remediation (CHG-001..006 & INT-001..007)",
        "Speaker: Usman (0:45)",
    )

    # Top Banner: Official Panel Status (MID-001)
    add_rect(slide, 0.45, 1.18, 12.43, 0.86, fill_color=C_GREEN_BG, border_color=C_GREEN, border_pt=1.0, rounded=True, radius=0.06)
    add_pill(slide, 0.62, 1.36, 1.45, 0.34, "MID-001  DONE", C_GREEN, C_WHITE, font_size=9.5)
    add_textbox(
        slide,
        2.22,
        1.25,
        10.50,
        0.72,
        "Official Proposal & Mid-I Panel Baseline:\n• Proposal Defense (Sep 14, 2026): Approved 24.83 / 30 with 0 panel change requests.\n• Mid-I Evaluation (Oct 2026): Confirmed 0 written panel feedback issued — team self-audited risks & closed 14 actions.",
        font_name=FONT_BODY,
        font_size=10.2,
        color=C_OBSIDIAN,
        line_spacing=1.14,
    )

    # Left Column: Design Evolution (CHG-001..006)
    add_accent_card(
        slide,
        0.45,
        2.18,
        6.10,
        4.74,
        "Architecture & Methodology Evolution (CHG-001 to CHG-006 — All Done)",
        body_items=[
            ("CHG-001 Vertical Ownership:", "Reorganized horizontal layers into 3 end-to-end verticals (V1 Umar, V2 Shahmeer, V3 Usman) with isolated ports, routes, pages & tests."),
            ("CHG-002 / 005 Temporal Split:", "Expanded evaluation from 2,079 staging records to 3-year FAA SubmissionDate split (2023 fit / 2024 tune / 2025 held-out test; 981 pairs)."),
            ("CHG-003 Honest Integrity Bench:", "Retired circular Mid-I F1 0.762 benchmark; introduced citation-masked M2 benchmark + L2 logistic calibration cutting ECE 33.5% → 4.6%."),
            ("CHG-004 Uncertainty & EIG:", "Replaced ad-hoc diagnostics with softmax+Other posteriors, Answer/Ask/Abstain gate (0.80 / 0.50 bits), and Expected Information Gain questions."),
            ("CHG-006 Scope Prioritization:", "Delivered Must-have diagnostics/integrity/grounding first while shipping real vertical slices for Intake (M06), Insights (M08), and Admin (M09)."),
        ],
        accent=C_ORANGE,
        title_size=11.2,
        body_size=10.0,
        space_after=6.0,
    )

    # Right Column: Engineering Hardening & Dec 6 Closures (INT-001..007 & OPEN-002)
    add_accent_card(
        slide,
        6.78,
        2.18,
        6.10,
        4.74,
        "Hardening, Defect Fixes & Staging Closures (INT-001..007 & OPEN-002)",
        body_items=[
            ("INT-001 / 002 Runtime Isolation:", "Split vertical repo ports, retired synthetic fixtures, separated JSON vs prose LLM modes, added allow_degraded & 2,048-B prompt cap."),
            ("INT-003 Persistence & UX:", "PostgreSQL session snapshots, RBAC scoping, ChatGPT/Gemini studio UX, and ?view=summary payload cut 1,185 KB → 3.3 KB (360×)."),
            ("INT-005 V1 D1–D4 Defect Audit:", "Fixed UUID tail exclusion, symptom weighting, SUPERSEDES validity filtering, and graph scan caps (verified on d7982ba & 8b962f6)."),
            ("INT-006 V2 D1–D10 Defect Audit:", "Wired Rule R1 supersede links, atomic review-queue graph updates, HTTP 422 reject lock, and INTEGRITY_POLICY toggle."),
            ("INT-007 CI/CD + OPEN-002 (Dec 6):", "Enforced >=80% pytest cov (81.72% across 9 modules), completed live Aura backfill (2,079/2,079; 8,316 fields) & V2 dry-run (-81.2% review queue)."),
        ],
        accent=C_NAVY,
        title_size=11.2,
        body_size=10.0,
        space_after=6.0,
    )

    set_notes(
        slide,
        """[TIME: 0:55 - 1:40 | SPEAKER: Usman]
Addressing GCR Item 2 and Form 4 Criterion 3: our proposal was approved with 24.83 out of 30 and zero change requests, and our Mid-I clarification confirmed zero written panel feedback items (logged as MID-001).
Rather than coasting on zero formal revisions, our team ran a rigorous engineering and scientific self-audit between Mid-I and FYP-1 Final, executing 14 tracked actions.
On the left, we reorganized into three vertical owners, introduced a leakage-free 3-year FAA temporal split, retired our circular Mid-I F1 0.762 metric in favor of citation-masked M2 plus L2 calibration, and built the Answer/Ask/Abstain plus EIG decision engine.
On the right, we fixed all D1–D4 V1 defects and D1–D10 V2 defects, enforced an 80% CI coverage gate across all 9 backend modules, and closed OPEN-002 on December 6 by backfilling all 2,079 live staging records and running V2 calibrated re-triage.""",
    )


def build_slide_04_iteration_plan(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide,
        4,
        "3. Iteration Plan & Scope Progress  |  Form 4 Criterion 1 (25 pts)",
        "Four-Iteration Roadmap, Delivered Scope & Vertical Ownership",
        "8 of 9 proposal modules delivered in FYP-1 (27 Met + 4 Partial of 35 FRs) — clearly exceeding the >=60% FYP-1 gate",
        "Speaker: Shahmeer (0:40)",
    )

    # Top: 4-Stage Visual Iteration Timeline
    stages = [
        ("Proposal", "Sep 14, 2026", "Approved 24.83/30\n9-module blueprint &\n3-year FAA SDR scope", C_MUTED, C_WHITE, "DONE"),
        ("Iter 1 (Mid-I)", "Oct 18, 2026", "Commit 06bc614\nLive Neo4j + FastAPI +\nReact + CI/CD baseline", C_NAVY, C_WHITE, "DONE"),
        ("Iter 2 (FYP-1 Final)", "Dec 6, 2026", "Commit e02fb26 (CURRENT)\n8/9 modules, V1–V3 benches,\n1,043 pytest + live staging", C_ORANGE, C_ORANGE_SOFT, "CURRENT"),
        ("Iter 3–4 (FYP-2)", "Spring 2027", "M07 Academy, Suite A\n2,000-q VM run, human\nspot-checks & causal edges", C_SLATE, C_WHITE, "NEXT"),
    ]
    for idx, (stage_title, dt, desc, accent, bg, badge) in enumerate(stages):
        x = 0.45 + idx * 3.16
        w = 2.94
        add_rect(slide, x, 1.20, w, 1.88, fill_color=bg, border_color=accent, border_pt=1.5 if idx == 2 else 0.9, rounded=True, radius=0.05)
        add_rect(slide, x, 1.20, w, 0.07, fill_color=accent, border_color=None)
        add_textbox(slide, x + 0.12, 1.32, 1.80, 0.28, stage_title, font_name=FONT_HEAD, font_size=11.0, bold=True, color=C_OBSIDIAN)
        pill_bg = C_ORANGE if idx == 2 else (C_GREEN if badge == "DONE" else C_ROW_ALT)
        pill_fg = C_WHITE if idx in (0, 1, 2) else C_SLATE
        add_pill(slide, x + 1.98, 1.33, 0.84, 0.25, badge, pill_bg, pill_fg, font_size=8.0)
        add_textbox(slide, x + 0.12, 1.60, w - 0.24, 0.22, dt, font_name=FONT_MONO, font_size=8.8, bold=True, color=accent)
        add_textbox(slide, x + 0.12, 1.86, w - 0.24, 1.12, desc, font_name=FONT_BODY, font_size=9.5, color=C_SLATE, line_spacing=1.18)
        if idx < 3:
            add_textbox(slide, x + w + 0.01, 1.92, 0.20, 0.35, "→", font_name=FONT_HEAD, font_size=16.0, bold=True, color=C_ORANGE, align=PP_ALIGN.CENTER)

    # Middle: Module Coverage & FR Scoreboard Strip
    add_rect(slide, 0.45, 3.24, 12.43, 1.10, fill_color=C_WHITE, border_color=C_BORDER, border_pt=0.9, rounded=True, radius=0.05)
    add_rect(slide, 0.45, 3.24, 0.08, 1.10, fill_color=C_GREEN, border_color=None)
    add_textbox(slide, 0.65, 3.31, 4.10, 0.28, "Proposal Module Delivery: 8 / 9 Active (89%)", font_name=FONT_HEAD, font_size=11.5, bold=True, color=C_OBSIDIAN)
    add_textbox(
        slide,
        0.65,
        3.60,
        11.95,
        0.66,
        "Full (5): M01 Asset Registry & Graph   •   M02 Hybrid Diagnostics   •   M03 Investigation Sessions   •   M04 Integrity & Conflicts   •   M05 Eval Lab\nVertical Slices (3): M06 Document Intake (PDF/CSV + RBAC)   •   M08 Fleet Insights   •   M09 Auth/RBAC Admin     |     Deferred to FYP-II (1): M07 Academy\nFR Status (35 total): 27 Met (77.1%)   •   4 Partial (11.4%)   •   4 Deferred (11.4%, M07 + FYP-II telemetry)",
        font_name=FONT_BODY,
        font_size=9.6,
        color=C_SLATE,
        line_spacing=1.22,
    )

    # Bottom: 3 Vertical Ownership Cards (End-to-End Accountability)
    verticals = [
        (
            "V1: Retrieval & Ranking",
            "Muhammad Umar (23I-0782)",
            C_NAVY,
            [
                ("Code:", "backend/retrieval/, evaluation/, Graph Explorer & Eval Lab."),
                ("Iter 2:", "B5 Hybrid RRF (20.6% Top-1 / 40.4% Top-5), p95 276 ms, 30-case error audit, Aura backfill."),
            ],
        ),
        (
            "V2: Record Integrity & Shell",
            "Shahmeer Atif (23I-0711)",
            C_ORANGE,
            [
                ("Code:", "backend/integrity/, Review Queue, Intake, Assets, Design System."),
                ("Iter 2:", "M2 Rule (96.6% P), L2 ECE 4.6%, staging re-triage -81.2%, RBAC & HTTP 422 lock."),
            ],
        ),
        (
            "V3: Investigation Sessions",
            "Muhammad Usman Al Haq (23I-0585)",
            C_GREEN,
            [
                ("Code:", "backend/investigation/, sessions/diagnose APIs, Studio UX, CI/CD."),
                ("Iter 2:", "Answer/Ask/Abstain (1.27% wrong Top-3), EIG (+8.92 pp), UTF-16 spans, M4 7B & CI gate."),
            ],
        ),
    ]
    for idx, (vtitle, owner, accent, items) in enumerate(verticals):
        x = 0.45 + idx * 4.21
        w = 4.01
        add_rect(slide, x, 4.50, w, 2.42, fill_color=C_WHITE, border_color=C_BORDER, border_pt=0.9, rounded=True, radius=0.05)
        add_rect(slide, x, 4.50, w, 0.40, fill_color=accent, border_color=None)
        add_textbox(slide, x + 0.12, 4.56, w - 0.24, 0.28, vtitle, font_name=FONT_HEAD, font_size=11.0, bold=True, color=C_WHITE)
        add_textbox(slide, x + 0.12, 4.97, w - 0.24, 0.24, owner, font_name=FONT_MONO, font_size=9.2, bold=True, color=accent)
        add_bullets(slide, x + 0.12, 5.24, w - 0.24, 1.60, items, font_size=9.8, space_after=5.0, line_spacing=1.15)

    set_notes(
        slide,
        """[TIME: 1:40 - 2:20 | SPEAKER: Shahmeer]
Moving to GCR Item 3 — our Iteration Plan and scope progress.
We followed four structured iterations: Proposal approved in September, Iteration 1 at Mid-I establishing our live Neo4j/FastAPI/React/CI backbone, and today's Iteration 2 (commit e02fb26) completing all three empirical verticals and production hardening.
Against our 9 proposal modules, 8 are active today — 5 complete modules (M01 through M05) plus 3 working vertical slices (M06 Intake, M08 Insights, M09 RBAC Admin), with only M07 Academy deferred to FYP-II. Across 35 functional requirements, 27 are fully met and 4 are partial, cleanly surpassing the 60% FYP-1 requirement.
Each team member holds vertical end-to-end ownership — database, backend, UI, tests, and experiments — eliminating handoff gaps.""",
    )


def build_slide_05_architecture(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide,
        5,
        "4. Current Iteration: Architecture & Design  |  Form 4 Criterion 2 (10 pts)",
        "System Architecture & Key Design Evolution",
        "Dual-store separation, deterministic policy vs local LLM boundary, and zero-leak temporal ports",
        "Speaker: Shahmeer (0:40)",
    )

    # Left: Architecture diagram cleanly framed
    add_rect(slide, 0.45, 1.20, 8.25, 5.72, fill_color=C_WHITE, border_color=C_BORDER, border_pt=1.0, rounded=True, radius=0.04)
    add_textbox(slide, 0.62, 1.28, 7.90, 0.26, "Figure: Deployed Halite Architecture (React/Vercel → FastAPI/Docker → Neo4j Aura + PostgreSQL + Local Ollama)", font_name=FONT_HEAD, font_size=9.2, bold=True, color=C_NAVY)
    add_picture_fit(slide, FIG_ARCH, 0.55, 1.60, 8.05, 5.20)

    # Right: 3 Core Design Decisions
    pillars = [
        (
            "1. Dual-Store Persistence Boundary",
            [
                ("Neo4j Aura (Graph):", "2,079 FAA records, 300 parts, 159 systems, 13 aircraft models, SUPERSEDES edges & 8,316 coded fields."),
                ("PostgreSQL (Relational):", "RBAC users/orgs, review audit trails, immutable investigation turn snapshots & feedback."),
            ],
            C_NAVY,
        ),
        (
            "2. Deterministic Core vs Local LLM",
            [
                ("Policy Never Delegates to LLM:", "Ranking (RRF), conflict rules/calibration, and Answer/Ask/Abstain + EIG math are 100% deterministic Python."),
                ("Safe Local Runtime:", "Ollama phi4-mini / M4 7B used strictly for extraction & grounded prose; allow_degraded survives LLM outages."),
            ],
            C_ORANGE,
        ),
        (
            "3. Zero-Leakage Ports & Performance",
            [
                ("Temporal Ports:", "Strict SubmissionDate cutoff (2023/2024/2025) enforced by automated unit tests."),
                ("360× Payload Compression:", "Home fleet summary cut from 1,185 KB → 3.3 KB via ?view=summary projection."),
            ],
            C_GREEN,
        ),
    ]
    y = 1.20
    for title, items, accent in pillars:
        add_accent_card(slide, 8.92, y, 3.96, 1.80, title, body_items=items, accent=accent, title_size=10.8, body_size=9.6, space_after=4.0)
        y += 1.96

    set_notes(
        slide,
        """[TIME: 2:20 - 3:00 | SPEAKER: Shahmeer]
Before diving into each vertical's benchmark results, here is the evolved architecture powering Iteration 2.
First, we enforce a strict dual-store boundary: Neo4j Aura models asset hierarchies, maintenance history, SUPERSEDES validity edges, and coded FAA fields, while PostgreSQL owns RBAC identity, review audit logs, and immutable investigation turn snapshots.
Second, our biggest architectural principle is separating deterministic decision policy from generative prose. Ranking, supersede calibration, and Answer/Ask/Abstain math never delegate to an LLM — local Ollama models only handle structured extraction and cited prose, with deterministic degraded fallback if Ollama is offline.
Third, we compressed the Home fleet summary payload 360x from 1,185 KB down to 3.3 KB for instant UI responsiveness. I'll now hand over to Umar for Vertical 1.""",
    )


def build_slide_06_v1_retrieval(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide,
        6,
        "4. Current Iteration: Vertical 1 (Umar)  |  Retrieval & Ranking",
        "V1: Leakage-Free Hybrid RRF Retrieval & Error Analysis",
        "Evaluated on 3-year FAA SDR temporal split (2023 fit / 2024 tune n=345 / 2025 locked test n=141; 1,000 bootstrap draws)",
        "Speaker: Umar (0:50)",
    )

    # Top KPI Strip (4 compact cards)
    kpis = [
        ("20.6% / 40.4%", "B5 Hybrid RRF (2025)", "Top-1 / Top-5 (95% CI [14.2, 27.7])", C_ORANGE),
        ("276.17 ms", "Live Search p95 Latency", "p50 = 182.68 ms  (<= 500 ms target)", C_GREEN),
        ("+5.7 pp vs B0", "Beats Lexical & Graph-Only", "B0 BM25: 14.9% | B4 Graph: 5.7%", C_NAVY),
        ("56.7% (17/30)", "Symptom → Root-Cause Gap", "Dec 6 30-case held-out error audit", C_AMBER),
    ]
    for i, (val, lbl, sub, col) in enumerate(kpis):
        add_kpi_card(slide, 0.45 + i * 3.16, 1.18, 2.95, 1.06, val, lbl, sub, accent=col, value_size=19.5)

    # Bottom Left: Official Suite B 2025 Chart
    add_rect(slide, 0.45, 2.38, 8.05, 4.54, fill_color=C_WHITE, border_color=C_BORDER, border_pt=1.0, rounded=True, radius=0.04)
    add_textbox(slide, 0.62, 2.45, 7.75, 0.26, "Held-Out 2025 Suite B Part-Level Ranking (n = 141 Queries, 95% Bootstrap CIs)", font_name=FONT_HEAD, font_size=10.0, bold=True, color=C_NAVY)
    add_picture_fit(slide, FIG_V1, 0.55, 2.74, 7.85, 4.08)

    # Bottom Right: Key Findings & FYP-II Action
    add_accent_card(
        slide,
        8.68,
        2.38,
        4.20,
        2.28,
        "Why B5 Hybrid RRF Wins on 2025",
        body_items=[
            ("Fuses Lexical + Dense:", "k=60 Reciprocal Rank Fusion combines BM25 part terminology (B2) with FastEmbed ONNX bge-small-en-v1.5 (B3)."),
            ("No Overfitting:", "Parameter-free B5 (20.6%) beats fitted logistic B6 (19.1%) under 2024 → 2025 distribution shift."),
            ("Corpus Scale:", "300 Parts, 159 Systems, 13 Aircraft Models live in Neo4j Aura; D1–D4 retrieval bugs resolved."),
        ],
        accent=C_NAVY,
        title_size=10.8,
        body_size=9.5,
        space_after=4.0,
    )
    add_accent_card(
        slide,
        8.68,
        4.78,
        4.20,
        2.14,
        "Dec 6 Error Analysis → FYP-II Plan",
        body_items=[
            ("30-Case Manual Audit:", "56.7% (17/30) misses stem from symptom-text vocabulary differing from replaced root-cause part."),
            ("Honest Negative Result:", "Graph-only B4 scores 5.7% because symptom→part co-occurrence is noisy without causal edges."),
            ("FYP-II Fix:", "Add typed RESOLVED_BY causal graph edges + run 2,000-q Suite A on VM (OPEN-001)."),
        ],
        accent=C_ORANGE,
        title_size=10.8,
        body_size=9.5,
        space_after=4.0,
    )

    set_notes(
        slide,
        """[TIME: 3:00 - 3:50 | SPEAKER: Umar]
For Vertical 1 (Retrieval and Ranking), we evaluated six rankers on a leakage-free 3-year FAA temporal split: fitting on 2023, tuning on 2024 (345 queries), and holding out 2025 (141 queries) with 1,000 bootstrap draws.
Our B5 Hybrid Reciprocal Rank Fusion combining BM25 lexical matching with FastEmbed ONNX bge-small-en-v1.5 dense vectors achieves 20.6% Top-1 and 40.4% Top-5 on held-out 2025 — outperforming BM25 baseline (14.9%), Graph-only B4 (5.7%), and even fitted logistic fusion B6 (19.1%), which slightly overfit 2024.
Live staging search p95 latency is 276.17 ms, well under our 500 ms SLA.
Crucially, my December 6 manual error audit of 30 held-out failures revealed why accuracy caps near 40% Top-5: 56.7% (17 of 30) are genuine symptom-to-root-cause vocabulary shifts, directly motivating typed RESOLVED_BY causal edges in FYP-II. Back to Shahmeer for V2.""",
    )


def build_slide_07_v2_integrity(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide,
        7,
        "4. Current Iteration: Vertical 2 (Shahmeer)  |  Record Integrity & Shell",
        "V2: Citation-Masked Rules, L2 Calibration & Live Re-Triage",
        "Deterministic Rule R1 + L2 logistic calibration decisively beats local LLM classification and cuts review queue by 81.2%",
        "Speaker: Shahmeer (0:50)",
    )

    # Top KPI Strip
    kpis = [
        ("96.6% P / 91.7% R", "Deterministic Rule (M2 2025)", "1.4% false-link vs phi4-mini 20.7%", C_ORANGE),
        ("33.5% → 4.6%", "L2 Calibration ECE Drop", "Brier 0.032 | 85.2% auto-handled", C_GREEN),
        ("446 → 84 (-81.2%)", "Dec 6 Live Staging Re-Triage", "0 → 139 Rule R1 SUPERSEDES wired", C_NAVY),
        ("0 / 75 Auto-Error", "Blinded AI Label Audit (2025)", "2024 k=0.87 | 2025 k=1.00 (52 items)", C_AMBER),
    ]
    for i, (val, lbl, sub, col) in enumerate(kpis):
        add_kpi_card(slide, 0.45 + i * 3.16, 1.18, 2.95, 1.06, val, lbl, sub, accent=col, value_size=18.5)

    # Middle-Left: V2 Systems Chart
    add_rect(slide, 0.45, 2.38, 5.25, 3.30, fill_color=C_WHITE, border_color=C_BORDER, border_pt=1.0, rounded=True, radius=0.04)
    add_textbox(slide, 0.60, 2.44, 4.95, 0.24, "M2 Held-Out 2025 (n=520): Rule vs Local phi4-mini LLM", font_name=FONT_HEAD, font_size=9.5, bold=True, color=C_NAVY)
    add_picture_fit(slide, FIG_V2_SYS, 0.55, 2.70, 5.05, 2.90)

    # Middle-Center: V2 Reliability Calibration Chart
    add_rect(slide, 5.86, 2.38, 3.65, 3.30, fill_color=C_WHITE, border_color=C_BORDER, border_pt=1.0, rounded=True, radius=0.04)
    add_textbox(slide, 6.00, 2.44, 3.40, 0.24, "L2 Calibration Reliability (ECE 4.6%)", font_name=FONT_HEAD, font_size=9.5, bold=True, color=C_NAVY)
    add_picture_fit(slide, FIG_V2_REL, 5.96, 2.70, 3.45, 2.90)

    # Right: Engineering Highlights Card
    add_accent_card(
        slide,
        9.68,
        2.38,
        3.20,
        3.30,
        "V2 System Hardening (D1–D10)",
        body_items=[
            ("Retired Circular Metric:", "Replaced Mid-I F1 0.762 with citation-masked M2 benchmark."),
            ("Selective Risk Gate:", "Conformal alpha=0.03 routes uncertain pairs to human review."),
            ("Atomic Review + RBAC:", "Lead/Admin reject locks return HTTP 422 on re-mutation; full audit trail."),
            ("App Shell & Design:", "Unified Halite tokens, Intake (M06) & Fleet Insights (M08)."),
        ],
        accent=C_ORANGE,
        title_size=10.5,
        body_size=9.4,
        space_after=4.5,
    )

    # Bottom Full-Width Highlight Strip (Dec 6 Live Staging Dry-Run)
    add_rect(slide, 0.45, 5.82, 12.43, 1.10, fill_color=C_ORANGE_SOFT, border_color=C_ORANGE, border_pt=1.0, rounded=True, radius=0.05)
    add_pill(slide, 0.62, 6.00, 1.95, 0.34, "DEC 6 LIVE DRY-RUN", C_ORANGE, C_WHITE, font_size=9.0)
    add_textbox(
        slide,
        2.72,
        5.90,
        10.00,
        0.95,
        "Staging Calibrated Re-Triage Verification (docs/work/umar/retriage_staging_20261206.txt):\n• Re-running Shahmeer's calibrated policy across all 2,079 live staging records cuts manual needs_review backlog from 446 → 84 (-81.2%) while auto-wiring 0 → 139 high-confidence Rule R1 SUPERSEDES edges (0 unsafe auto-links in blinded 2025 AI audit; human spot-check tracked as OPEN-003).",
        font_name=FONT_BODY,
        font_size=9.8,
        color=C_OBSIDIAN,
        line_spacing=1.18,
    )

    set_notes(
        slide,
        """[TIME: 3:50 - 4:40 | SPEAKER: Shahmeer]
In Vertical 2 (Record Integrity and App Shell), we retired our circular Mid-I F1 0.762 benchmark and evaluated on a strict citation-masked 2025 M2 test set of 520 candidate supersede pairs.
Our core empirical finding is stark: deterministic domain rules achieve 96.6% precision, 91.7% recall, and only 1.4% false links — decisively beating the deployed local phi4-mini LLM at 62.9% precision and 20.7% false links.
Adding L2 logistic calibration cuts Expected Calibration Error from 33.5% down to 4.6% (Brier 0.032), automating 85.2% of decisions while routing uncertain cases to our RBAC-protected human Review Queue with atomic Neo4j updates and HTTP 422 reject locks.
On December 6, running our calibrated re-triage dry-run on live staging confirmed an 81.2% reduction in manual review workload (446 down to 84) while wiring 139 verified Rule R1 links. Over to Usman for V3.""",
    )


def build_slide_08_v3_investigation(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide,
        8,
        "4. Current Iteration: Vertical 3 (Usman)  |  Investigations & Grounding",
        "V3: Selective Diagnostics, EIG Questions, Grounding & M4 7B",
        "Frozen 2025 policy (n=157) slashes wrong suggestions 58× while Dec 6 Aura backfill & Apple M4 7B close runtime readiness",
        "Speaker: Usman (0:50)",
    )

    # Top KPI Strip
    kpis = [
        ("74.52% → 1.27%", "Wrong Top-3 Slashed (58×)", "Answered Top-1: 19.75% → 71.43% (5/7)", C_ORANGE),
        ("+8.92 pp EIG", "Beats Random @ Budget 2", "21.02% vs 12.10% | WP-S5: 8,316 fields", C_GREEN),
        ("96.97% Cited", "Staging phi4-mini (600s)", "64/66 valid IDs vs 0/47 no-evidence", C_NAVY),
        ("16.30s – 24.92s", "Apple M4 7B (WP-S10 60/60)", "qwen2.5:7b 96.3% cited vs 206s VM CPU", C_AMBER),
    ]
    for i, (val, lbl, sub, col) in enumerate(kpis):
        add_kpi_card(slide, 0.45 + i * 3.16, 1.18, 2.95, 1.06, val, lbl, sub, accent=col, value_size=18.5)

    # Middle-Left: V3 Frozen 2025 P1 (Selective Risk/Coverage)
    add_rect(slide, 0.45, 2.38, 4.65, 3.28, fill_color=C_WHITE, border_color=C_BORDER, border_pt=1.0, rounded=True, radius=0.04)
    add_textbox(slide, 0.58, 2.44, 4.40, 0.24, "Frozen 2025 (n=157): Answer/Ask/Abstain Policy", font_name=FONT_HEAD, font_size=9.4, bold=True, color=C_NAVY)
    add_picture_fit(slide, FIG_V3_P1, 0.53, 2.70, 4.49, 2.88)

    # Middle-Center: V3 Frozen 2025 P2 (EIG vs Random)
    add_rect(slide, 5.26, 2.38, 4.65, 3.28, fill_color=C_WHITE, border_color=C_BORDER, border_pt=1.0, rounded=True, radius=0.04)
    add_textbox(slide, 5.39, 2.44, 4.40, 0.24, "EIG Question Selection vs Random (Budget 1–3)", font_name=FONT_HEAD, font_size=9.4, bold=True, color=C_NAVY)
    add_picture_fit(slide, FIG_V3_P2, 5.34, 2.70, 4.49, 2.88)

    # Right: Grounding & Studio Engineering Card
    add_accent_card(
        slide,
        10.07,
        2.38,
        2.81,
        3.28,
        "Grounding & Live UX",
        body_items=[
            ("Blinded Audit:", "150-pair grounding packet k=0.8610; 88.24% val acc."),
            ("UTF-16 Spans:", "Clickable source-word evidence highlighting in Studio UI."),
            ("Degraded Safety:", "LLM outage drops gracefully to deterministic ranked leads."),
            ("A4 PDF Export:", "One-click auditable session report."),
        ],
        accent=C_GREEN,
        title_size=10.3,
        body_size=9.2,
        space_after=4.5,
    )

    # Bottom Highlight Strip: Dec 6 WP-S5 Aura Backfill + M4 7B Comparison
    add_rect(slide, 0.45, 5.80, 12.43, 1.12, fill_color=C_BLUE_SOFT, border_color=C_NAVY, border_pt=1.0, rounded=True, radius=0.05)
    add_pill(slide, 0.62, 5.98, 2.05, 0.34, "WP-S5 + WP-S10 CLOSED", C_NAVY, C_WHITE, font_size=8.8)
    add_textbox(
        slide,
        2.82,
        5.87,
        9.90,
        0.98,
        "Live Staging Backfill & Interactive 7B Model Benchmark (Dec 6):\n• WP-S5 Aura Backfill: 2,079 / 2,079 live staging records populated with 8,316 coded FAA fields (StageOfOperation, HowDiscovered, NatureOfCondition, PrecautionaryProcedure), 0 conflicts, idempotency verified (updated=0 on re-run).\n• WP-S10 Apple M4 7B (60/60 ok): qwen2.5:7b-instruct delivers 16.30 s latency & 96.30% valid citations (beating mistral:7b at 24.92 s & staging CPU phi4-mini at 206.16 s).",
        font_name=FONT_BODY,
        font_size=9.5,
        color=C_OBSIDIAN,
        line_spacing=1.15,
    )

    set_notes(
        slide,
        """[TIME: 4:40 - 5:30 | SPEAKER: Usman]
For Vertical 3 (Investigation Sessions and Grounded Diagnostics), our calibrated Answer/Ask/Abstain policy (tau=0.80, g_min=0.50 bits) on the frozen 2025 split (157 cases) slashes wrong Top-3 suggestions 58-fold — from 74.52% down to 1.27% — while lifting Top-1 accuracy on answered cases from 19.75% to 71.43% (5 of 7).
When uncertainty is high, Expected Information Gain (EIG) beats random questioning by +8.92 percentage points at a 2-question budget (21.02% vs 12.10%). On December 6, Umar executed my WP-S5 runbook against staging Neo4j Aura, backfilling all 2,079 live records with 8,316 coded FAA fields and zero conflicts so live EIG works on real staging data.
For prose grounding, staging phi4-mini achieved 96.97% valid graph citations (64/66) versus 0/47 unsupported fabrications on no-evidence prompts, and our blinded 150-pair grounding audit reached Cohen's kappa 0.8610. Because CPU-only VM prose takes 206 seconds, we also benchmarked 7B models on Apple M4 Metal (60/60 ok): qwen2.5:7b-instruct responds in 16.30 seconds with 96.30% valid citations — making interactive live demo snappy.""",
    )


def build_slide_09_cicd_testing(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide,
        9,
        "4. Current Iteration: Quality & CI/CD  |  Form 4 Criteria 4 & 6 (20 pts)",
        "Automated Testing, Coverage Gate & CI/CD Deployment Evidence",
        "Continuous Integration + Staging/Vercel CD running on every PR with verifiable per-student commit history",
        "Speaker: Usman (0:35)",
    )

    # Top: CI/CD Architecture Diagram
    add_rect(slide, 0.45, 1.18, 12.43, 3.08, fill_color=C_WHITE, border_color=C_BORDER, border_pt=1.0, rounded=True, radius=0.04)
    add_textbox(slide, 0.62, 1.24, 12.00, 0.25, "End-to-End GitHub Actions CI/CD Pipeline (Verified Green on main @ e02fb26, CI Run #47666886425)", font_name=FONT_HEAD, font_size=9.5, bold=True, color=C_NAVY)
    add_picture_fit(slide, FIG_CICD, 0.58, 1.50, 12.16, 2.68)

    # Middle: 4 Verification KPI Cards
    kpis = [
        ("1,043 Pytest", "81.72% 9-Module Cov", "CI hard-fails < 80% & unpinned pkgs", C_GREEN),
        ("359 Vitest + E2E", "Frontend & Live Smoke", "Playwright Chromium + real Neo4j/PG", C_NAVY),
        ("323 Commits", "Individual Contribution", "Usman 155* | Shahmeer 114 | Umar 54", C_ORANGE),
        ("Live Staging CD", "Zero-SSH Ops & Health", "dev1.corp.curatech.pk + Vercel CD", C_AMBER),
    ]
    for i, (val, lbl, sub, col) in enumerate(kpis):
        add_kpi_card(slide, 0.45 + i * 3.16, 4.40, 2.95, 1.12, val, lbl, sub, accent=col, value_size=19.0)

    # Bottom: Concrete Evidence & Individual Contribution Verification Bar
    add_rect(slide, 0.45, 5.66, 12.43, 1.26, fill_color=C_WHITE, border_color=C_BORDER, border_pt=0.9, rounded=True, radius=0.05)
    add_rect(slide, 0.45, 5.66, 0.08, 1.26, fill_color=C_NAVY, border_color=None)
    add_bullets(
        slide,
        0.65,
        5.73,
        12.05,
        1.14,
        [
            ("GCR CI/CD Clarification Satisfied:", "Every Iteration 2 module ships through GitHub PRs with automated Ruff linting, requirements.txt import auditing, pytest >=80% coverage, Vitest, Docker real-DB smoke, and auto-deploy to staging VM & Vercel."),
            ("Verifiable Commit History (e02fb26):", "323 non-merge commits across all three owners — Usman: 155* (V3/CI/Report), Shahmeer: 114 (V2/Shell/Review), Umar: 54 (V1/Eval/Staging). (*69 of Usman's commits use local git identity i230585@isb.nu.edu.pk.)"),
            ("Runtime Honesty Check:", "GET /api/health confirms status=ok, graph_mode=neo4j, maintenance_record_count=2079, and deployed git SHA before every demo."),
        ],
        font_size=9.5,
        space_after=3.5,
        line_spacing=1.12,
    )

    set_notes(
        slide,
        """[TIME: 5:30 - 6:05 | SPEAKER: Usman]
Addressing the FYP Committee's CI/CD clarification and Form 4 Criteria 4 and 6: every module in Iteration 2 shipped through our GitHub Actions CI/CD pipeline.
CI enforces Ruff linting, requirements.txt dependency integrity, 1,043 backend pytest tests at 81.72% coverage across all 9 modules (hard-failing below 80%), 359 Vitest frontend tests, real Neo4j and PostgreSQL Docker Compose smoke tests, and Playwright Chromium E2E tests — followed by automated deployment to our staging backend and Vercel frontend.
For individual contribution accountability, the git history shows 323 non-merge commits across all three verticals: 155 by Usman, 114 by Shahmeer, and 54 by Umar (with the i230585 local email alias transparently footnoted).""",
    )


def build_slide_10_form10(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide,
        10,
        "5. Official Handbook Form 10  |  Panel Action Register (Appendix A)",
        "Form 10: Panel Action Register & Resolution Status",
        "Complete alignment to FAST-NUCES Handbook p. 45 — supervisor-signed in Report Appendix A (Dec 6, 2026)",
        "Speaker: Usman (0:25)",
    )

    # Compact, clean 6-column table summarizing all Form 10 rows without clipping
    headers = ["Action ID", "Raised At", "Action / Technical Requirement", "Owner(s)", "Status", "Verified Evidence"]
    rows = [
        ("MID-001", "Proposal / Mid-I", "Proposal approved (24.83/30, 0 changes); Mid-I confirmed 0 written panel changes", "All", "Done", "WORK_LOG.md; Mid report ch. 3"),
        ("CHG-001", "Proposal §14", "Reorganize into 3 end-to-end verticals (V1/V2/V3) with isolated code & tests", "All", "Done", "DEC-20261120; 323 commits"),
        ("CHG-002 / 005", "Proposal / Mid-I", "3-year FAA SubmissionDate temporal split (2023/2024/2025; 981 pairs)", "Umar / Shahmeer", "Done", "BENCHMARK_PROTOCOL.md; suite_b"),
        ("CHG-003", "Proposal / Mid-I", "Retire circular F1 0.762; adopt citation-masked M2 + L2 calibration (ECE 4.6%)", "Shahmeer", "Done", "PR #81/#84/#85; INTEGRITY_EVIDENCE"),
        ("CHG-004 / 006", "Proposal / Plan", "Softmax+Other beliefs, Answer/Ask/Abstain (0.80/0.50), EIG & sliced scope", "Usman / All", "Done", "PR #48/#56; staging 94c204e/e02fb26"),
        ("INT-001..003", "WP-S0..S2", "Vertical ports, JSON/prose split, allow_degraded, PG snapshots, 3.3 KB summary", "Usman", "Done", "PR #27/#48/#82/#83; site verify"),
        ("INT-005..007", "D1–D10 / WP-S11", "V1 D1–D4 fixes, V2 D1–D10 + Rule R1 + HTTP 422, CI >=80% cov (81.72%)", "All", "Done", "CI #47666886425; 1,043 pytest"),
        ("OPEN-002", "FYP-1 Audit", "Live staging Aura coded-field backfill (WP-S5) & V2 calibrated re-triage dry-run", "Umar / Shahmeer", "Done (Dec 6)", "2,079/8,316 (0 conf); 446→84 rev"),
        ("INT-004 / OPEN-003", "WP-S6 / Audit", "UTF-16 spans + 150-pair AI audit (k=0.861) + M4 7B; human spot-check in FYP-2", "Shahmeer / Usman", "Partly / Open", "PR #87/#92; FYP-2 Wk 3 target"),
        ("OPEN-001", "FYP-1 Audit", "Run full 2,000-query multi-year Suite A / A-masked benchmark on staging VM", "Umar", "Open (FYP-2)", "suite_a.py ready; FYP-2 Mid target"),
    ]
    col_widths = [1.45, 1.35, 4.60, 1.35, 1.18, 2.50]

    tbl_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(0.45), Inches(1.18), Inches(sum(col_widths)), Inches(5.00))
    style_table(tbl_shape.table, headers, rows, col_widths, header_font_size=9.2, body_font_size=8.6, status_col=4, bold_cols=(0,))

    # Bottom Supervisor Verification Bar
    add_rect(slide, 0.45, 6.32, 12.43, 0.60, fill_color=C_GREEN_BG, border_color=C_GREEN, border_pt=0.9, rounded=True, radius=0.06)
    add_textbox(
        slide,
        0.65,
        6.40,
        12.05,
        0.44,
        "Summary: 14 of 17 tracked register items DONE (including Dec 6 closure of OPEN-002)  |  2 honest FYP-2 carry-forwards (OPEN-001 VM Suite A, OPEN-003 human spot-check)  |  Supervisor-signed in Report Appendix A (Syed Muhammad Saad Salman, 2026-12-06).",
        font_name=FONT_BODY,
        font_size=9.5,
        bold=True,
        color=C_OBSIDIAN,
        valign=MSO_ANCHOR.MIDDLE,
    )

    set_notes(
        slide,
        """[TIME: 6:05 - 6:30 | SPEAKER: Usman]
Slide 10 presents our completed Official Form 10 — the Panel Action Register, signed by our supervisor in Report Appendix A.
14 of 17 tracked items are Done, including our December 6 closure of OPEN-002 (the live staging Neo4j Aura backfill of 8,316 coded fields and V2 calibrated re-triage dry-run).
In keeping with our commitment to evidence honesty, two items are transparently carried forward into FYP-2: OPEN-001 (the 2,000-query Suite A VM run) and OPEN-003 (human spot-check validation of our blinded AI-audited subsets).""",
    )


def build_slide_11_form13(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide,
        11,
        "5. Official Handbook Form 13  |  Tool / GenAI Disclosure (Form 4: 5 pts)",
        "Form 13: External Tool, API & GenAI Disclosure + Ownership",
        "Zero Core-replacement tools — all 3 students signed + supervisor countersigned in Report Appendix B (Handbook pp. 46, 65)",
        "Speaker: Shahmeer (0:30)",
    )

    headers = ["Tool / API / Model", "Where Used", "Category", "Student Contribution Beyond Tool", "Validation / Risk Control"]
    rows = [
        (
            "Coding Agents\n(Claude Code, Codex,\nAntigravity / Cursor)",
            "V1–V3 code, React UI, tests, CI, docs",
            "Core-assist",
            "Defined vertical split, RQ1–RQ5, temporal splits, thresholds (alpha=0.03; tau=0.80), defect audits & manual edits",
            "Ruff, 1,043 pytest (81.72%), 359 Vitest, E2E, temporal no-leak tests",
        ),
        (
            "Blinded AI Raters\n(Claude Opus/Sonnet;\nAI Rater A/B/C)",
            "V2 2024/2025 audits; V3 150-pair packet",
            "Core-assist\n(audit only)",
            "Designed blinded rubrics (LABEL_RUBRIC.md), arm stripping & deterministic agreement scoring scripts",
            "Disclosed with Cohen's k (0.86–1.00); kept secondary until OPEN-003",
        ),
        (
            "Ollama Local LLMs\n(phi4-mini, qwen2.5:7b,\nmistral:7b)",
            "V2 classifier baseline; V3 extraction & prose",
            "Support",
            "Replaced SaaS limits; JSON vs prose isolation, 2,048-B cap, allow_degraded fallback, rules beat LLM",
            "Graph citation ID validator; ranking & policy stay 100% non-LLM",
        ),
        (
            "Groq Cloud API\n(Llama 3 — RETIRED)",
            "Historical Mid-I one-shot prototype only",
            "Support\n(retired)",
            "Migrated fully to local Ollama to remove rate limits and external SaaS data egress",
            "Zero FYP-1 Final runtime dependency (historical Table 9 ref only)",
        ),
        (
            "FastEmbed ONNX\n(bge-small-en-v1.5)",
            "V1 dense B3/hybrid B5; V3 optional port",
            "Core-assist\n(encoder)",
            "Built ONNX mmap cache, faa_text cleaner, k=60 RRF fusion & live BM25 fallback",
            "Leakage-free 2024 tune (n=345) & 2025 test (n=141), 1,000 bootstraps",
        ),
        (
            "Core Infra Stack\n(Neo4j, PG, FastAPI,\nReact, Actions, Vercel)",
            "Graph, RBAC/sessions, API, UI, CI/CD, PDF",
            "Support",
            "Dual-store schema, RBAC tenancy, 360× summary projection & Handbook A4 PDF builder",
            "Docker Compose smoke, staging SHA check (e02fb26) & Playwright E2E",
        ),
    ]
    col_widths = [2.15, 1.85, 1.25, 3.88, 3.30]

    tbl_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(0.45), Inches(1.18), Inches(sum(col_widths)), Inches(4.40))
    style_table(tbl_shape.table, headers, rows, col_widths, header_font_size=9.0, body_font_size=8.3, status_col=None, bold_cols=(0, 2))

    # Bottom Defense Box: Student Ownership & Live Modification Readiness
    add_rect(slide, 0.45, 5.74, 12.43, 1.18, fill_color=C_ORANGE_SOFT, border_color=C_ORANGE, border_pt=1.0, rounded=True, radius=0.05)
    add_pill(slide, 0.62, 5.96, 2.25, 0.34, "LIVE OWNERSHIP DEFENSE", C_ORANGE, C_WHITE, font_size=8.8)
    add_textbox(
        slide,
        3.02,
        5.82,
        9.70,
        1.04,
        "What Each Student Owns & Can Explain / Modify Live (Form 4 Criterion 7):\n• Umar: RRF k-weight, BM25/ONNX fallback & Neo4j Cypher  •  Shahmeer: Rule R1/R2, L2 calibration & Review HTTP 422 lock\n• Usman: Softmax+Other temp, Answer/Ask/Abstain (0.80 / 0.50 bits), EIG entropy math & UTF-16 span matcher.\n• All 3 signatures + Supervisor AI Log countersignature in Report Appendix B; logs in docs/work/*/AI_DISCLOSURE_DECEMBER.md.",
        font_name=FONT_BODY,
        font_size=9.3,
        color=C_OBSIDIAN,
        line_spacing=1.16,
    )

    set_notes(
        slide,
        """[TIME: 6:30 - 7:00 | SPEAKER: Shahmeer]
Slide 11 summarizes Official Form 13 — our External Tool, API, and GenAI Disclosure Sheet, signed by all three members and countersigned by our supervisor in Report Appendix B.
We used zero Core-replacement tools. Coding agents and blinded AI raters were strictly Core-assist under student-designed hypotheses, temporal splits, rubrics, and automated CI checks; Groq was retired after Mid-I; and local Ollama models are isolated strictly to support tasks while ranking, calibration, and diagnostic gating remain 100% deterministic student-owned code.
Any of us is ready to explain or modify our vertical's thresholds, queries, or tests live during Q&A.""",
    )


def build_slide_12_live_demo(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide,
        12,
        "6. Live Demonstration  |  Form 4 Criterion 5 (15 pts)",
        "Three-Act Live Product Demonstration & Contingency Plan",
        "End-to-end live walkthrough across real FAA SDR assets (813SK / 508AE / 860NW) aligned to docs/DEMO_SCRIPT.md",
        "All Speakers (Live Demo)",
    )

    # 3 Act Cards
    acts = [
        (
            "ACT 1  |  V1 Retrieval & Graph",
            "Lead: Muhammad Umar",
            C_NAVY,
            [
                ("1. Fleet Home & /api/health:", "Verify live Neo4j Aura (2,079 records, commit e02fb26) & instant 3.3 KB summary load."),
                ("2. Asset 813SK & Graph Explorer:", "Inspect real FAA maintenance history, parts/systems graph & active vs superseded nodes."),
                ("3. Hybrid Search & Eval Lab:", "Run live B5 Hybrid RRF query (<300 ms p95) & inspect 2025 Suite B metrics in M05 Eval Lab."),
            ],
        ),
        (
            "ACT 2  |  V2 Integrity & RBAC",
            "Lead: Shahmeer Atif",
            C_ORANGE,
            [
                ("1. RBAC Login & Document Intake:", "Authenticate Lead/Admin role; demonstrate M06 PDF/CSV intake & conflict screening."),
                ("2. Calibrated Review Queue:", "Show Rule R1 auto-linked pairs vs uncertain pairs routed by L2 calibration (ECE 4.6%)."),
                ("3. HTTP 422 Lock & Insights:", "Reject/approve a conflict atomically, prove HTTP 422 re-mutation lock & show M08 Fleet Insights."),
            ],
        ),
        (
            "ACT 3  |  V3 Investigation Studio",
            "Lead: Muhammad Usman Al Haq",
            C_GREEN,
            [
                ("1. Conversational Studio & EIG:", "Start session on FAA symptom; show Answer/Ask/Abstain posterior & highest-EIG question."),
                ("2. Grounded Prose & UTF-16 Spans:", "Submit answer → show cited diagnosis with clickable UTF-16 source-word evidence highlights."),
                ("3. Unplug Test & A4 PDF Export:", "Demonstrate allow_degraded resilience if Ollama stops + export auditable A4 PDF report."),
            ],
        ),
    ]

    for idx, (act_title, lead, accent, items) in enumerate(acts):
        x = 0.45 + idx * 4.21
        w = 4.01
        add_rect(slide, x, 1.20, w, 4.10, fill_color=C_WHITE, border_color=C_BORDER, border_pt=1.0, rounded=True, radius=0.05)
        add_rect(slide, x, 1.20, w, 0.44, fill_color=accent, border_color=None)
        add_textbox(slide, x + 0.14, 1.27, w - 0.28, 0.30, act_title, font_name=FONT_HEAD, font_size=11.5, bold=True, color=C_WHITE)
        add_textbox(slide, x + 0.14, 1.72, w - 0.28, 0.26, lead, font_name=FONT_MONO, font_size=9.5, bold=True, color=accent)
        add_bullets(slide, x + 0.14, 2.04, w - 0.28, 3.15, items, font_size=10.0, space_after=8.0, line_spacing=1.18)

    # Bottom Panel: Live Endpoints + Fallback Contingency Banner
    add_rect(slide, 0.45, 5.46, 12.43, 1.46, fill_color=C_OBSIDIAN, border_color=C_ORANGE, border_pt=1.2, rounded=True, radius=0.05)
    add_pill(slide, 0.65, 5.64, 2.45, 0.34, "LIVE DEMO & CONTINGENCY", C_ORANGE, C_WHITE, font_size=9.0)
    add_textbox(
        slide,
        3.25,
        5.62,
        9.40,
        0.34,
        "Thank you! Transitioning now to the Live Demonstration — Questions Welcome During or After Demo",
        font_name=FONT_HEAD,
        font_size=12.0,
        bold=True,
        color=C_WHITE,
    )
    add_textbox(
        slide,
        0.65,
        6.04,
        12.00,
        0.82,
        "• Live Production URLs:  Frontend https://halite-mu.vercel.app   |   Health https://dev1.corp.curatech.pk/halite-api/api/health\n• Demo Mode:  Primary interactive LLM on Apple M4 qwen2.5:7b (~16.3 s)  |  Fallback 1: Staging VM + deterministic allow_degraded\n• Contingency:  Pre-recorded offline backup demo video ready on local disk per FYP Committee notice.",
        font_name=FONT_MONO,
        font_size=8.7,
        color=RGBColor(0xE2, 0xE8, 0xF0),
        line_spacing=1.22,
    )

    set_notes(
        slide,
        """[TRANSITION TO LIVE DEMO | ALL SPEAKERS]
Thank you for listening — we are right inside the 6 to 7 minute presentation window and ready to switch to our live product demonstration.
We will run three short acts over real FAA SDR assets (813SK, 508AE, 860NW):
- Act 1 (Umar): Live /api/health check, Asset 813SK Graph Explorer, B5 Hybrid Search, and M05 Eval Lab.
- Act 2 (Shahmeer): RBAC login, M06 Intake, Calibrated Review Queue with HTTP 422 reject lock, and M08 Fleet Insights.
- Act 3 (Usman): Conversational Investigation Studio with live EIG questioning, UTF-16 source-word evidence highlighting, degraded fallback verification, and one-click A4 PDF export.
We also have our pre-recorded backup demo video ready on local disk in case of campus network interruption. Let's open the live app!""",
    )


def build_presentation() -> Path:
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)

    build_slide_01_cover(prs)
    build_slide_02_poster(prs)
    build_slide_03_feedback(prs)
    build_slide_04_iteration_plan(prs)
    build_slide_05_architecture(prs)
    build_slide_06_v1_retrieval(prs)
    build_slide_07_v2_integrity(prs)
    build_slide_08_v3_investigation(prs)
    build_slide_09_cicd_testing(prs)
    build_slide_10_form10(prs)
    build_slide_11_form13(prs)
    build_slide_12_live_demo(prs)

    OUTPUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUTPUT_PPTX))
    return OUTPUT_PPTX


if __name__ == "__main__":
    out = build_presentation()
    size_mb = out.stat().st_size / (1024 * 1024)
    print(f"Generated {out} ({size_mb:.2f} MB, {TOTAL_SLIDES} slides)")
