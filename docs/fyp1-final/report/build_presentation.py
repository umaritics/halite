#!/usr/bin/env python3
"""Build the FYP-1 Final Evaluation Presentation Deck for Halite (F26-131).

Generates: docs/fyp1-final/FYP1-FinalPresentation-F26-131-Halite.pptx
Format:    16:9 widescreen (13.333" x 7.5"), 12 scannable pitch slides (~6 min + Live Demo)
Alignment: FAST-NUCES Fall-2026 FYP-1 Final Presentation Evaluation Rubric (100% Marks)
           + Committee Guidelines (6 required sections) + Handbook Forms 4, 5, 10, 13.

Design system (2026 remake):
  - Unified Halite brand accent (#E8650A) + FAST navy structure (#16498C)
  - Soft rounded cards, hairline borders, gentle outer shadows
  - Bahnschrift headings + Segoe UI body (modern, panel-readable)
  - One light canvas theme across all content slides (no per-slide color chaos)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, Sequence

from PIL import Image
from pptx import Presentation
from pptx.chart.data import XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_MARKER_STYLE
from pptx.enum.dml import MSO_LINE_DASH_STYLE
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
FIG_V1 = ASSETS_DIR / "fig_v1_suite_b_2025.png"
# Slide 7 draws its reliability chart natively from the held-out 2025 result file (same data as fig_v2_reliability_2025).
V2_HELDOUT_2025 = REPO_ROOT / "backend" / "integrity" / "bench" / "results" / "heldout_2025_M2.json"
V2_LEARNED_MODEL = REPO_ROOT / "backend" / "integrity" / "bench" / "results" / "integrity-logreg-v1.json"
# Old hand-set points, copied from WEIGHTS_NO_CITATION in backend/services/conflict_engine.py (the masked case).
V2_HANDSET_WEIGHTS = {"llm_supersedes": 0.35, "submission_gap_log": 0.25, "same_part": 0.15, "authority": 0.15, "within_30_days": 0.10}
FIG_V3_P1 = ASSETS_DIR / "fig_v3_frozen_2025_p1.png"
FIG_V3_P2 = ASSETS_DIR / "fig_v3_frozen_2025_p2.png"

# ---------------------------------------------------------------------------
# Brand Palette — Halite product + FAST academic structure (2–3 colors)
# Research basis: light academic canvas, single accent, ≥4.5:1 contrast,
# soft rounded cards, consistent theme across the whole deck.
# ---------------------------------------------------------------------------
C_INK = RGBColor(0x0B, 0x12, 0x20)          # Near-black ink (titles)
C_INK_SOFT = RGBColor(0x1A, 0x23, 0x36)     # Elevated dark surface
C_NAVY = RGBColor(0x16, 0x49, 0x8C)         # FAST NUCES primary blue
C_NAVY_DEEP = RGBColor(0x0F, 0x2F, 0x5C)    # Darker navy for cover/panels
C_SKY = RGBColor(0xEF, 0xF5, 0xFB)          # Soft navy-tint wash
C_ACCENT = RGBColor(0xE8, 0x65, 0x0A)       # Halite volcanic orange
C_ACCENT_SOFT = RGBColor(0xFF, 0xF1, 0xE6)  # Warm wash
C_ACCENT_DARK = RGBColor(0xB8, 0x4A, 0x00)  # Orange on soft fills
C_TEAL = RGBColor(0x0B, 0x7A, 0x9E)         # Cool secondary (charts / AI)
C_TEAL_SOFT = RGBColor(0xE8, 0xF6, 0xFB)
C_BG = RGBColor(0xF5, 0xF7, 0xFA)           # Soft cool canvas (not flat white)
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_BORDER = RGBColor(0xE2, 0xE8, 0xF0)
C_BORDER_SOFT = RGBColor(0xEE, 0xF2, 0xF7)
C_BODY = RGBColor(0x33, 0x41, 0x55)         # Body ink
C_MUTED = RGBColor(0x64, 0x74, 0x8B)        # Captions / footers
C_GREEN = RGBColor(0x0F, 0x7A, 0x4A)        # Status: done / safe
C_GREEN_BG = RGBColor(0xEC, 0xF8, 0xF2)
C_AMBER = RGBColor(0xA1, 0x62, 0x07)        # Status: next / open
C_AMBER_BG = RGBColor(0xFF, 0xF8, 0xEB)
C_ROW_ALT = RGBColor(0xF8, 0xFA, 0xFC)
C_ON_DARK = RGBColor(0xF1, 0xF5, 0xF9)
C_ON_DARK_MUTED = RGBColor(0x94, 0xA3, 0xB8)
C_ACCENT_GLOW = RGBColor(0xFF, 0xB3, 0x80)

# Role accents stay restrained — same family, used only as thin bars / KPI tops
ROLE_V1 = C_NAVY
ROLE_V2 = C_ACCENT
ROLE_V3 = C_TEAL

FONT_HEAD = "Bahnschrift"
FONT_BODY = "Segoe UI"
FONT_MONO = "Cascadia Code"

SLIDE_W = 13.333
SLIDE_H = 7.5
TOTAL_SLIDES = 12
CARD_RADIUS = 0.12
SOFT_RADIUS = 0.16


# ---------------------------------------------------------------------------
# Low-level Helpers
# ---------------------------------------------------------------------------
def set_slide_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _rgb_hex(color: RGBColor) -> str:
    return f"{color[0]:02X}{color[1]:02X}{color[2]:02X}"


def set_soft_shadow(
    shape,
    *,
    blur_pt: float = 14.0,
    dist_pt: float = 2.5,
    alpha: int = 16000,
    direction: int = 2700000,
) -> None:
    """Gentle outer shadow via DrawingML (soft elevation, not harsh drop)."""
    try:
        spPr = shape._element.spPr
        for el in spPr.findall(qn("a:effectLst")):
            spPr.remove(el)
        effect = OxmlElement("a:effectLst")
        shadow = OxmlElement("a:outerShdw")
        shadow.set("blurRad", str(int(blur_pt * 12700)))
        shadow.set("dist", str(int(dist_pt * 12700)))
        shadow.set("dir", str(direction))
        shadow.set("algn", "tl")
        shadow.set("rotWithShape", "0")
        clr = OxmlElement("a:srgbClr")
        clr.set("val", "0B1220")
        a = OxmlElement("a:alpha")
        a.set("val", str(alpha))
        clr.append(a)
        shadow.append(clr)
        effect.append(shadow)
        spPr.append(effect)
    except Exception:
        pass


def set_cell_border(cell, color_hex: str = "E2E8F0", width_emu: int = 6350) -> None:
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


def set_cell_margins(cell, left: float = 0.08, right: float = 0.08, top: float = 0.05, bottom: float = 0.05) -> None:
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
    radius: float = CARD_RADIUS,
    shadow: bool = False,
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
    if shadow:
        set_soft_shadow(shape)
    return shape


def add_ellipse(slide, left: float, top: float, width: float, height: float, fill_color: RGBColor) -> None:
    sh = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(left), Inches(top), Inches(width), Inches(height))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_color
    sh.line.fill.background()
    sh.shadow.inherit = False
    # Soften via transparency on fill
    try:
        solidFill = sh.fill._xPr.solidFill
        srgb = solidFill.find(qn("a:srgbClr"))
        if srgb is not None:
            alpha = OxmlElement("a:alpha")
            alpha.set("val", "12000")  # ~12% opacity wash
            srgb.append(alpha)
    except Exception:
        pass


def add_arrow_badge(slide, left: float, top: float, width: float, height: float, direction: str = "right", color: RGBColor = C_ACCENT):
    mapping = {
        "right": MSO_SHAPE.RIGHT_ARROW,
        "down": MSO_SHAPE.DOWN_ARROW,
        "up": MSO_SHAPE.UP_ARROW,
        "left_right": MSO_SHAPE.LEFT_RIGHT_ARROW,
    }
    sh = slide.shapes.add_shape(mapping[direction], Inches(left), Inches(top), Inches(width), Inches(height))
    sh.fill.solid()
    sh.fill.fore_color.rgb = color
    sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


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
    color: RGBColor = C_INK,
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
    font_size: float = 12.0,
    space_after: float = 6.5,
    text_color: RGBColor = C_BODY,
    lead_color: RGBColor = C_INK,
    bullet_color: RGBColor = C_ACCENT,
    bullet_char: str = "• ",
    line_spacing: float = 1.15,
):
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
        r_b.font.color.rgb = bullet_color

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
):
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
    x = box_left + pad + (avail_w - w) / 2
    y = box_top + pad + (avail_h - h) / 2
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
    sh = add_rect(slide, left, top, width, height, fill_color=bg_color, border_color=None, rounded=True, radius=0.45)
    tf = sh.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.06)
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
    accent: RGBColor = C_ACCENT,
    value_size: float = 24.0,
):
    add_rect(
        slide, left, top, width, height,
        fill_color=C_WHITE, border_color=C_BORDER_SOFT, border_pt=0.75,
        rounded=True, radius=CARD_RADIUS, shadow=True,
    )
    # Soft top accent strip inside the card
    add_rect(slide, left + 0.10, top + 0.10, width - 0.20, 0.055, fill_color=accent, border_color=None, rounded=True, radius=0.4)
    add_textbox(slide, left + 0.16, top + 0.22, width - 0.32, 0.42, value, font_name=FONT_HEAD, font_size=value_size, bold=True, color=accent)
    add_textbox(slide, left + 0.16, top + 0.64, width - 0.32, 0.24, label, font_name=FONT_HEAD, font_size=11.0, bold=True, color=C_INK)
    if sub:
        add_textbox(slide, left + 0.16, top + 0.88, width - 0.32, max(0.22, height - 0.94), sub, font_name=FONT_BODY, font_size=9.5, color=C_MUTED, line_spacing=1.1)


def add_accent_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    title: str,
    body_items: Sequence[tuple[str, str]],
    accent: RGBColor = C_ACCENT,
    fill: RGBColor = C_WHITE,
    title_size: float = 12.5,
    body_size: float = 11.2,
    space_after: float = 5.5,
):
    add_rect(
        slide, left, top, width, height,
        fill_color=fill, border_color=C_BORDER_SOFT, border_pt=0.75,
        rounded=True, radius=CARD_RADIUS, shadow=True,
    )
    add_rect(slide, left + 0.12, top + 0.14, 0.06, height - 0.28, fill_color=accent, border_color=None, rounded=True, radius=0.4)
    add_textbox(slide, left + 0.28, top + 0.14, width - 0.40, 0.30, title, font_name=FONT_HEAD, font_size=title_size, bold=True, color=C_INK)
    add_bullets(slide, left + 0.28, top + 0.48, width - 0.40, height - 0.56, body_items, font_size=body_size, space_after=space_after, bullet_color=accent, line_spacing=1.14)


def add_callout_bar(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    pill_text: str,
    body: str,
    *,
    accent: RGBColor = C_ACCENT,
    soft: RGBColor = C_ACCENT_SOFT,
    pill_fg: RGBColor = C_WHITE,
):
    add_rect(
        slide, left, top, width, height,
        fill_color=soft, border_color=accent, border_pt=0.9,
        rounded=True, radius=SOFT_RADIUS, shadow=False,
    )
    add_pill(slide, left + 0.18, top + (height - 0.34) / 2, min(2.35, width * 0.22), 0.34, pill_text, accent, pill_fg, font_size=9.2)
    add_textbox(
        slide, left + 2.70, top + 0.10, width - 2.95, height - 0.20,
        body, font_name=FONT_BODY, font_size=10.8, bold=True, color=C_INK,
        valign=MSO_ANCHOR.MIDDLE, line_spacing=1.2,
    )


def add_chrome(
    slide,
    slide_num: int,
    section_tag: str,
    title: str,
    subtitle: str,
) -> None:
    set_slide_bg(slide, C_BG)
    # Soft atmospheric washes (same family on every content slide)
    add_ellipse(slide, 11.2, -1.4, 3.6, 3.6, C_SKY)
    add_ellipse(slide, -1.6, 5.6, 3.2, 3.2, C_ACCENT_SOFT)

    # Soft white header band
    add_rect(slide, 0.0, 0.0, SLIDE_W, 1.08, fill_color=C_WHITE, border_color=None)
    add_rect(slide, 0.0, 0.0, SLIDE_W, 0.06, fill_color=C_ACCENT, border_color=None)
    add_rect(slide, 0.0, 1.08, SLIDE_W, 0.012, fill_color=C_BORDER_SOFT, border_color=None)

    add_picture_fit(slide, LOGO_HALITE, 0.38, 0.18, 0.52, 0.68)
    add_textbox(slide, 1.00, 0.14, 11.8, 0.20, section_tag.upper(), font_name=FONT_HEAD, font_size=8.6, bold=True, color=C_ACCENT)
    add_textbox(slide, 1.00, 0.34, 11.8, 0.36, title, font_name=FONT_HEAD, font_size=20.0, bold=True, color=C_INK)
    add_textbox(slide, 1.00, 0.72, 11.8, 0.26, subtitle, font_name=FONT_BODY, font_size=11.0, color=C_MUTED)

    add_rect(slide, 0.42, 7.10, SLIDE_W - 0.84, 0.010, fill_color=C_BORDER_SOFT, border_color=None)
    add_textbox(
        slide, 0.42, 7.14, 9.6, 0.26,
        "Halite (F26-131)  ·  FAST-NUCES Islamabad BS CS  ·  FYP-1 Final Presentation",
        font_name=FONT_BODY, font_size=8.8, color=C_MUTED,
    )
    add_textbox(
        slide, 11.45, 7.14, 1.40, 0.26,
        f"{slide_num:02d}  /  {TOTAL_SLIDES:02d}",
        font_name=FONT_HEAD, font_size=9.5, bold=True, color=C_NAVY, align=PP_ALIGN.RIGHT,
    )


def set_notes(slide, notes_text: str) -> None:
    slide.notes_slide.notes_text_frame.text = notes_text.strip()


def style_table(
    table,
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    col_widths: Sequence[float],
    header_font_size: float = 10.0,
    body_font_size: float = 9.8,
    status_col: int | None = None,
    bold_cols: Iterable[int] = (0,),
) -> None:
    bold_set = set(bold_cols)
    for c_idx, w in enumerate(col_widths):
        table.columns[c_idx].width = Inches(w)

    for c_idx, text in enumerate(headers):
        cell = table.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_NAVY_DEEP
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        set_cell_margins(cell, 0.08, 0.08, 0.06, 0.06)
        set_cell_border(cell, _rgb_hex(C_NAVY_DEEP), 6350)
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = text
        r.font.name = FONT_HEAD
        r.font.size = Pt(header_font_size)
        r.font.bold = True
        r.font.color.rgb = C_WHITE

    for r_idx, row_vals in enumerate(rows, start=1):
        bg = C_WHITE if r_idx % 2 == 1 else C_ROW_ALT
        for c_idx, val in enumerate(row_vals):
            cell = table.cell(r_idx, c_idx)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            set_cell_margins(cell, 0.08, 0.08, 0.05, 0.05)
            set_cell_border(cell, "E8EDF5", 6350)

            cell_bg = bg
            text_color = C_INK if c_idx in bold_set else C_BODY
            is_bold = c_idx in bold_set

            if status_col is not None and c_idx == status_col:
                up = val.upper()
                if "DONE" in up or "✓" in val:
                    cell_bg = C_GREEN_BG
                    text_color = C_GREEN
                    is_bold = True
                elif "FYP-2" in up or "OPEN" in up or "PART" in up:
                    cell_bg = C_AMBER_BG
                    text_color = C_AMBER
                    is_bold = True

            cell.fill.solid()
            cell.fill.fore_color.rgb = cell_bg
            p = cell.text_frame.paragraphs[0]
            p.line_spacing = 1.10
            r = p.add_run()
            r.text = val
            r.font.name = FONT_BODY
            r.font.size = Pt(body_font_size)
            r.font.bold = is_bold
            r.font.color.rgb = text_color


# ---------------------------------------------------------------------------
# Slide 1: Cover
# ---------------------------------------------------------------------------
def build_slide_01_cover(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, C_BG)

    # Soft geometry atmosphere (same light family as content slides)
    add_ellipse(slide, 9.8, -1.6, 4.8, 4.8, C_SKY)
    add_ellipse(slide, -2.0, 5.0, 4.6, 4.6, C_ACCENT_SOFT)
    add_rect(slide, 0.0, 0.0, SLIDE_W, 0.08, fill_color=C_ACCENT, border_color=None)

    # Right brand panel — light, not dark
    add_rect(slide, 8.85, 0.08, 4.483, 7.42, fill_color=C_WHITE, border_color=None)
    add_rect(slide, 8.85, 0.08, 0.06, 7.42, fill_color=C_ACCENT, border_color=None)

    add_pill(slide, 0.70, 0.68, 3.55, 0.36, "FYP-1 FINAL PRESENTATION  ·  F26-131", C_ACCENT, C_WHITE, font_size=10.0)
    add_textbox(slide, 0.70, 1.28, 7.70, 0.92, "HALITE", font_name=FONT_HEAD, font_size=58.0, bold=True, color=C_INK)
    add_textbox(
        slide, 0.70, 2.28, 7.70, 1.00,
        "AI Maintenance Copilot with a\nSelf-Correcting Knowledge Graph",
        font_name=FONT_HEAD, font_size=24.0, bold=True, color=C_ACCENT, line_spacing=1.16,
    )
    add_textbox(
        slide, 0.70, 3.42, 7.50, 0.48,
        "Real FAA aircraft repair history  ·  Zero false-lead repeats  ·  Verified citations",
        font_name=FONT_BODY, font_size=14.0, color=C_MUTED,
    )

    add_rect(slide, 0.70, 4.10, 1.10, 0.045, fill_color=C_ACCENT, border_color=None, rounded=True, radius=0.5)

    members = [
        ("Muhammad Umar", "23I-0782", "Search & Knowledge Graph"),
        ("Shahmeer Atif", "23I-0711", "Record Integrity & UI"),
        ("Muhammad Usman Al Haq", "23I-0585", "AI Copilot & CI/CD"),
    ]
    for i, (name, roll, role) in enumerate(members):
        x = 0.70 + i * 2.62
        add_rect(
            slide, x, 4.40, 2.46, 1.20,
            fill_color=C_WHITE, border_color=C_BORDER_SOFT, border_pt=0.8,
            rounded=True, radius=CARD_RADIUS, shadow=True,
        )
        add_rect(slide, x + 0.14, 4.52, 0.55, 0.045, fill_color=C_ACCENT, border_color=None, rounded=True, radius=0.5)
        add_textbox(slide, x + 0.14, 4.64, 2.18, 0.30, name, font_name=FONT_HEAD, font_size=11.0, bold=True, color=C_INK)
        add_textbox(slide, x + 0.14, 4.96, 2.18, 0.22, roll, font_name=FONT_MONO, font_size=10.0, bold=True, color=C_ACCENT)
        add_textbox(slide, x + 0.14, 5.22, 2.18, 0.28, role, font_name=FONT_BODY, font_size=10.0, color=C_MUTED)

    add_textbox(
        slide, 0.70, 5.86, 7.70, 0.30,
        "Supervisor: Syed Muhammad Saad Salman  ·  FAST-NUCES Islamabad",
        font_name=FONT_HEAD, font_size=12.0, bold=True, color=C_INK,
    )
    add_textbox(
        slide, 0.70, 6.24, 7.70, 0.40,
        "Live App: https://halite-mu.vercel.app   ·   December 2026",
        font_name=FONT_MONO, font_size=10.0, color=C_MUTED,
    )

    add_picture_fit(slide, LOGO_HALITE, 9.70, 0.70, 2.70, 2.30)
    add_rect(
        slide, 10.35, 3.30, 1.50, 1.50,
        fill_color=C_WHITE, border_color=C_BORDER_SOFT, border_pt=1.0,
        rounded=True, radius=SOFT_RADIUS, shadow=True,
    )
    add_picture_fit(slide, LOGO_FAST, 10.45, 3.40, 1.30, 1.30)

    hero_stats = [
        ("8 / 9 Modules Live", "89% proposal scope delivered"),
        ("2,079 Real FAA Reports", "Live Neo4j + Gemini 3.5 + Ollama"),
        ("1,420+ Automated Tests", "81.4% backend coverage gate"),
    ]
    for idx, (head, desc) in enumerate(hero_stats):
        y = 5.10 + idx * 0.68
        add_rect(
            slide, 9.20, y, 3.80, 0.56,
            fill_color=C_BG, border_color=C_BORDER_SOFT, border_pt=0.75,
            rounded=True, radius=SOFT_RADIUS,
        )
        add_rect(slide, 9.34, y + 0.12, 0.055, 0.32, fill_color=C_ACCENT, border_color=None, rounded=True, radius=0.5)
        add_textbox(slide, 9.52, y + 0.05, 3.35, 0.24, head, font_name=FONT_HEAD, font_size=11.0, bold=True, color=C_INK)
        add_textbox(slide, 9.52, y + 0.29, 3.35, 0.22, desc, font_name=FONT_BODY, font_size=9.2, color=C_MUTED)

    set_notes(
        slide,
        """[TIME: 0:00 - 0:20 | SPEAKER: Usman]
Good morning/afternoon panel. We are team F26-131 presenting Halite — an aircraft maintenance copilot backed by a self-correcting Knowledge Graph over real FAA Service Difficulty Reports.
I am Usman (AI Copilot & CI/CD), joined by Shahmeer (Record Integrity & UI) and Umar (Search & Knowledge Graph), supervised by Sir Syed Muhammad Saad Salman.
In the next 6 minutes we'll cover our poster, Mid-I feedback actions, iteration plan, live results, Forms 10 & 13, and then jump straight into a live demo.""",
    )


# ---------------------------------------------------------------------------
# Slide 2: Project Poster (CLO6: 10%)
# ---------------------------------------------------------------------------
def build_slide_02_poster(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide, 2,
        "1. Project Poster  |  CLO6: Poster (10% Marks)",
        "Halite Project Poster — Problem & 3-Part Solution",
        "One-page summary of the aviation problem, Knowledge Graph solution, and verified impact",
    )

    add_rect(
        slide, 0.45, 1.26, 4.10, 5.60,
        fill_color=C_WHITE, border_color=C_BORDER_SOFT, border_pt=0.85,
        rounded=False, shadow=True,
    )
    add_picture_fit(slide, FIG_POSTER, 0.55, 1.36, 3.90, 5.40)

    cards = [
        (
            "The Real-World Problem",
            [
                ("Messy shorthand logs:", "Mechanics log symptoms (HYD, INOP) while fixes name hidden parts."),
                ("Outdated wrong fixes:", "Corrected reports stay active — future mechanics repeat mistakes."),
                ("Generic AI guesses:", "Standard chatbots don't know fleet history and invent report IDs."),
            ],
            C_ACCENT,
            1.78,
        ),
        (
            "Our 3-Part Solution",
            [
                ("Smart Search (Umar):", "Expands shorthand + reranks matches (33% Top-1 / 52% Top-5)."),
                ("Integrity Guard (Shahmeer):", "Catches corrections automatically (85% auto, <1% wrong links)."),
                ("Verified Copilot (Usman):", "Live Gemini + Graph chat with clickable FAA IDs (58× safer)."),
            ],
            C_NAVY,
            1.82,
        ),
        (
            "Delivered Impact (UN SDG 9)",
            [
                ("8 of 9 modules live:", "2,079 real FAA reports running live on Staging + Vercel."),
                ("Honest testing:", "Trained on 2023–2024; evaluated once on unseen 2025 reports."),
            ],
            C_GREEN,
            1.42,
        ),
    ]

    y = 1.26
    for title, items, accent, h in cards:
        add_accent_card(slide, 4.82, y, 8.06, h, title, items, accent=accent, title_size=13.0, body_size=11.5, space_after=6.0)
        y += h + 0.16

    set_notes(
        slide,
        """[TIME: 0:20 - 0:55 | SPEAKER: Usman]
Here is our submitted project poster.
In real aviation hangars, mechanics face three problems: shorthand symptom logs don't match part names, older wrong diagnoses sit alongside newer corrections, and generic LLMs hallucinate citations.
Halite solves all three with a self-correcting Knowledge Graph across three verticals: Umar's upgraded search, Shahmeer's automated conflict guard with human review, and my verified Gemini copilot that cites clickable FAA records and warns against superseded false leads.
We've delivered 8 of 9 modules live aligned to UN SDG 9, tested honestly on unseen 2025 FAA data.""",
    )


# ---------------------------------------------------------------------------
# Slide 3: Verbal Mid-Evaluation Feedback & Actions (CLO6: 10%)
# ---------------------------------------------------------------------------
def build_slide_03_feedback(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide, 3,
        "2. Mid Evaluation Feedback & Actions  |  CLO6: Mid/Proposal Actions Addressed (10% Marks)",
        "Verbal Mid-I Feedback → Verified Final Fixes",
        "Six verbal improvement points from Mid-I directly resolved and proven in our live Final build",
    )

    headers = ["#", "Verbal Mid-I Feedback", "Action Taken in Final", "Owner", "Verified Result"]
    rows = [
        ("1", "Search misses mechanic shorthand & symptom-to-part gaps", "Added shorthand dictionary + Top-50 cross-encoder reranker", "Umar", "✓ 2025 Top-1: 21% → 33% | Top-5: 52%"),
        ("2", "Mid-I conflict metric is circular; too much manual review", "Built masked M2 bench + calibrated scoring + human safety lock", "Shahmeer", "✓ 85% auto (<1% err) | Queue -81%"),
        ("3", "AI shouldn't guess or stall on slow CPU during chat", "Added safety gate, ID verifier & live Gemini 3.5 + auto-failover", "Usman", "✓ 58× fewer wrong leads | Fast chat"),
        ("4", "Prove zero data leakage on an unseen future year", "Locked 2023 fit / 2024 tune / 2025 unseen test across all teams", "All", "✓ Audited once on locked 2025 data"),
        ("5", "Light Mode looks bland; prep real cases for live demo", "Redesigned Aviation Light Mode + 3 real FAA showcase presets", "Shahmeer /\nUsman", "✓ 360× faster Home | Saved live demo"),
        ("6", "Show clear ownership, module testing & real CI/CD", "Enforced 3 verticals, >=80% CI test gate & Staging/Vercel CD", "All", "✓ 1,065+ pytest (81%) + 359 Vitest"),
    ]
    col_widths = [0.52, 3.45, 3.70, 1.18, 3.58]

    tbl = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(0.45), Inches(1.28), Inches(sum(col_widths)), Inches(4.80)).table
    style_table(tbl, headers, rows, col_widths, header_font_size=10.2, body_font_size=9.8, status_col=4, bold_cols=(0, 3))

    add_callout_bar(
        slide, 0.45, 6.28, 12.43, 0.62,
        "ALL 6 AREAS CLOSED",
        "Proposal approved (24.83/30). Every verbal Mid-I action above is backed by automated tests, 2025 benchmarks, and live deployment.",
        accent=C_GREEN, soft=C_GREEN_BG,
    )

    set_notes(
        slide,
        """[TIME: 0:55 - 1:40 | SPEAKER: Usman]
Our Mid-I feedback was given verbally, so we logged every recommendation and resolved all 6 in this final release:
1. Search missed mechanic shorthand like HYD and INOP — Umar added abbreviation expansion and a cross-encoder reranker, jumping unseen 2025 Top-1 from 21% to 33% and Top-5 to 52%.
2. Our Mid-I conflict metric was circular — Shahmeer built a citation-masked benchmark with calibrated scoring, automating 85% of cases at under 1% wrong links and cutting live supervisor queue backlog by 81%.
3. To prevent AI hallucinations and slow CPU waits, I added a strict safety gate (58x fewer wrong answers), real-time FAA ID checking, and fast live Gemini 3.5 chat with automatic failover.
4-6. We locked a strict zero-leakage 2025 test year, upgraded Light Mode with one-click real FAA demo cases, and enforced an 80%+ CI coverage gate with live auto-deployment.""",
    )


# ---------------------------------------------------------------------------
# Slide 4: Iteration Plan & Scope Progress (CLO4: 25%)
# ---------------------------------------------------------------------------
def build_slide_04_iteration_plan(prs: Presentation) -> None:
    fill_slide_04_iteration_plan(prs.slides.add_slide(prs.slide_layouts[6]))


def fill_slide_04_iteration_plan(slide) -> None:
    add_chrome(
        slide, 4,
        "3. Iteration Plan & Scope  |  CLO4: Implementation Progress vs Scope (25% Marks)",
        "Four-Iteration Roadmap & Vertical Ownership",
        "8 of 9 approved modules delivered: 5 complete, 3 working slices, 1 moved to FYP-2  ·  27 of 35 requirements met",
    )

    stages = [
        ("Proposal", "Sep 2026", "• Approved 24.83 / 30\n• 9-module blueprint", C_MUTED, C_WHITE, "DONE"),
        ("Iter 1 (Mid-I)", "Oct 2026", "• Live Neo4j + React\n• First working stack", C_NAVY, C_WHITE, "DONE"),
        ("Iter 2 (Final)", "Dec 2026", "• 8/9 modules live\n• 2025 benches + Gemini", C_ACCENT, C_ACCENT_SOFT, "CURRENT"),
        ("Iter 3–4 (FYP-2)", "Spring 2027", "• M07 Academy\n• Causal links (>70% Top-5)", C_BODY, C_WHITE, "NEXT"),
    ]
    for idx, (st, dt, desc, accent, bg, badge) in enumerate(stages):
        x = 0.45 + idx * 3.16
        w = 2.94
        add_rect(
            slide, x, 1.28, w, 1.80,
            fill_color=bg, border_color=accent, border_pt=1.6 if idx == 2 else 0.85,
            rounded=True, radius=CARD_RADIUS, shadow=True,
        )
        add_rect(slide, x + 0.14, 1.40, 0.55, 0.045, fill_color=accent, border_color=None, rounded=True, radius=0.5)
        add_textbox(slide, x + 0.14, 1.52, 1.70, 0.28, st, font_name=FONT_HEAD, font_size=12.0, bold=True, color=C_INK)
        p_bg = C_ACCENT if idx == 2 else (C_GREEN if badge == "DONE" else C_BORDER)
        p_fg = C_WHITE if idx <= 2 else C_BODY
        add_pill(slide, x + 1.92, 1.50, 0.88, 0.26, badge, p_bg, p_fg, font_size=8.2)
        add_textbox(slide, x + 0.14, 1.88, w - 0.28, 0.22, dt, font_name=FONT_MONO, font_size=9.5, bold=True, color=accent)
        add_textbox(slide, x + 0.14, 2.16, w - 0.28, 0.80, desc, font_name=FONT_BODY, font_size=11.0, color=C_BODY, line_spacing=1.28)
        if idx < 3:
            add_arrow_badge(slide, x + w + 0.03, 2.00, 0.16, 0.24, "right", C_ACCENT)

    add_rect(
        slide, 0.45, 3.28, 12.43, 0.92,
        fill_color=C_WHITE, border_color=C_BORDER_SOFT, border_pt=0.75,
        rounded=True, radius=CARD_RADIUS, shadow=True,
    )
    add_rect(slide, 0.57, 3.42, 0.06, 0.64, fill_color=C_GREEN, border_color=None, rounded=True, radius=0.5)
    add_pill(slide, 0.78, 3.52, 2.20, 0.40, "8 / 9 MODULES (89%)", C_GREEN, C_WHITE, font_size=10.5)
    add_textbox(
        slide, 3.18, 3.40, 9.50, 0.70,
        "Complete (5):  M01 Identity  ·  M02 Assets & History  ·  M03 Knowledge Graph  ·  M04 Investigations  ·  M05 Record Integrity\nSlices (3):  M06 Intake  ·  M08 Fleet Analytics  ·  M09 Admin & Ops    |    FYP-2 (1):  M07 Technician Academy",
        font_name=FONT_BODY, font_size=11.2, color=C_INK, line_spacing=1.32, valign=MSO_ANCHOR.MIDDLE,
    )

    verticals = [
        ("V1: Search & Graph", "Muhammad Umar", ROLE_V1, [
            ("Owns:", "Search engine, Graph Explorer & Eval Lab."),
            ("Delivered:", "33% Top-1 / 52% Top-5 (<300 ms)."),
            ("FYP-2:", "Symptom-to-part graph links."),
        ]),
        ("V2: Integrity & UI", "Shahmeer Atif", ROLE_V2, [
            ("Owns:", "Conflict guard, Review Queue & App UI."),
            ("Delivered:", "85% auto (<1% err) & Light Mode."),
            ("FYP-2:", "Push review load below 10%."),
        ]),
        ("V3: AI Copilot & CI/CD", "Muhammad Usman", ROLE_V3, [
            ("Owns:", "Live Copilot, safety gate & CI/CD."),
            ("Delivered:", "Live Gemini 3.5 + 58× safer gate."),
            ("FYP-2:", "Raise safe answer rate to 35–50%."),
        ]),
    ]
    for idx, (vt, owner, accent, items) in enumerate(verticals):
        x = 0.45 + idx * 4.21
        w = 4.01
        add_rect(
            slide, x, 4.42, w, 2.48,
            fill_color=C_WHITE, border_color=C_BORDER_SOFT, border_pt=0.75,
            rounded=True, radius=CARD_RADIUS, shadow=True,
        )
        add_rect(slide, x + 0.16, 4.56, 0.55, 0.05, fill_color=accent, border_color=None, rounded=True, radius=0.5)
        add_textbox(slide, x + 0.16, 4.68, w - 0.32, 0.28, vt, font_name=FONT_HEAD, font_size=12.5, bold=True, color=C_INK)
        add_textbox(slide, x + 0.16, 4.98, w - 0.32, 0.24, owner, font_name=FONT_MONO, font_size=10.0, bold=True, color=accent)
        add_bullets(slide, x + 0.16, 5.30, w - 0.32, 1.48, items, font_size=11.0, space_after=6.5, bullet_color=accent)

    set_notes(
        slide,
        """[TIME: 1:40 - 2:20 | SPEAKER: Shahmeer]  (CLO4: progress against approved scope)
Our proposal was approved with 9 modules and 35 requirements. Here's where we stand against that scope.
(Timeline) We built it in iterations: approved in September, our first working system at Mid-I in October, and now the final build in December.
(Green bar) Today, 5 modules are complete and 3 are working first versions. One, technician training, moves to FYP-2, because it needs a study with real technicians.
In requirements: at Mid-I we had met 16 of 35. Now we've met 27. 4 are partial, and the 4 that are left all belong to that training module.
(Cards) Each of us owns one part from start to finish, from the database to the screens, with its own tests. Umar owns search, I own record integrity and the interface, and Usman owns the AI copilot and deployment.
Next, here's how it all fits together.
IF ASKED what's partial: PDF upload, analytics export, AI field extraction, and keeping each organisation's data separate inside the graph.""",
    )


# ---------------------------------------------------------------------------
# Slide 5: Architecture (CLO3: 10%)
# ---------------------------------------------------------------------------
def build_slide_05_architecture(prs: Presentation) -> None:
    fill_slide_05_architecture(prs.slides.add_slide(prs.slide_layouts[6]))


def fill_slide_05_architecture(slide) -> None:
    add_chrome(
        slide, 5,
        "4. Design Evolution & Architecture  |  CLO3: Design Evolution & Artefacts (10% Marks)",
        "Clean Four-Layer Architecture — Built for Speed & Safety",
        "Visual blueprint showing how Halite separates deterministic rules, dual AI models, and dual databases",
    )

    c1_x, c1_w = 0.45, 2.55
    add_rect(slide, c1_x, 1.24, c1_w, 4.30, fill_color=C_WHITE, border_color=C_BORDER_SOFT, border_pt=0.85, rounded=True, radius=CARD_RADIUS, shadow=True)
    add_rect(slide, c1_x + 0.16, 1.38, 0.55, 0.05, fill_color=C_NAVY, border_color=None, rounded=True, radius=0.5)
    add_textbox(slide, c1_x + 0.16, 1.50, c1_w - 0.32, 0.28, "1. WEB APP (VERCEL)", font_name=FONT_HEAD, font_size=10.5, bold=True, color=C_NAVY, align=PP_ALIGN.LEFT)

    ui_boxes = [
        ("AI Investigation Studio", "Multi-turn chat + citations", C_SKY, C_NAVY),
        ("Review Queue & Intake", "Add reports, review unsure links", C_ACCENT_SOFT, C_ACCENT),
        ("Graph & Eval Lab", "Interactive 3D fleet map", C_GREEN_BG, C_GREEN),
        ("Role-Based Access", "Tech / Supervisor / Admin", C_BG, C_BODY),
    ]
    for i, (t, s, bg, col) in enumerate(ui_boxes):
        by = 1.90 + i * 0.86
        add_rect(slide, c1_x + 0.14, by, c1_w - 0.28, 0.72, fill_color=bg, border_color=None, border_pt=0.0, rounded=True, radius=SOFT_RADIUS)
        add_rect(slide, c1_x + 0.22, by + 0.14, 0.045, 0.44, fill_color=col, border_color=None, rounded=True, radius=0.5)
        add_textbox(slide, c1_x + 0.34, by + 0.08, c1_w - 0.56, 0.26, t, font_name=FONT_HEAD, font_size=9.8, bold=True, color=C_INK, align=PP_ALIGN.LEFT)
        add_textbox(slide, c1_x + 0.34, by + 0.36, c1_w - 0.56, 0.26, s, font_name=FONT_BODY, font_size=8.8, color=C_BODY, align=PP_ALIGN.LEFT)

    add_arrow_badge(slide, 3.08, 3.20, 0.30, 0.32, "right", C_ACCENT)

    c2_x, c2_w = 3.46, 3.35
    add_rect(slide, c2_x, 1.24, c2_w, 4.30, fill_color=C_WHITE, border_color=C_BORDER_SOFT, border_pt=0.85, rounded=True, radius=CARD_RADIUS, shadow=True)
    add_rect(slide, c2_x + 0.16, 1.38, 0.55, 0.05, fill_color=C_NAVY_DEEP, border_color=None, rounded=True, radius=0.5)
    add_textbox(slide, c2_x + 0.16, 1.50, c2_w - 0.32, 0.28, "2. DETERMINISTIC CORE (FASTAPI)", font_name=FONT_HEAD, font_size=10.0, bold=True, color=C_NAVY_DEEP, align=PP_ALIGN.LEFT)

    core_boxes = [
        ("V1  Smart Search (hybrid_v2)", "Shorthand expansion + Top-50 reranker\nNever delegates ranking to an LLM", ROLE_V1),
        ("V2  Record Integrity Guard", "Direct-reference rule + learned score\nUnsure or contradicts → review queue", ROLE_V2),
        ("V3  Copilot Safety Engine", "Answer / Ask / Abstain + ID verifier\nFlags mistyped citations [UNVERIFIED]", ROLE_V3),
    ]
    for i, (t, s, col) in enumerate(core_boxes):
        by = 1.90 + i * 1.16
        add_rect(slide, c2_x + 0.16, by, c2_w - 0.32, 1.00, fill_color=C_BG, border_color=None, border_pt=0.0, rounded=True, radius=SOFT_RADIUS)
        add_rect(slide, c2_x + 0.26, by + 0.14, 0.055, 0.72, fill_color=col, border_color=None, rounded=True, radius=0.5)
        add_textbox(slide, c2_x + 0.40, by + 0.10, c2_w - 0.60, 0.26, t, font_name=FONT_HEAD, font_size=10.2, bold=True, color=col)
        add_textbox(slide, c2_x + 0.40, by + 0.40, c2_w - 0.60, 0.56, s, font_name=FONT_BODY, font_size=9.2, color=C_BODY, line_spacing=1.2)

    add_arrow_badge(slide, 6.89, 2.30, 0.30, 0.28, "right", C_TEAL)
    add_arrow_badge(slide, 6.89, 4.10, 0.30, 0.28, "right", C_NAVY)

    c3_x, c3_w = 7.28, 2.65
    add_rect(slide, c3_x, 1.24, c3_w, 2.10, fill_color=C_WHITE, border_color=C_BORDER_SOFT, border_pt=0.85, rounded=True, radius=CARD_RADIUS, shadow=True)
    add_rect(slide, c3_x + 0.16, 1.38, 0.55, 0.05, fill_color=C_TEAL, border_color=None, rounded=True, radius=0.5)
    add_textbox(slide, c3_x + 0.16, 1.50, c3_w - 0.32, 0.26, "3A. DUAL AI RUNTIME", font_name=FONT_HEAD, font_size=10.0, bold=True, color=C_TEAL, align=PP_ALIGN.LEFT)

    add_rect(slide, c3_x + 0.14, 1.84, c3_w - 0.28, 0.62, fill_color=C_TEAL_SOFT, border_color=None, border_pt=0.0, rounded=True, radius=SOFT_RADIUS)
    add_textbox(slide, c3_x + 0.22, 1.90, c3_w - 0.44, 0.24, "Gemini 3.5 Flash-Lite", font_name=FONT_HEAD, font_size=10.0, bold=True, color=C_TEAL, align=PP_ALIGN.CENTER)
    add_textbox(slide, c3_x + 0.22, 2.14, c3_w - 0.44, 0.24, "Fast live chat + auto-failover", font_name=FONT_BODY, font_size=8.8, color=C_BODY, align=PP_ALIGN.CENTER)

    add_rect(slide, c3_x + 0.14, 2.54, c3_w - 0.28, 0.62, fill_color=C_BG, border_color=None, border_pt=0.0, rounded=True, radius=SOFT_RADIUS)
    add_textbox(slide, c3_x + 0.22, 2.60, c3_w - 0.44, 0.24, "Local Ollama (phi4-mini)", font_name=FONT_HEAD, font_size=10.0, bold=True, color=C_INK, align=PP_ALIGN.CENTER)
    add_textbox(slide, c3_x + 0.22, 2.84, c3_w - 0.44, 0.24, "Checks new vs older reports", font_name=FONT_BODY, font_size=8.8, color=C_BODY, align=PP_ALIGN.CENTER)

    add_rect(slide, c3_x, 3.50, c3_w, 2.04, fill_color=C_WHITE, border_color=C_BORDER_SOFT, border_pt=0.85, rounded=True, radius=CARD_RADIUS, shadow=True)
    add_rect(slide, c3_x + 0.16, 3.64, 0.55, 0.05, fill_color=C_GREEN, border_color=None, rounded=True, radius=0.5)
    add_textbox(slide, c3_x + 0.16, 3.76, c3_w - 0.32, 0.26, "3B. SAFETY & BACKUP", font_name=FONT_HEAD, font_size=10.0, bold=True, color=C_GREEN, align=PP_ALIGN.LEFT)
    add_bullets(
        slide, c3_x + 0.14, 4.10, c3_w - 0.28, 1.30,
        [
            ("Instant Graph Mode:", "<0.5s backup if AI offline."),
            ("Zero Leakage:", "Strict 2023/24/25 cutoff."),
            ("360× Speedup:", "Home load 1.1 MB → 3 KB."),
        ],
        font_size=9.5, space_after=5.0, bullet_color=C_GREEN,
    )

    add_arrow_badge(slide, 10.01, 3.20, 0.28, 0.32, "right", C_ACCENT)

    c4_x, c4_w = 10.37, 2.51
    add_rect(slide, c4_x, 1.24, c4_w, 4.30, fill_color=C_WHITE, border_color=C_BORDER_SOFT, border_pt=0.85, rounded=True, radius=CARD_RADIUS, shadow=True)
    add_rect(slide, c4_x + 0.16, 1.38, 0.55, 0.05, fill_color=C_ACCENT, border_color=None, rounded=True, radius=0.5)
    add_textbox(slide, c4_x + 0.16, 1.50, c4_w - 0.32, 0.28, "4. DUAL DATA STORES", font_name=FONT_HEAD, font_size=10.2, bold=True, color=C_ACCENT, align=PP_ALIGN.LEFT)

    add_rect(slide, c4_x + 0.14, 1.84, c4_w - 0.28, 1.62, fill_color=C_BG, border_color=None, border_pt=0.0, rounded=True, radius=SOFT_RADIUS)
    add_textbox(slide, c4_x + 0.20, 1.94, c4_w - 0.40, 0.28, "Neo4j Aura Graph", font_name=FONT_HEAD, font_size=11.0, bold=True, color=C_ACCENT, align=PP_ALIGN.CENTER)
    add_textbox(slide, c4_x + 0.20, 2.28, c4_w - 0.40, 1.08, "• 2,079 FAA Reports\n• 300 Parts & 159 Systems\n• SUPERSEDES chains\n• 8,316 coded FAA fields", font_name=FONT_BODY, font_size=9.5, color=C_BODY, line_spacing=1.22)

    add_rect(slide, c4_x + 0.14, 3.66, c4_w - 0.28, 1.66, fill_color=C_BG, border_color=None, border_pt=0.0, rounded=True, radius=SOFT_RADIUS)
    add_textbox(slide, c4_x + 0.20, 3.76, c4_w - 0.40, 0.28, "PostgreSQL DB", font_name=FONT_HEAD, font_size=11.0, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER)
    add_textbox(slide, c4_x + 0.20, 4.10, c4_w - 0.40, 1.12, "• Users & RBAC Roles\n• Saved Investigations\n• Review Queue Audit\n• Turn Snapshots", font_name=FONT_BODY, font_size=9.5, color=C_BODY, line_spacing=1.22)

    add_rect(slide, 0.45, 5.72, 12.43, 1.18, fill_color=C_WHITE, border_color=C_BORDER_SOFT, border_pt=0.85, rounded=True, radius=CARD_RADIUS, shadow=True)
    add_rect(slide, 0.57, 5.86, 0.06, 0.90, fill_color=C_ACCENT, border_color=None, rounded=True, radius=0.5)
    add_textbox(slide, 0.78, 5.82, 5.0, 0.24, "KEY DESIGN EVOLUTION (MID-I → FINAL)", font_name=FONT_HEAD, font_size=9.5, bold=True, color=C_ACCENT)

    evolutions = [
        ("1. Single LLM → Dual AI Split", "Gemini for live chat; local model checks new vs older reports"),
        ("2. AI-Weighted → Learned Scores", "Rules and learned scores decide; AI is one input"),
        ("3. Outdated Reports Marked", "Newer report linked to the one it replaces"),
    ]
    for idx, (eh, eb) in enumerate(evolutions):
        ex = 0.78 + idx * 4.00
        add_textbox(slide, ex, 6.12, 3.85, 0.24, eh, font_name=FONT_HEAD, font_size=10.2, bold=True, color=C_INK)
        add_textbox(slide, ex, 6.40, 3.85, 0.36, eb, font_name=FONT_BODY, font_size=9.5, color=C_BODY)

    set_notes(
        slide,
        """[TIME: 2:20 - 3:00 | SPEAKER: Shahmeer]  (CLO3: design evolution and updated artefacts)
This is our architecture, left to right: the web app, our backend with the three parts, the AI models, and two databases. Neo4j holds the reports and how they connect; PostgreSQL holds users, saved investigations and the review history.
What matters is how it changed since Mid-I. (Bottom bar) Three changes.
First, at Mid-I one cloud AI did everything, and it was slow and kept hitting limits. Now Gemini handles live chat, and a small local model checks each new report against older ones - the AI's opinion you'll see in my integrity slide.
Second, at Mid-I the AI's opinion carried the most weight in decisions. Now our rules and learned scores decide, and the AI is just one input.
Third, the graph now marks outdated reports: when a newer report replaces an older one, the two are linked and the old one is flagged.
All our design diagrams are updated in chapter 5 of the report: architecture, class model, database schema and flows. Over to Umar.""",
    )


# ---------------------------------------------------------------------------
# Slide 6: V1 Retrieval & Ranking (Umar)
# ---------------------------------------------------------------------------
def build_slide_06_v1_retrieval(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide, 6,
        "4. Current Iteration: Vertical 1 (Umar)  |  CLO4: Scope & Search (25% Marks)",
        "V1: Upgraded Search — Finding the Right Part Faster",
        "Tested once on unseen 2025 FAA reports (n = 141) — zero training leakage",
    )

    kpis = [
        ("33.3%", "Upgraded Top-1 (2025)", "Up from 20.6% (+12.8 pp jump)", ROLE_V1),
        ("51.8%", "Upgraded Top-5 (2025)", "53.2% when grouping synonyms", C_ACCENT),
        ("< 300 ms", "Live Search Speed", "276 ms p95 (500 ms target)", C_GREEN),
    ]
    for i, (val, lbl, sub, col) in enumerate(kpis):
        add_kpi_card(slide, 0.45 + i * 4.21, 1.24, 4.01, 1.12, val, lbl, sub, accent=col, value_size=26.0)

    add_rect(slide, 0.45, 2.52, 8.05, 4.38, fill_color=C_WHITE, border_color=C_BORDER_SOFT, border_pt=0.85, rounded=True, radius=CARD_RADIUS, shadow=True)
    add_textbox(slide, 0.62, 2.60, 7.70, 0.26, "Baseline Progression on Unseen 2025 Data (Before Our B7 Upgrade to 33.3% / 51.8%)", font_name=FONT_HEAD, font_size=10.0, bold=True, color=C_NAVY)
    add_picture_fit(slide, FIG_V1, 0.55, 2.90, 7.85, 3.90)

    add_accent_card(
        slide, 8.70, 2.52, 4.18, 2.24,
        "What Drove the +12.8 pp Jump",
        [
            ("Shorthand Dictionary:", "Expands HYD, INOP, XMTR, APU before search."),
            ("Wider Net + Reranker:", "Grabs Top-50 matches and scores them side-by-side."),
            ("Active First:", "Demotes superseded false leads automatically."),
        ],
        accent=ROLE_V1, title_size=12.0, body_size=11.0, space_after=6.0,
    )
    add_accent_card(
        slide, 8.70, 4.90, 4.18, 2.00,
        "Honest Gap & FYP-2 Goal (>70% Top-5)",
        [
            ("Why not 80% yet?", "57% of misses are symptom vs. root-cause wording."),
            ("FYP-2 Upgrade:", "Merge part synonyms + add symptom→part graph links."),
        ],
        accent=C_ACCENT, title_size=12.0, body_size=11.0, space_after=6.5,
    )

    set_notes(
        slide,
        """[TIME: 3:00 - 3:50 | SPEAKER: Umar]
For Vertical 1, we evaluated our search engine strictly on unseen 2025 FAA reports.
The chart shows our baseline progression up to B5 Hybrid RRF at 20.6% Top-1 and 40.4% Top-5.
After Mid-I, we analyzed 30 errors and saw mechanics write shorthand like HYD or INOP and our candidate pool was too narrow. So we built our upgraded hybrid_v2 (B7) ranker with abbreviation expansion and a Top-50 cross-encoder reranker — jumping unseen 2025 Top-1 accuracy by +12.8 points to 33.3%, and Top-5 to 51.8% (53.2% with synonym matching), all under 300 milliseconds live.
Our honest next goal for FYP-2 is pushing Top-5 above 70% by merging duplicate part names and adding direct symptom-to-part causal links in Neo4j. Back to Shahmeer for V2.""",
    )


# ---------------------------------------------------------------------------
# Slide 7: V2 Record Integrity (Shahmeer)
# ---------------------------------------------------------------------------
def _v2_reliability_bins(key: str) -> tuple[list[tuple[float, float]], float, int]:
    """Non-empty reliability bins (mean score, observed rate) of the rank-1 2025 pairs, with ECE and n."""
    block = json.loads(V2_HELDOUT_2025.read_text())["calibration"][key]["as_staging_scores_them"]
    pts = [(b["mean_p"], b["observed_rate"]) for b in block["reliability"] if b["n"] and b["mean_p"] is not None]
    return pts, block["ece"]["value"], block["n"]


def add_v2_reliability_chart(slide, left: float, top: float, width: float, height: float):
    old_pts, _, _ = _v2_reliability_bins("handweighted")
    new_pts, _, _ = _v2_reliability_bins("logistic")
    data = XyChartData()
    # The series with the most points goes first: LibreOffice drops a first XY series shorter than a later one.
    for name, pts in (("New learned score", new_pts), ("Old hand-set score", old_pts), ("Perfectly honest", [(0.0, 0.0), (1.0, 1.0)])):
        series = data.add_series(name)
        for x, y in pts:
            series.add_data_point(x, y)
    chart = slide.shapes.add_chart(
        XL_CHART_TYPE.XY_SCATTER_LINES, Inches(left), Inches(top), Inches(width), Inches(height), data
    ).chart
    chart.font.name = FONT_BODY
    chart.font.size = Pt(12)
    chart.font.color.rgb = C_BODY
    chart.has_legend = True
    chart.legend.position = XL_LEGEND_POSITION.TOP
    chart.legend.include_in_layout = False
    chart.legend.font.size = Pt(13)
    for series, colour, width_pt, marker in zip(
        chart.plots[0].series, (C_NAVY, C_ACCENT, C_MUTED), (3.0, 3.0, 1.5), (True, True, False)
    ):
        series.smooth = False
        series.format.line.color.rgb = colour
        series.format.line.width = Pt(width_pt)
        if marker:
            series.marker.style = XL_MARKER_STYLE.CIRCLE
            series.marker.size = 9
            series.marker.format.fill.solid()
            series.marker.format.fill.fore_color.rgb = colour
            series.marker.format.line.color.rgb = colour
        else:
            series.marker.style = XL_MARKER_STYLE.NONE
            series.format.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    for axis, title in (
        (chart.category_axis, "How sure the score said it was"),
        (chart.value_axis, "How often it was right"),
    ):
        axis.minimum_scale = 0.0
        axis.maximum_scale = 1.0
        axis.major_unit = 0.25
        axis.tick_labels.number_format = "0%"
        axis.tick_labels.number_format_is_linked = False
        axis.tick_labels.font.size = Pt(12)
        axis.has_major_gridlines = True
        axis.major_gridlines.format.line.color.rgb = C_BORDER
        axis.format.line.color.rgb = C_BORDER
        axis.has_title = True
        axis.axis_title.text_frame.text = title
        run = axis.axis_title.text_frame.paragraphs[0].runs[0]
        run.font.size = Pt(13)
        run.font.bold = True
        run.font.color.rgb = C_INK
    return chart


def add_v2_weights_table(slide, left: float, top: float, width: float) -> None:
    """Old hand-set points next to the learned weights for the same kind of signal (selected rows, not all 19)."""
    model = json.loads(V2_LEARNED_MODEL.read_text())
    learned = dict(zip(model["feature_names"], model["coef"]))
    rows_spec = [
        ("Same incident date", None, "occurrence_gap_zero"),
        ("Text overlap", None, "containment"),
        ('AI says "replaces"', "llm_supersedes", "llm_supersedes"),
        ("Time between reports", "submission_gap_log", "submission_gap_log"),
        ("Same part", "same_part", "same_part"),
        ("More trusted source", "authority", None),
        ("Within 30 days", "within_30_days", None),
    ]
    rows = [
        (label,
         f"{V2_HANDSET_WEIGHTS[old]:.2f}" if old else "\u2014",
         f"{learned[new]:+.2f}".replace("-", "\u2212") if new else "\u2014")
        for label, old, new in rows_spec
    ]
    widths = [width * 0.52, width * 0.24, width * 0.24]
    tbl = slide.shapes.add_table(len(rows) + 1, 3, Inches(left), Inches(top), Inches(width), Inches(0.26 * (len(rows) + 1))).table
    style_table(tbl, ["Signal", "Hand-set", "Learned"], rows, widths, header_font_size=10.0, body_font_size=10.0)
    for r in range(len(rows) + 1):
        tbl.rows[r].height = Inches(0.26)
        for c in range(3):
            set_cell_margins(tbl.cell(r, c), 0.08, 0.08, 0.02, 0.02)
            if c:
                tbl.cell(r, c).text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER


def build_slide_07_v2_integrity(prs: Presentation) -> None:
    fill_slide_07_v2_integrity(prs.slides.add_slide(prs.slide_layouts[6]))


def fill_slide_07_v2_integrity(slide) -> None:
    """Draw slide 7 onto an empty slide (also used by patch_slide_07.py to update the committed deck in place)."""
    add_chrome(
        slide, 7,
        "4. Current Iteration: Vertical 2 (Shahmeer)  |  CLO4: Scope & Record Integrity",
        "V2: Keeping Aircraft History Honest Automatically",
        "A learned confidence score handles 85% of cases on its own and sends only the unsure ones to the review queue",
    )

    kpis = [
        ("85.2%", "Handled Automatically", "Only 14.8% go to the review queue (2025 test)", ROLE_V2),
        ("0.8%", "Wrong-Link Rate", "3 of 363 unrelated pairs (2025 test)", C_GREEN),
        ("446 \u2192 84", "Review Queue on Live System (-81.2%)", "2,079 live reports: old score vs new (trial run)", ROLE_V1),
    ]
    for i, (val, lbl, sub, col) in enumerate(kpis):
        add_kpi_card(slide, 0.45 + i * 4.21, 1.24, 4.01, 1.12, val, lbl, sub, accent=col, value_size=26.0)

    _, old_ece, n_pairs = _v2_reliability_bins("handweighted")
    _, new_ece, _ = _v2_reliability_bins("logistic")
    add_rect(slide, 0.45, 2.52, 7.70, 4.42, fill_color=C_WHITE, border_color=C_BORDER_SOFT, border_pt=0.85, rounded=True, radius=CARD_RADIUS, shadow=True)
    add_textbox(slide, 0.65, 2.60, 7.30, 0.30, "When the score says it's sure, is it right?", font_name=FONT_HEAD, font_size=14.0, bold=True, color=C_NAVY)
    add_v2_reliability_chart(slide, 0.58, 2.92, 7.45, 3.62)
    add_textbox(
        slide, 0.65, 6.56, 7.30, 0.30,
        f"2025 test data ({n_pairs} reports).  Gap from the honest line: old {old_ece:.1%} \u2192 new {new_ece:.1%}",
        font_name=FONT_BODY, font_size=11.0, bold=True, color=C_BODY,
    )

    add_accent_card(
        slide, 8.32, 2.52, 4.56, 1.58,
        "How We Built It",
        [
            ("1. Masked data:", "old report numbers hidden."),
            ("2. Weighted score:", "learned from 2023, not hand-set."),
            ("3. Cutoffs on 2024:", "unsure \u2192 review queue."),
            ("4. Tested on 2025:", "kept aside, run once."),
        ],
        accent=ROLE_V2, title_size=12.0, body_size=10.0, space_after=1.5,
    )

    add_rect(slide, 8.32, 4.22, 4.56, 2.72, fill_color=C_WHITE, border_color=C_BORDER_SOFT, border_pt=0.85, rounded=True, radius=CARD_RADIUS, shadow=True)
    add_textbox(slide, 8.48, 4.28, 4.30, 0.26, "The Weights: Hand-Set vs Learned", font_name=FONT_HEAD, font_size=12.0, bold=True, color=C_NAVY)
    add_v2_weights_table(slide, 8.48, 4.58, 4.24)
    add_textbox(
        slide, 8.48, 6.62, 4.30, 0.26,
        "Different scales: compare the order. Main inputs shown (19 total).",
        font_name=FONT_BODY, font_size=8.8, color=C_MUTED,
    )

    set_notes(
        slide,
        """[TIME: 3:50 - 4:40 | SPEAKER: Shahmeer]
PROBLEM: When a newer repair replaces an older one, the mechanic must know the old one is outdated. Vertical 2 makes Halite link the two automatically.
HOW (point at the right card): First, we masked the data, so Halite can't just read the old report's number. Second, Halite scores each pair with a weighted system - the dates, the wording, and our local AI's opinion each carry a weight. Before, we set those weights by hand, and we gave the AI's opinion the most weight. Now they're learned from past reports, and the data showed the dates and the wording matter most (point at the weights table). Third, we set the cutoffs: if Halite is very sure, it acts alone; if not, the pair goes to the review queue. Finally, we tested it on reports it had never seen.
CHART (trace the dashed line): This chart shows that test - when the score says it's sure, is it right? The dashed line means perfectly honest. Our old hand-set score, in orange, drops to zero on the right: when it was most confident, it was wrong every time. Our new learned score, in blue, stays close to the line, and at the top it's right almost every time.
RESULT (point at the top cards, left to right): On the 2025 test data, Halite handles 85% of cases automatically, with under 1% wrong links. Then we tried it on our live system: it holds 2,079 reports, and the old score had left 446 of them in the review queue. Re-running them through the new score, only 84 needed review. Over to Usman.""",
    )


# ---------------------------------------------------------------------------
# Slide 8: V3 AI Investigations & Safety (Usman)
# ---------------------------------------------------------------------------
def build_slide_08_v3_investigation(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide, 8,
        "4. Current Iteration: Vertical 3 (Usman)  |  CLO4: Scope & AI Copilot",
        "V3: Grounded AI Copilot That Refuses to Guess",
        "Combines strict 2025 safety proof with fast live Gemini 3.5 + Knowledge Graph chat",
    )

    kpis = [
        ("58× Safer", "Wrong Suggestions Cut", "74.5% → 1.3% on unseen 2025", ROLE_V3),
        ("71.4%", "Accuracy When Answering", "Admits uncertainty when weak", C_GREEN),
        ("Live Gemini 3.5", "Interactive Graph Chat", "Fast replies + 503 auto-failover", C_ACCENT),
    ]
    for i, (val, lbl, sub, col) in enumerate(kpis):
        add_kpi_card(slide, 0.45 + i * 4.21, 1.24, 4.01, 1.12, val, lbl, sub, accent=col, value_size=25.0)

    add_rect(slide, 0.45, 2.52, 4.45, 3.36, fill_color=C_WHITE, border_color=C_BORDER_SOFT, border_pt=0.85, rounded=True, radius=CARD_RADIUS, shadow=True)
    add_textbox(slide, 0.60, 2.58, 4.15, 0.24, "2025 Safety Gate: Answer vs. Abstain", font_name=FONT_HEAD, font_size=10.0, bold=True, color=C_NAVY)
    add_picture_fit(slide, FIG_V3_P1, 0.53, 2.86, 4.29, 2.92)

    add_rect(slide, 5.06, 2.52, 4.45, 3.36, fill_color=C_WHITE, border_color=C_BORDER_SOFT, border_pt=0.85, rounded=True, radius=CARD_RADIUS, shadow=True)
    add_textbox(slide, 5.21, 2.58, 4.15, 0.24, "Smart Follow-Up Questions (+8.9 pp)", font_name=FONT_HEAD, font_size=10.0, bold=True, color=C_NAVY)
    add_picture_fit(slide, FIG_V3_P2, 5.14, 2.86, 4.29, 2.92)

    add_accent_card(
        slide, 9.68, 2.52, 3.20, 3.36,
        "Live Copilot Features",
        [
            ("Clickable Proof:", "Every FAA ID opens highlighted source text."),
            ("False-Lead Alerts:", "Warns against superseded repairs."),
            ("Zero Fake IDs:", "Mistyped IDs auto-stamped Unverified."),
            ("Instant Backup:", "<0.5s offline Graph Mode."),
        ],
        accent=ROLE_V3, title_size=12.0, body_size=10.6, space_after=6.5,
    )

    add_callout_bar(
        slide, 0.45, 6.04, 12.43, 0.86,
        "LIVE + FYP-2 GOAL",
        "Live Today:  All 2,079 records backfilled (8,316 coded fields) + verified 3-turn Gemini chat on 813SK.\nFYP-2 Goal:  Connect upgraded B7 search into the safety gate to raise confident answer coverage from 4.5% → 35–50%.",
        accent=C_NAVY, soft=C_SKY, pill_fg=C_WHITE,
    )

    set_notes(
        slide,
        """[TIME: 4:40 - 5:30 | SPEAKER: Usman]
For Vertical 3, our goal is an AI copilot that helps mechanics without ever making things up.
On the left chart, our strict safety gate on unseen 2025 cases cuts wrong suggestions 58-fold — from 74.5% down to 1.3% — while achieving 71.4% accuracy whenever it commits to an answer. On the right, our smart follow-up questions beat random questions by nearly 9 percentage points.
Because the older baseline search missed many parts, the strict gate only answered 4.5% of cases — so our top FYP-2 goal is wiring Umar's newly upgraded search into this gate to reach 35–50% coverage at the same 1–2% safety level.
In the live app today, Gemini 3.5 Flash-Lite gives fast multi-turn answers backed by clickable FAA citations, superseded warnings, and a sub-second Instant Graph backup mode.""",
    )


# ---------------------------------------------------------------------------
# Slide 9: Testing, Code Quality & Modularity
# ---------------------------------------------------------------------------
def build_slide_09_cicd_testing(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide, 9,
        "4. Testing, Quality & Modularity  |  CLO4: Testing (10%) + Code Quality & Modularity (10%)",
        "Automated Testing, Modular Design & Live CI/CD",
        "Every code change passes automated quality, coverage, and real-database checks before going live",
    )

    add_rect(slide, 0.45, 1.24, 12.43, 1.68, fill_color=C_WHITE, border_color=C_BORDER_SOFT, border_pt=0.85, rounded=True, radius=CARD_RADIUS, shadow=True)
    add_textbox(slide, 0.65, 1.32, 10.0, 0.24, "AUTOMATED GITHUB ACTIONS PIPELINE  (LIVE ON EVERY PULL REQUEST)", font_name=FONT_HEAD, font_size=9.5, bold=True, color=C_NAVY)

    steps = [
        ("1. Pull Request", "Vertical review\n& Ruff lint", C_BODY),
        ("2. Backend Tests", "1,065+ Pytest\n>= 80% cov gate", C_NAVY),
        ("3. Frontend Build", "359 Vitest tests\n+ Vite bundle", C_TEAL),
        ("4. Real-DB Smoke", "Docker Neo4j + PG\n+ Playwright E2E", C_ACCENT),
        ("5. Auto-Deploy", "Staging VM + Vercel\n+ /health check", C_GREEN),
    ]
    for i, (st, sd, col) in enumerate(steps):
        sx = 0.65 + i * 2.46
        sw = 2.18
        add_rect(slide, sx, 1.66, sw, 1.08, fill_color=C_BG, border_color=None, border_pt=0.0, rounded=True, radius=SOFT_RADIUS)
        add_rect(slide, sx + 0.14, 1.76, 0.45, 0.045, fill_color=col, border_color=None, rounded=True, radius=0.5)
        add_textbox(slide, sx + 0.14, 1.86, sw - 0.28, 0.24, st, font_name=FONT_HEAD, font_size=10.0, bold=True, color=col, align=PP_ALIGN.LEFT)
        add_textbox(slide, sx + 0.14, 2.14, sw - 0.28, 0.50, sd, font_name=FONT_BODY, font_size=9.6, color=C_INK, align=PP_ALIGN.LEFT, line_spacing=1.2)
        if i < 4:
            add_arrow_badge(slide, sx + sw + 0.05, 2.08, 0.18, 0.22, "right", C_ACCENT)

    kpis = [
        ("1,065+", "Backend Tests", "81.4% coverage (CI fails <80%)", C_GREEN),
        ("359", "Frontend Tests", "44 UI suites + Chromium E2E", C_NAVY),
        ("339", "Verified Commits", "Balanced across all 3 owners", C_ACCENT),
        ("Zero-Leak", "Automated Guards", "Blocks test-year & pkg drift", C_TEAL),
    ]
    for i, (val, lbl, sub, col) in enumerate(kpis):
        add_kpi_card(slide, 0.45 + i * 3.16, 3.12, 2.95, 1.18, val, lbl, sub, accent=col, value_size=24.0)

    add_accent_card(
        slide, 0.45, 4.50, 6.08, 2.40,
        "Module Testing Rigor (CLO4 — 10% Marks)",
        [
            ("All 9 Modules Covered:", "Unit, API, database, and UI tests run on every PR."),
            ("Real Database Smoke:", "Spins up live Neo4j + PostgreSQL in Docker to test real queries."),
            ("Live Smoke Verification:", "Deploy automatically checks /api/health & live Gemini response."),
        ],
        accent=C_GREEN, title_size=12.0, body_size=11.0, space_after=7.0,
    )
    add_accent_card(
        slide, 6.80, 4.50, 6.08, 2.40,
        "Code Quality, Modularity & Integration (CLO4 — 10% Marks)",
        [
            ("Clean Vertical Ports:", "Search, Integrity, and Copilot stay isolated — zero spaghetti coupling."),
            ("Strict Quality Gates:", "Automated linting + unpinned dependency rejection on every push."),
            ("Production Ready:", "Live HTTPS API + Vercel frontend deployed cleanly from main."),
        ],
        accent=C_NAVY, title_size=12.0, body_size=11.0, space_after=7.0,
    )

    set_notes(
        slide,
        """[TIME: 5:30 - 6:05 | SPEAKER: Usman]
Addressing Testing (10%) and Code Quality & Modularity (10%) — 20% of the rubric:
Every change passes through our 5-stage GitHub Actions pipeline: linting, 1,065+ backend tests enforced above an 80% coverage gate (currently 81.4%), 359 frontend Vitest tests, a full Docker smoke test with real Neo4j and PostgreSQL plus Playwright browser checks, and automated deployment to our staging server and Vercel.
Our codebase is cleanly modularized into three isolated verticals with 339 verified commits across the team, and every deploy automatically confirms live database and Gemini health before going live.""",
    )


# ---------------------------------------------------------------------------
# Slide 10: Official Handbook Form 10
# ---------------------------------------------------------------------------
def build_slide_10_form10(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide, 10,
        "5. Official Handbook Form 10  |  Panel Action Register",
        "Form 10: Action Register & Resolution Status",
        "Supervisor-signed register tracking every proposal, verbal Mid-I, and FYP-2 carry-forward action",
    )

    headers = ["ID", "Source", "Action Summary", "Owner", "Status"]
    rows = [
        ("MID-001 / FB-01..06", "Proposal / Mid-I", "Proposal approved (24.83/30); all 6 verbal Mid-I improvements closed", "All", "✓ Done"),
        ("CHG-001", "Architecture", "Split into 3 isolated end-to-end verticals with dedicated tests", "All", "✓ Done"),
        ("CHG-002 / 005", "Search (V1)", "Locked 3-year FAA split + upgraded hybrid_v2 (33% Top-1 / 52% Top-5)", "Umar", "✓ Done"),
        ("CHG-003", "Integrity (V2)", "Citation-masked M2 bench + L2 calibration (85% auto, 0.8% wrong links)", "Shahmeer", "✓ Done"),
        ("CHG-004 / 006", "Copilot (V3)", "Safety gate (58× safer), live Gemini 3.5 chat + Aviation Light Mode", "Usman / All", "✓ Done"),
        ("INT-001..007 / OPEN-002", "Hardening", "CI >=80% gate, 360× Home speedup, live 2,079 backfill & queue -81%", "All", "✓ Done"),
        ("OPEN-001 / OPEN-003", "FYP-2 Plan", "Full-fleet causal graph links (>70% Top-5) + human audit spot-checks", "All", "Open (FYP-2)"),
    ]
    col_widths = [2.05, 1.55, 5.95, 1.38, 1.50]

    tbl = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(0.45), Inches(1.28), Inches(sum(col_widths)), Inches(4.80)).table
    style_table(tbl, headers, rows, col_widths, header_font_size=10.2, body_font_size=10.0, status_col=4, bold_cols=(0,))

    add_callout_bar(
        slide, 0.45, 6.28, 12.43, 0.62,
        "14 OF 17 DONE",
        "14 of 17 register items DONE  ·  2 transparent FYP-2 targets (causal graph links & human spot-checks)  ·  Supervisor-signed in Report Appendix A.",
        accent=C_GREEN, soft=C_GREEN_BG,
    )

    set_notes(
        slide,
        """[TIME: 6:05 - 6:30 | SPEAKER: Umar]
Slide 10 summarizes our supervisor-signed Form 10 Action Register from Report Appendix A.
14 of 17 tracked items are completed — including all 6 verbal Mid-I actions, our live 2,079-record backfill, and our CI/CD quality gates — with just two clear FYP-2 items carried forward honestly: scaling causal graph links across the full fleet and human audit spot-checks.""",
    )


# ---------------------------------------------------------------------------
# Slide 11: Form 13 & Responsible GenAI Ownership Defense (CLO5: 5%)
# ---------------------------------------------------------------------------
def build_slide_11_form13(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide, 11,
        "5. Official Handbook Form 13  |  CLO5: Responsible Tool / API / GenAI Defense (5% Marks)",
        "Form 13: Tool & GenAI Disclosure + Live Ownership Defense",
        "Zero Core-replacement tools — AI assists phrasing & dev speed while deterministic student code owns every decision",
    )

    headers = ["Tool / API", "Role in Halite", "Category", "How We Control & Verify It"]
    rows = [
        ("Google Gemini API\n(gemini-3.5-flash-lite)", "Live interactive chat phrasing & symptom extraction", "Support", "Every cited FAA ID verified in Neo4j; mistyped IDs stamped Unverified; <0.5s offline backup"),
        ("Local Ollama\n(phi4-mini)", "Background conflict scanning on staging VM", "Support", "Zero cloud quota cost; rules beat raw LLM; partial/contradicts locked to human review"),
        ("Coding Agents\n(Cursor / Claude / AGY)", "Code scaffolding, UI polish & test drafting", "Core-assist", "Team designed architecture, splits & thresholds; verified by 1,420+ automated tests"),
        ("FastEmbed / Reranker", "Offline semantic & cross-encoder ranking", "Core-assist", "Evaluated once on locked 2025 FAA split with zero-leakage CI guards"),
        ("Core Stack\n(Neo4j, PG, FastAPI, React)", "Graph database, auth/sessions, API & web UI", "Support", "Student-owned dual-store schema, RBAC tenancy & live CI/CD deployment"),
    ]
    col_widths = [2.45, 3.10, 1.45, 5.43]

    tbl = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(0.45), Inches(1.26), Inches(sum(col_widths)), Inches(4.05)).table
    style_table(tbl, headers, rows, col_widths, header_font_size=10.0, body_font_size=9.6, status_col=None, bold_cols=(0, 2))

    add_rect(slide, 0.45, 5.48, 12.43, 1.42, fill_color=C_ACCENT_SOFT, border_color=C_ACCENT, border_pt=0.9, rounded=True, radius=CARD_RADIUS)
    add_textbox(slide, 0.68, 5.56, 11.95, 0.26, "LIVE OWNERSHIP DEFENSE — WHAT EACH STUDENT CAN EXPLAIN OR MODIFY LIVE IN Q&A:", font_name=FONT_HEAD, font_size=10.0, bold=True, color=C_ACCENT_DARK)

    owners = [
        ("Umar (V1)", "Shorthand dictionary, Top-50 reranker weights & Neo4j queries", ROLE_V1),
        ("Shahmeer (V2)", "0.50 checklist vs calibrated cutoffs, partial-supersede lock & UI", ROLE_V2),
        ("Usman (V3)", "Safety gate thresholds, Gemini retry/failover, ID check & CI/CD", ROLE_V3),
    ]
    for i, (who, what, accent) in enumerate(owners):
        ox = 0.68 + i * 4.05
        add_rect(slide, ox, 5.90, 3.85, 0.84, fill_color=C_WHITE, border_color=C_BORDER_SOFT, border_pt=0.75, rounded=True, radius=SOFT_RADIUS, shadow=True)
        add_rect(slide, ox + 0.14, 6.02, 0.45, 0.045, fill_color=accent, border_color=None, rounded=True, radius=0.5)
        add_textbox(slide, ox + 0.14, 6.12, 3.55, 0.22, who, font_name=FONT_HEAD, font_size=10.2, bold=True, color=C_INK)
        add_textbox(slide, ox + 0.14, 6.36, 3.55, 0.34, what, font_name=FONT_BODY, font_size=9.4, color=C_BODY, line_spacing=1.12)

    set_notes(
        slide,
        """[TIME: 6:30 - 7:00 | SPEAKER: Umar]
Slide 11 covers Form 13 and our Responsible GenAI Ownership Defense (CLO5).
We used zero Core-replacement tools. Google Gemini 3.5 Flash-Lite only phrases live interactive answers while our deterministic Neo4j validator checks every citation ID; local Ollama handles background scans; and all core ranking, conflict calibration, and safety decisions are student-owned Python code verified by over 1,420 automated tests.
All three signatures and our supervisor's countersignature are in Report Appendix B, and each of us can explain or modify our vertical live right now.""",
    )


# ---------------------------------------------------------------------------
# Slide 12: Live Demonstration & Backup Plan
# ---------------------------------------------------------------------------
def build_slide_12_live_demo(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide, 12,
        "6. Live Demonstration  |  CLO4: Live Demo (15%) & CLO6: Presentation / Q&A (5%)",
        "Live Product Walkthrough — 3 Quick Acts",
        "Real FAA aircraft cases (813SK / 508AE / 860NW) running live on https://halite-mu.vercel.app",
    )

    acts = [
        ("ACT 1  ·  Search & Graph", "Lead: Muhammad Umar", ROLE_V1, [
            ("1. Live Health:", "Show Neo4j (2,079) + Gemini 3.5 live badges."),
            ("2. Asset 813SK:", "View timeline & filter Knowledge Graph."),
            ("3. Search & Eval:", "Run shorthand query + show B7 52% Top-5."),
        ]),
        ("ACT 2  ·  Integrity & Review", "Lead: Shahmeer Atif", ROLE_V2, [
            ("1. Intake & Guard:", "Show new report conflict screening."),
            ("2. Review Queue:", "Compare Old vs. New + partial safety lock."),
            ("3. Atomic Action:", "Resolve conflict + check Fleet Insights."),
        ]),
        ("ACT 3  ·  Live AI Copilot", "Lead: Muhammad Usman", ROLE_V3, [
            ("1. 813SK 3-Turn Chat:", "Show live Gemini + Graph multi-turn case."),
            ("2. Click Citations:", "Open highlighted FAA text + superseded alert."),
            ("3. Backup & Print:", "Show <0.5s Instant Graph Mode + PDF export."),
        ]),
    ]

    for idx, (at, lead, accent, items) in enumerate(acts):
        x = 0.45 + idx * 4.21
        w = 4.01
        add_rect(slide, x, 1.28, w, 3.82, fill_color=C_WHITE, border_color=C_BORDER_SOFT, border_pt=0.85, rounded=True, radius=CARD_RADIUS, shadow=True)
        add_rect(slide, x + 0.18, 1.44, 0.55, 0.05, fill_color=accent, border_color=None, rounded=True, radius=0.5)
        add_textbox(slide, x + 0.18, 1.56, w - 0.36, 0.32, at, font_name=FONT_HEAD, font_size=13.0, bold=True, color=C_INK)
        add_textbox(slide, x + 0.18, 1.92, w - 0.36, 0.26, lead, font_name=FONT_MONO, font_size=10.2, bold=True, color=accent)
        add_bullets(slide, x + 0.18, 2.28, w - 0.36, 2.60, items, font_size=11.5, space_after=11.0, bullet_color=accent, line_spacing=1.20)

    add_rect(slide, 0.45, 5.32, 12.43, 1.58, fill_color=C_WHITE, border_color=C_BORDER_SOFT, border_pt=0.85, rounded=True, radius=CARD_RADIUS, shadow=True)
    add_rect(slide, 0.57, 5.46, 0.06, 1.30, fill_color=C_ACCENT, border_color=None, rounded=True, radius=0.5)
    add_pill(slide, 0.80, 5.52, 2.30, 0.34, "LIVE + BACKUP READY", C_ACCENT, C_WHITE, font_size=9.5)
    add_textbox(slide, 3.28, 5.50, 9.30, 0.36, "Thank You! Switching Now to the Live Demo — Questions Welcome", font_name=FONT_HEAD, font_size=14.0, bold=True, color=C_INK)
    add_textbox(
        slide, 0.80, 6.00, 11.80, 0.76,
        "• Live App: https://halite-mu.vercel.app    |    Saved 3-Turn Case Ready on Aircraft 813SK\n• Double Contingency:  One-click Instant Graph Mode (<0.5s if Wi-Fi/API blips)  +  Pre-recorded offline demo video ready",
        font_name=FONT_MONO, font_size=9.5, color=C_BODY, line_spacing=1.30,
    )

    set_notes(
        slide,
        """[TRANSITION TO LIVE DEMO | ALL SPEAKERS]
Thank you panel — we are right inside the 6-minute mark and ready for our live demonstration over real FAA aircraft (813SK, 508AE, 860NW):
- Act 1 (Umar): Home live badges, Asset 813SK timeline & Knowledge Graph, hybrid_v2 search, and Eval Lab.
- Act 2 (Shahmeer): Intake, Review Queue side-by-side comparison with partial-supersede safety lock, and Fleet Insights.
- Act 3 (Usman): Our live 3-turn Gemini + Knowledge Graph investigation on 813SK, clickable FAA citations, Instant Graph backup toggle, and printable report.
We also have our offline backup demo video ready in case of campus internet interruption. Let's open Chrome!""",
    )


def build_presentation(out_path: Path | None = None) -> Path:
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

    target = out_path or OUTPUT_PPTX
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        prs.save(str(target))
        return target
    except PermissionError:
        alt = target.with_name(target.stem + "-v2" + target.suffix)
        prs.save(str(alt))
        return alt


if __name__ == "__main__":
    out = build_presentation()
    size_mb = out.stat().st_size / (1024 * 1024)
    print(f"Generated {out} ({size_mb:.2f} MB, {TOTAL_SLIDES} slides)")
