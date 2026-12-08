#!/usr/bin/env python3
"""Build the FYP-1 Final Evaluation Presentation Deck for Halite (F26-131).

Generates: docs/fyp1-final/FYP1-FinalPresentation-F26-131-Halite.pptx
Format:    16:9 widescreen (13.333" x 7.5"), 12 clean, scannable pitch slides (~6 min + Live Demo)
Alignment: FAST-NUCES Fall-2026 FYP-1 Final Presentation Evaluation Rubric (100% Marks)
           + Committee Guidelines (6 required sections) + Handbook Forms 4, 5, 10, 13.
"""

from __future__ import annotations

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
FIG_V1 = ASSETS_DIR / "fig_v1_suite_b_2025.png"
FIG_V2_SYS = ASSETS_DIR / "fig_v2_systems_2025.png"
FIG_V2_REL = ASSETS_DIR / "fig_v2_reliability_2025.png"
FIG_V3_P1 = ASSETS_DIR / "fig_v3_frozen_2025_p1.png"
FIG_V3_P2 = ASSETS_DIR / "fig_v3_frozen_2025_p2.png"

# ---------------------------------------------------------------------------
# Brand Palette (Clean Executive Aviation-Blueprint + Volcanic Halite Accent)
# ---------------------------------------------------------------------------
C_OBSIDIAN = RGBColor(0x0F, 0x17, 0x2A)   # Deep slate navy (hero / primary ink)
C_CHARCOAL = RGBColor(0x1E, 0x29, 0x3B)   # Dark elevated card
C_NAVY = RGBColor(0x1B, 0x36, 0x5D)       # Academic navy
C_NAVY_SOFT = RGBColor(0xEF, 0xF6, 0xFF)  # Soft sky tint
C_BLUE = RGBColor(0x1D, 0x4E, 0xD8)       # Blueprint royal blue
C_ORANGE = RGBColor(0xE6, 0x5C, 0x00)     # Signature Halite volcanic orange
C_ORANGE_SOFT = RGBColor(0xFF, 0xF4, 0xEC)
C_ORANGE_DARK = RGBColor(0xB8, 0x47, 0x00)
C_BG_LIGHT = RGBColor(0xF8, 0xFA, 0xFC)   # Crisp airy canvas
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_BORDER = RGBColor(0xE2, 0xE8, 0xF0)
C_BORDER_DARK = RGBColor(0x33, 0x41, 0x55)
C_SLATE = RGBColor(0x33, 0x41, 0x55)      # Clean body ink
C_MUTED = RGBColor(0x64, 0x74, 0x8B)      # Subtle captions / footers
C_GREEN = RGBColor(0x15, 0x80, 0x3D)      # Verified / Done
C_GREEN_BG = RGBColor(0xEC, 0xFD, 0xF5)
C_AMBER = RGBColor(0xB4, 0x53, 0x09)      # Warning / Next
C_AMBER_BG = RGBColor(0xFF, 0xFB, 0xEB)
C_PURPLE = RGBColor(0x6D, 0x28, 0xD9)     # AI / Gemini accent
C_PURPLE_BG = RGBColor(0xF5, 0xF3, 0xFF)
C_ROW_ALT = RGBColor(0xF8, 0xFA, 0xFC)

FONT_HEAD = "Arial"
FONT_BODY = "Calibri"
FONT_MONO = "Consolas"

SLIDE_W = 13.333
SLIDE_H = 7.5
TOTAL_SLIDES = 12


# ---------------------------------------------------------------------------
# Low-level Helpers
# ---------------------------------------------------------------------------
def set_slide_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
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
    border_pt: float = 0.9,
    rounded: bool = False,
    radius: float = 0.05,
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


def add_arrow_badge(slide, left: float, top: float, width: float, height: float, direction: str = "right", color: RGBColor = C_ORANGE):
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
    font_size: float = 12.0,
    space_after: float = 6.5,
    text_color: RGBColor = C_SLATE,
    lead_color: RGBColor = C_OBSIDIAN,
    bullet_color: RGBColor = C_ORANGE,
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
    sh = add_rect(slide, left, top, width, height, fill_color=bg_color, border_color=None, rounded=True, radius=0.4)
    tf = sh.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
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
    value_size: float = 24.0,
):
    add_rect(slide, left, top, width, height, fill_color=C_WHITE, border_color=C_BORDER, border_pt=0.9, rounded=True, radius=0.08)
    add_rect(slide, left, top, width, 0.07, fill_color=accent, border_color=None)
    add_textbox(slide, left + 0.14, top + 0.12, width - 0.28, 0.44, value, font_name=FONT_HEAD, font_size=value_size, bold=True, color=accent)
    add_textbox(slide, left + 0.14, top + 0.54, width - 0.28, 0.26, label, font_name=FONT_HEAD, font_size=10.5, bold=True, color=C_OBSIDIAN)
    if sub:
        add_textbox(slide, left + 0.14, top + 0.78, width - 0.28, max(0.24, height - 0.82), sub, font_name=FONT_BODY, font_size=9.5, color=C_MUTED, line_spacing=1.1)


def add_accent_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    title: str,
    body_items: Sequence[tuple[str, str]],
    accent: RGBColor = C_ORANGE,
    fill: RGBColor = C_WHITE,
    title_size: float = 12.5,
    body_size: float = 11.2,
    space_after: float = 5.5,
):
    add_rect(slide, left, top, width, height, fill_color=fill, border_color=C_BORDER, border_pt=0.9, rounded=True, radius=0.05)
    add_rect(slide, left, top + 0.08, 0.07, height - 0.16, fill_color=accent, border_color=None)
    add_textbox(slide, left + 0.18, top + 0.10, width - 0.26, 0.32, title, font_name=FONT_HEAD, font_size=title_size, bold=True, color=C_OBSIDIAN)
    add_bullets(slide, left + 0.18, top + 0.44, width - 0.26, height - 0.50, body_items, font_size=body_size, space_after=space_after, bullet_color=accent, line_spacing=1.14)


def add_chrome(
    slide,
    slide_num: int,
    section_tag: str,
    title: str,
    subtitle: str,
    speaker_badge: str,
) -> None:
    set_slide_bg(slide, C_BG_LIGHT)
    add_rect(slide, 0.0, 0.0, SLIDE_W, 0.07, fill_color=C_ORANGE, border_color=None)
    add_rect(slide, 0.0, 0.07, SLIDE_W, 0.96, fill_color=C_WHITE, border_color=None)
    add_rect(slide, 0.0, 1.03, SLIDE_W, 0.015, fill_color=C_BORDER, border_color=None)

    add_picture_fit(slide, LOGO_HALITE, 0.36, 0.17, 0.56, 0.68)
    add_textbox(slide, 1.00, 0.13, 9.2, 0.22, section_tag.upper(), font_name=FONT_HEAD, font_size=8.8, bold=True, color=C_ORANGE)
    add_textbox(slide, 1.00, 0.33, 9.4, 0.38, title, font_name=FONT_HEAD, font_size=21.0, bold=True, color=C_OBSIDIAN)
    add_textbox(slide, 1.00, 0.71, 9.6, 0.25, subtitle, font_name=FONT_BODY, font_size=11.0, color=C_MUTED)
    add_pill(slide, 10.65, 0.34, 2.32, 0.34, speaker_badge, C_ORANGE_SOFT, C_ORANGE_DARK, font_size=9.2)

    add_rect(slide, 0.45, 7.08, SLIDE_W - 0.90, 0.012, fill_color=C_BORDER, border_color=None)
    add_textbox(slide, 0.45, 7.13, 9.5, 0.28, "Halite (F26-131)  |  FAST-NUCES Islamabad BS CS  |  FYP-1 Final Presentation", font_name=FONT_BODY, font_size=8.8, color=C_MUTED)
    add_textbox(slide, 11.60, 7.13, 1.28, 0.28, f"{slide_num:02d} / {TOTAL_SLIDES:02d}", font_name=FONT_HEAD, font_size=9.5, bold=True, color=C_NAVY, align=PP_ALIGN.RIGHT)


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
        cell.fill.fore_color.rgb = C_NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        set_cell_margins(cell, 0.08, 0.08, 0.06, 0.06)
        set_cell_border(cell, "1B365D", 6350)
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
            set_cell_border(cell, "E2E8F0", 6350)

            cell_bg = bg
            text_color = C_OBSIDIAN if c_idx in bold_set else C_SLATE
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
# Slide 1: Clean Executive Cover
# ---------------------------------------------------------------------------
def build_slide_01_cover(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, C_OBSIDIAN)

    add_rect(slide, 0.0, 0.0, SLIDE_W, 0.12, fill_color=C_ORANGE, border_color=None)
    add_rect(slide, 8.95, 0.12, 4.383, 7.38, fill_color=C_CHARCOAL, border_color=None)
    add_rect(slide, 8.95, 0.12, 0.05, 7.38, fill_color=C_ORANGE, border_color=None)

    add_pill(slide, 0.70, 0.65, 3.45, 0.38, "FYP-1 FINAL PRESENTATION  |  F26-131", C_ORANGE, C_WHITE, font_size=10.0)
    add_textbox(slide, 0.70, 1.25, 7.80, 1.00, "HALITE", font_name=FONT_HEAD, font_size=56.0, bold=True, color=C_WHITE)
    add_textbox(
        slide, 0.70, 2.25, 7.80, 1.05,
        "AI Maintenance Copilot with a\nSelf-Correcting Knowledge Graph",
        font_name=FONT_HEAD, font_size=26.0, bold=True, color=RGBColor(0xFF, 0xB3, 0x80), line_spacing=1.18,
    )
    add_textbox(
        slide, 0.70, 3.40, 7.60, 0.55,
        "Real FAA aircraft repair history  •  Zero false-lead repeats  •  Verified citations",
        font_name=FONT_BODY, font_size=14.5, color=RGBColor(0xCB, 0xD5, 0xE1),
    )

    add_rect(slide, 0.70, 4.18, 7.60, 0.02, fill_color=C_BORDER_DARK, border_color=None)

    members = [
        ("Muhammad Umar", "23I-0782", "Search & Knowledge Graph"),
        ("Shahmeer Atif", "23I-0711", "Record Integrity & UI"),
        ("Muhammad Usman Al Haq", "23I-0585", "AI Copilot & CI/CD"),
    ]
    for i, (name, roll, role) in enumerate(members):
        x = 0.70 + i * 2.62
        add_rect(slide, x, 4.42, 2.46, 1.22, fill_color=C_CHARCOAL, border_color=C_BORDER_DARK, border_pt=0.9, rounded=True, radius=0.08)
        add_rect(slide, x, 4.42, 2.46, 0.06, fill_color=C_ORANGE, border_color=None)
        add_textbox(slide, x + 0.14, 4.56, 2.20, 0.34, name, font_name=FONT_HEAD, font_size=10.8, bold=True, color=C_WHITE)
        add_textbox(slide, x + 0.14, 4.92, 2.20, 0.24, roll, font_name=FONT_MONO, font_size=10.0, bold=True, color=RGBColor(0xFF, 0x9F, 0x5A))
        add_textbox(slide, x + 0.14, 5.20, 2.20, 0.34, role, font_name=FONT_BODY, font_size=10.0, color=RGBColor(0xCB, 0xD5, 0xE1))

    add_textbox(slide, 0.70, 5.88, 7.80, 0.32, "Supervisor: Syed Muhammad Saad Salman  |  FAST-NUCES Islamabad", font_name=FONT_HEAD, font_size=11.5, bold=True, color=C_WHITE)
    add_textbox(slide, 0.70, 6.26, 7.80, 0.45, "Live App: https://halite-mu.vercel.app   |   December 2026", font_name=FONT_MONO, font_size=10.0, color=RGBColor(0x94, 0xA3, 0xB8))

    add_picture_fit(slide, LOGO_HALITE, 9.72, 0.75, 2.80, 2.40)
    add_rect(slide, 10.42, 3.45, 1.40, 1.40, fill_color=C_WHITE, border_color=C_ORANGE, border_pt=1.5, rounded=True, radius=0.14)
    add_picture_fit(slide, LOGO_FAST, 10.50, 3.53, 1.24, 1.24)

    hero_stats = [
        ("8 / 9 Modules Live", "89% proposal scope delivered"),
        ("2,079 Real FAA Reports", "Live Neo4j + Gemini 3.5 + Ollama"),
        ("1,420+ Automated Tests", "81.4% backend coverage gate"),
    ]
    for idx, (head, desc) in enumerate(hero_stats):
        y = 5.14 + idx * 0.68
        add_rect(slide, 9.28, y, 3.68, 0.56, fill_color=C_OBSIDIAN, border_color=C_BORDER_DARK, border_pt=0.8, rounded=True, radius=0.10)
        add_rect(slide, 9.28, y + 0.08, 0.06, 0.40, fill_color=C_ORANGE, border_color=None)
        add_textbox(slide, 9.46, y + 0.05, 3.38, 0.25, head, font_name=FONT_HEAD, font_size=11.0, bold=True, color=C_WHITE)
        add_textbox(slide, 9.46, y + 0.29, 3.38, 0.22, desc, font_name=FONT_BODY, font_size=9.2, color=RGBColor(0x94, 0xA3, 0xB8))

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
        "Speaker: Usman (0:35)",
    )

    add_rect(slide, 0.45, 1.22, 4.10, 5.68, fill_color=C_WHITE, border_color=C_BORDER, border_pt=1.1, rounded=True, radius=0.03)
    add_picture_fit(slide, FIG_POSTER, 0.52, 1.28, 3.96, 5.56)

    cards = [
        (
            "The Real-World Problem",
            [
                ("Messy shorthand logs:", "Mechanics log symptoms (HYD, INOP) while fixes name hidden parts."),
                ("Outdated wrong fixes:", "Corrected reports stay active — future mechanics repeat mistakes."),
                ("Generic AI guesses:", "Standard chatbots don't know fleet history and invent report IDs."),
            ],
            C_ORANGE,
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

    y = 1.22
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
        "Speaker: Usman (0:45)",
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

    tbl = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(0.45), Inches(1.24), Inches(sum(col_widths)), Inches(4.88)).table
    style_table(tbl, headers, rows, col_widths, header_font_size=10.2, body_font_size=9.8, status_col=4, bold_cols=(0, 3))

    add_rect(slide, 0.45, 6.28, 12.43, 0.62, fill_color=C_GREEN_BG, border_color=C_GREEN, border_pt=1.0, rounded=True, radius=0.06)
    add_pill(slide, 0.62, 6.42, 2.05, 0.34, "ALL 6 AREAS CLOSED", C_GREEN, C_WHITE, font_size=9.2)
    add_textbox(
        slide, 2.82, 6.35, 9.90, 0.48,
        "Proposal approved (24.83/30). Every verbal Mid-I action above is backed by automated tests, 2025 benchmarks, and live deployment.",
        font_name=FONT_BODY, font_size=10.8, bold=True, color=C_OBSIDIAN, valign=MSO_ANCHOR.MIDDLE,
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
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide, 4,
        "3. Iteration Plan & Scope  |  CLO4: Implementation Progress vs Scope (25% Marks)",
        "Four-Iteration Roadmap & Vertical Ownership",
        "8 of 9 proposal modules delivered live (89%) — well ahead of the 60% FYP-1 milestone",
        "Speaker: Shahmeer (0:40)",
    )

    stages = [
        ("Proposal", "Sep 2026", "• Approved 24.83 / 30\n• 9-module blueprint", C_MUTED, C_WHITE, "DONE"),
        ("Iter 1 (Mid-I)", "Oct 2026", "• Live Neo4j + React\n• First working stack", C_NAVY, C_WHITE, "DONE"),
        ("Iter 2 (Final)", "Dec 2026", "• 8/9 modules live\n• 2025 benches + Gemini", C_ORANGE, C_ORANGE_SOFT, "CURRENT"),
        ("Iter 3–4 (FYP-2)", "Spring 2027", "• M07 Academy\n• Causal links (>70% Top-5)", C_SLATE, C_WHITE, "NEXT"),
    ]
    for idx, (st, dt, desc, accent, bg, badge) in enumerate(stages):
        x = 0.45 + idx * 3.16
        w = 2.94
        add_rect(slide, x, 1.24, w, 1.84, fill_color=bg, border_color=accent, border_pt=1.8 if idx == 2 else 0.9, rounded=True, radius=0.06)
        add_rect(slide, x, 1.24, w, 0.08, fill_color=accent, border_color=None)
        add_textbox(slide, x + 0.14, 1.38, 1.75, 0.30, st, font_name=FONT_HEAD, font_size=12.0, bold=True, color=C_OBSIDIAN)
        p_bg = C_ORANGE if idx == 2 else (C_GREEN if badge == "DONE" else C_BORDER)
        p_fg = C_WHITE if idx <= 2 else C_SLATE
        add_pill(slide, x + 1.94, 1.39, 0.86, 0.26, badge, p_bg, p_fg, font_size=8.2)
        add_textbox(slide, x + 0.14, 1.72, w - 0.28, 0.24, dt, font_name=FONT_MONO, font_size=9.5, bold=True, color=accent)
        add_textbox(slide, x + 0.14, 2.02, w - 0.28, 0.96, desc, font_name=FONT_BODY, font_size=11.0, color=C_SLATE, line_spacing=1.28)
        if idx < 3:
            add_arrow_badge(slide, x + w + 0.03, 2.02, 0.16, 0.24, "right", C_ORANGE)

    # Bold visual scope bar
    add_rect(slide, 0.45, 3.28, 12.43, 0.96, fill_color=C_WHITE, border_color=C_BORDER, border_pt=0.9, rounded=True, radius=0.06)
    add_rect(slide, 0.45, 3.28, 0.08, 0.96, fill_color=C_GREEN, border_color=None)
    add_pill(slide, 0.68, 3.55, 2.15, 0.40, "8 / 9 MODULES (89%)", C_GREEN, C_WHITE, font_size=10.5)
    add_textbox(
        slide, 3.02, 3.38, 9.65, 0.76,
        "Full (5):  Asset Graph  •  Smart Search  •  AI Investigations  •  Conflict Guard  •  Eval Lab\nLive Slices (3):  Document Intake  •  Fleet Insights  •  Role Admin    |    FYP-2 (1):  M07 Academy",
        font_name=FONT_BODY, font_size=11.2, bold=False, color=C_OBSIDIAN, line_spacing=1.32, valign=MSO_ANCHOR.MIDDLE,
    )

    # 3 Clean Vertical Ownership Cards
    verticals = [
        ("V1: Search & Graph", "Muhammad Umar", C_NAVY, [
            ("Owns:", "Search engine, Graph Explorer & Eval Lab."),
            ("Delivered:", "33% Top-1 / 52% Top-5 (<300 ms)."),
            ("FYP-2:", "Symptom-to-part graph links."),
        ]),
        ("V2: Integrity & UI", "Shahmeer Atif", C_ORANGE, [
            ("Owns:", "Conflict guard, Review Queue & App UI."),
            ("Delivered:", "85% auto (<1% err) & Light Mode."),
            ("FYP-2:", "Push review load below 10%."),
        ]),
        ("V3: AI Copilot & CI/CD", "Muhammad Usman", C_GREEN, [
            ("Owns:", "Live Copilot, safety gate & CI/CD."),
            ("Delivered:", "Live Gemini 3.5 + 58× safer gate."),
            ("FYP-2:", "Raise safe answer rate to 35–50%."),
        ]),
    ]
    for idx, (vt, owner, accent, items) in enumerate(verticals):
        x = 0.45 + idx * 4.21
        w = 4.01
        add_rect(slide, x, 4.46, w, 2.44, fill_color=C_WHITE, border_color=C_BORDER, border_pt=0.9, rounded=True, radius=0.06)
        add_rect(slide, x, 4.46, w, 0.44, fill_color=accent, border_color=None)
        add_textbox(slide, x + 0.16, 4.53, w - 0.32, 0.30, vt, font_name=FONT_HEAD, font_size=12.0, bold=True, color=C_WHITE)
        add_textbox(slide, x + 0.16, 4.98, w - 0.32, 0.26, owner, font_name=FONT_MONO, font_size=10.0, bold=True, color=accent)
        add_bullets(slide, x + 0.16, 5.30, w - 0.32, 1.50, items, font_size=11.0, space_after=6.5, bullet_color=accent)

    set_notes(
        slide,
        """[TIME: 1:40 - 2:20 | SPEAKER: Shahmeer]
Here is our four-iteration plan. After proposal approval in September and our Mid-I working baseline in October, Iteration 2 delivers 8 of 9 proposal modules (89%, well above the 60% FYP-1 bar): 5 full core modules plus 3 working slices for Intake, Fleet Insights, and Admin, leaving only M07 Academy for FYP-2.
Every member owns one full vertical end-to-end — database, backend, UI, tests, and evaluation — so there are zero handoff gaps.""",
    )


# ---------------------------------------------------------------------------
# Slide 5: SURPRISE! Custom Vector Architecture Diagram (CLO3: 10%)
# ---------------------------------------------------------------------------
def build_slide_05_architecture(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide, 5,
        "4. Design Evolution & Architecture  |  CLO3: Design Evolution & Artefacts (10% Marks)",
        "Clean Four-Layer Architecture — Built for Speed & Safety",
        "Visual blueprint showing how Halite separates deterministic rules, dual AI models, and dual databases",
        "Speaker: Shahmeer (0:40)",
    )

    # --- TIER 1: USER INTERFACE (Left-to-Right Flow, 4 crisp vertical columns!) ---
    # Column 1: Frontend (React on Vercel)
    c1_x, c1_w = 0.45, 2.55
    add_rect(slide, c1_x, 1.24, c1_w, 4.35, fill_color=C_WHITE, border_color=C_BLUE, border_pt=1.4, rounded=True, radius=0.05)
    add_rect(slide, c1_x, 1.24, c1_w, 0.46, fill_color=C_BLUE, border_color=None)
    add_textbox(slide, c1_x + 0.10, 1.32, c1_w - 0.20, 0.30, "1. WEB APP (VERCEL)", font_name=FONT_HEAD, font_size=10.5, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)

    ui_boxes = [
        ("AI Investigation Studio", "Multi-turn chat + citations", C_NAVY_SOFT, C_BLUE),
        ("Review Queue & Intake", "Supervisor conflict checks", C_ORANGE_SOFT, C_ORANGE),
        ("Graph & Eval Lab", "Interactive 3D fleet map", C_GREEN_BG, C_GREEN),
        ("Role-Based Access", "Tech / Supervisor / Admin", C_BG_LIGHT, C_SLATE),
    ]
    for i, (t, s, bg, col) in enumerate(ui_boxes):
        by = 1.84 + i * 0.89
        add_rect(slide, c1_x + 0.14, by, c1_w - 0.28, 0.76, fill_color=bg, border_color=col, border_pt=0.9, rounded=True, radius=0.08)
        add_textbox(slide, c1_x + 0.22, by + 0.09, c1_w - 0.44, 0.28, t, font_name=FONT_HEAD, font_size=10.0, bold=True, color=C_OBSIDIAN, align=PP_ALIGN.CENTER)
        add_textbox(slide, c1_x + 0.22, by + 0.39, c1_w - 0.44, 0.26, s, font_name=FONT_BODY, font_size=9.0, color=C_SLATE, align=PP_ALIGN.CENTER)

    # Arrow 1 -> 2
    add_arrow_badge(slide, 3.08, 3.24, 0.30, 0.34, "right", C_ORANGE)

    # Column 2: Deterministic Core Engine (FastAPI on Docker VM)
    c2_x, c2_w = 3.46, 3.35
    add_rect(slide, c2_x, 1.24, c2_w, 4.35, fill_color=C_WHITE, border_color=C_NAVY, border_pt=1.5, rounded=True, radius=0.05)
    add_rect(slide, c2_x, 1.24, c2_w, 0.46, fill_color=C_NAVY, border_color=None)
    add_textbox(slide, c2_x + 0.10, 1.32, c2_w - 0.20, 0.30, "2. DETERMINISTIC CORE (FASTAPI)", font_name=FONT_HEAD, font_size=10.2, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)

    core_boxes = [
        ("V1  Smart Search (hybrid_v2)", "Shorthand expansion + Top-50 reranker\nNever delegates ranking to an LLM", C_NAVY),
        ("V2  Record Integrity Guard", "Supersede rules + calibrated risk gate\nPartial / contradicts → human review", C_ORANGE),
        ("V3  Copilot Safety Engine", "Answer / Ask / Abstain + ID verifier\nFlags mistyped citations [UNVERIFIED]", C_GREEN),
    ]
    for i, (t, s, col) in enumerate(core_boxes):
        by = 1.86 + i * 1.19
        add_rect(slide, c2_x + 0.16, by, c2_w - 0.32, 1.04, fill_color=C_BG_LIGHT, border_color=C_BORDER, border_pt=0.9, rounded=True, radius=0.07)
        add_rect(slide, c2_x + 0.16, by + 0.08, 0.08, 0.88, fill_color=col, border_color=None)
        add_textbox(slide, c2_x + 0.32, by + 0.08, c2_w - 0.54, 0.28, t, font_name=FONT_HEAD, font_size=10.2, bold=True, color=col)
        add_textbox(slide, c2_x + 0.32, by + 0.38, c2_w - 0.54, 0.60, s, font_name=FONT_BODY, font_size=9.2, color=C_SLATE, line_spacing=1.2)

    # Arrows 2 -> 3
    add_arrow_badge(slide, 6.89, 2.35, 0.30, 0.30, "right", C_PURPLE)
    add_arrow_badge(slide, 6.89, 4.18, 0.30, 0.30, "right", C_NAVY)

    # Column 3 (Top): Dual AI Runtime
    c3_x, c3_w = 7.28, 2.65
    add_rect(slide, c3_x, 1.24, c3_w, 2.15, fill_color=C_WHITE, border_color=C_PURPLE, border_pt=1.4, rounded=True, radius=0.05)
    add_rect(slide, c3_x, 1.24, c3_w, 0.44, fill_color=C_PURPLE, border_color=None)
    add_textbox(slide, c3_x + 0.08, 1.31, c3_w - 0.16, 0.28, "3A. DUAL AI RUNTIME", font_name=FONT_HEAD, font_size=10.0, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)

    add_rect(slide, c3_x + 0.14, 1.80, c3_w - 0.28, 0.68, fill_color=C_PURPLE_BG, border_color=C_PURPLE, border_pt=0.8, rounded=True, radius=0.08)
    add_textbox(slide, c3_x + 0.22, 1.86, c3_w - 0.44, 0.26, "Gemini 3.5 Flash-Lite", font_name=FONT_HEAD, font_size=10.0, bold=True, color=C_PURPLE, align=PP_ALIGN.CENTER)
    add_textbox(slide, c3_x + 0.22, 2.13, c3_w - 0.44, 0.28, "Fast live chat + auto-failover", font_name=FONT_BODY, font_size=8.8, color=C_SLATE, align=PP_ALIGN.CENTER)

    add_rect(slide, c3_x + 0.14, 2.58, c3_w - 0.28, 0.68, fill_color=C_BG_LIGHT, border_color=C_MUTED, border_pt=0.8, rounded=True, radius=0.08)
    add_textbox(slide, c3_x + 0.22, 2.64, c3_w - 0.44, 0.26, "Local Ollama (phi4-mini)", font_name=FONT_HEAD, font_size=10.0, bold=True, color=C_OBSIDIAN, align=PP_ALIGN.CENTER)
    add_textbox(slide, c3_x + 0.22, 2.91, c3_w - 0.44, 0.28, "Background conflict scans", font_name=FONT_BODY, font_size=8.8, color=C_SLATE, align=PP_ALIGN.CENTER)

    # Column 3 (Bottom): Resilience / Backup Layer
    add_rect(slide, c3_x, 3.54, c3_w, 2.05, fill_color=C_WHITE, border_color=C_GREEN, border_pt=1.4, rounded=True, radius=0.05)
    add_rect(slide, c3_x, 3.54, c3_w, 0.44, fill_color=C_GREEN, border_color=None)
    add_textbox(slide, c3_x + 0.08, 3.61, c3_w - 0.16, 0.28, "3B. SAFETY & BACKUP", font_name=FONT_HEAD, font_size=10.0, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)
    add_bullets(
        slide, c3_x + 0.14, 4.08, c3_w - 0.28, 1.40,
        [
            ("Instant Graph Mode:", "<0.5s backup if AI offline."),
            ("Zero Leakage:", "Strict 2023/24/25 cutoff."),
            ("360× Speedup:", "Home load 1.1 MB → 3 KB."),
        ],
        font_size=9.5, space_after=5.0, bullet_color=C_GREEN,
    )

    # Arrow 3 -> 4 (and 2 -> 4 visual tie)
    add_arrow_badge(slide, 10.01, 3.24, 0.28, 0.34, "right", C_ORANGE)

    # Column 4: Dual Data Stores
    c4_x, c4_w = 10.37, 2.51
    add_rect(slide, c4_x, 1.24, c4_w, 4.35, fill_color=C_OBSIDIAN, border_color=C_ORANGE, border_pt=1.5, rounded=True, radius=0.05)
    add_rect(slide, c4_x, 1.24, c4_w, 0.46, fill_color=C_ORANGE, border_color=None)
    add_textbox(slide, c4_x + 0.08, 1.32, c4_w - 0.16, 0.30, "4. DUAL DATA STORES", font_name=FONT_HEAD, font_size=10.2, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)

    # Neo4j card
    add_rect(slide, c4_x + 0.14, 1.88, c4_w - 0.28, 1.66, fill_color=C_CHARCOAL, border_color=C_ORANGE, border_pt=1.0, rounded=True, radius=0.08)
    add_textbox(slide, c4_x + 0.20, 1.98, c4_w - 0.40, 0.30, "Neo4j Aura Graph", font_name=FONT_HEAD, font_size=11.0, bold=True, color=RGBColor(0xFF, 0xB3, 0x80), align=PP_ALIGN.CENTER)
    add_textbox(slide, c4_x + 0.20, 2.32, c4_w - 0.40, 1.12, "• 2,079 FAA Reports\n• 300 Parts & 159 Systems\n• SUPERSEDES chains\n• 8,316 coded FAA fields", font_name=FONT_BODY, font_size=9.5, color=C_WHITE, line_spacing=1.22)

    # Postgres card
    add_rect(slide, c4_x + 0.14, 3.74, c4_w - 0.28, 1.66, fill_color=C_CHARCOAL, border_color=C_BLUE, border_pt=1.0, rounded=True, radius=0.08)
    add_textbox(slide, c4_x + 0.20, 3.84, c4_w - 0.40, 0.30, "PostgreSQL DB", font_name=FONT_HEAD, font_size=11.0, bold=True, color=RGBColor(0x93, 0xC5, 0xFD), align=PP_ALIGN.CENTER)
    add_textbox(slide, c4_x + 0.20, 4.18, c4_w - 0.40, 1.12, "• Users & RBAC Roles\n• Saved Investigations\n• Review Queue Audit\n• Turn Snapshots", font_name=FONT_BODY, font_size=9.5, color=C_WHITE, line_spacing=1.22)

    # Bottom Evolution Strip (explicitly hits CLO3: Design Evolution!)
    add_rect(slide, 0.45, 5.78, 12.43, 1.14, fill_color=C_WHITE, border_color=C_BORDER, border_pt=1.0, rounded=True, radius=0.06)
    add_rect(slide, 0.45, 5.78, 0.08, 1.14, fill_color=C_ORANGE, border_color=None)
    add_textbox(slide, 0.68, 5.86, 3.20, 0.26, "KEY DESIGN EVOLUTION (MID-I → FINAL)", font_name=FONT_HEAD, font_size=9.5, bold=True, color=C_ORANGE)

    evolutions = [
        ("1. Single LLM → Dual AI Split", "Fast Gemini for chat; local Ollama for background scans"),
        ("2. LLM Decisions → Rules + Calibration", "Deterministic policy never delegates safety to AI"),
        ("3. Flat Logs → Self-Correcting Graph", "SUPERSEDES links hide outdated wrong diagnoses"),
    ]
    for idx, (eh, eb) in enumerate(evolutions):
        ex = 0.68 + idx * 4.08
        add_textbox(slide, ex, 6.16, 3.92, 0.26, eh, font_name=FONT_HEAD, font_size=10.2, bold=True, color=C_OBSIDIAN)
        add_textbox(slide, ex, 6.44, 3.92, 0.36, eb, font_name=FONT_BODY, font_size=9.5, color=C_SLATE)

    set_notes(
        slide,
        """[TIME: 2:20 - 3:00 | SPEAKER: Shahmeer]
Here is our clean four-layer architecture showing how our design evolved from Mid-I to Final.
Reading left to right:
1. Users interact through our React web app on Vercel — with dedicated screens for mechanics, supervisors, and admins.
2. All requests pass through our deterministic FastAPI core across three clean verticals. Crucially, ranking, conflict decisions, and safety gating are 100% deterministic code — we never let an LLM make safety decisions alone.
3. For AI, we evolved into a smart dual-LLM split: fast Gemini 3.5 Flash-Lite powers interactive chat with automatic failover, while local Ollama phi4-mini handles background conflict checks so we don't burn API quota — plus Instant Graph Mode gives sub-second offline backup.
4. Finally, we split storage cleanly: Neo4j Aura holds the connected aircraft knowledge graph and SUPERSEDES chains, while PostgreSQL stores accounts, saved investigations, and audit logs. Over to Umar for Vertical 1.""",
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
        "Speaker: Umar (0:50)",
    )

    kpis = [
        ("33.3%", "Upgraded Top-1 (2025)", "Up from 20.6% (+12.8 pp jump)", C_ORANGE),
        ("51.8%", "Upgraded Top-5 (2025)", "53.2% when grouping synonyms", C_NAVY),
        ("< 300 ms", "Live Search Speed", "276 ms p95 (500 ms target)", C_GREEN),
    ]
    for i, (val, lbl, sub, col) in enumerate(kpis):
        add_kpi_card(slide, 0.45 + i * 4.21, 1.20, 4.01, 1.12, val, lbl, sub, accent=col, value_size=26.0)

    # Left: Real 2025 Chart
    add_rect(slide, 0.45, 2.48, 8.05, 4.44, fill_color=C_WHITE, border_color=C_BORDER, border_pt=1.0, rounded=True, radius=0.05)
    add_textbox(slide, 0.62, 2.56, 7.70, 0.26, "Baseline Progression on Unseen 2025 Data (Before Our B7 Upgrade to 33.3% / 51.8%)", font_name=FONT_HEAD, font_size=10.0, bold=True, color=C_NAVY)
    add_picture_fit(slide, FIG_V1, 0.55, 2.86, 7.85, 3.96)

    # Right: Ultra-clean, pitchable bullets
    add_accent_card(
        slide, 8.70, 2.48, 4.18, 2.28,
        "What Drove the +12.8 pp Jump",
        [
            ("Shorthand Dictionary:", "Expands HYD, INOP, XMTR, APU before search."),
            ("Wider Net + Reranker:", "Grabs Top-50 matches and scores them side-by-side."),
            ("Active First:", "Demotes superseded false leads automatically."),
        ],
        accent=C_NAVY, title_size=12.0, body_size=11.0, space_after=6.0,
    )
    add_accent_card(
        slide, 8.70, 4.90, 4.18, 2.02,
        "Honest Gap & FYP-2 Goal (>70% Top-5)",
        [
            ("Why not 80% yet?", "57% of misses are symptom vs. root-cause wording."),
            ("FYP-2 Upgrade:", "Merge part synonyms + add symptom→part graph links."),
        ],
        accent=C_ORANGE, title_size=12.0, body_size=11.0, space_after=6.5,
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
def build_slide_07_v2_integrity(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide, 7,
        "4. Current Iteration: Vertical 2 (Shahmeer)  |  CLO4: Scope & Record Integrity",
        "V2: Keeping Aircraft History Honest Automatically",
        "Calibrated conflict guard automates 85% of reports safely and protects human oversight",
        "Speaker: Shahmeer (0:50)",
    )

    kpis = [
        ("85.2%", "Auto-Handled Safely", "Only 14.8% need human review", C_ORANGE),
        ("0.8%", "False-Link Error Rate", "Under 1% on unseen 2025 data", C_GREEN),
        ("-81.2%", "Live Queue Workload Cut", "446 → 84 items on staging", C_NAVY),
    ]
    for i, (val, lbl, sub, col) in enumerate(kpis):
        add_kpi_card(slide, 0.45 + i * 4.21, 1.20, 4.01, 1.12, val, lbl, sub, accent=col, value_size=26.0)

    # Charts preserved clearly
    add_rect(slide, 0.45, 2.48, 4.95, 3.40, fill_color=C_WHITE, border_color=C_BORDER, border_pt=1.0, rounded=True, radius=0.05)
    add_textbox(slide, 0.60, 2.55, 4.65, 0.24, "2025 Test (n=520): Rules Beat Local LLM", font_name=FONT_HEAD, font_size=10.0, bold=True, color=C_NAVY)
    add_picture_fit(slide, FIG_V2_SYS, 0.55, 2.82, 4.75, 2.98)

    add_rect(slide, 5.56, 2.48, 3.55, 3.40, fill_color=C_WHITE, border_color=C_BORDER, border_pt=1.0, rounded=True, radius=0.05)
    add_textbox(slide, 5.70, 2.55, 3.30, 0.24, "Calibrated Confidence (ECE 4.6%)", font_name=FONT_HEAD, font_size=10.0, bold=True, color=C_NAVY)
    add_picture_fit(slide, FIG_V2_REL, 5.66, 2.82, 3.35, 2.98)

    # Right: Crisp, plain-English rules
    add_accent_card(
        slide, 9.28, 2.48, 3.60, 3.40,
        "How Safety Works",
        [
            ("Rules Beat Raw AI:", "96.6% precision vs. 62.9% for local LLM."),
            ("Human Safety Lock:", "Partial replacements & contradictions ALWAYS go to supervisors."),
            ("Audit-Proof:", "Reject decisions lock permanently with full audit log."),
            ("FYP-2 Goal:", "Cut review load below 10%."),
        ],
        accent=C_ORANGE, title_size=12.0, body_size=10.6, space_after=6.5,
    )

    # Bottom clean summary bar
    add_rect(slide, 0.45, 6.02, 12.43, 0.90, fill_color=C_ORANGE_SOFT, border_color=C_ORANGE, border_pt=1.0, rounded=True, radius=0.06)
    add_pill(slide, 0.64, 6.29, 2.05, 0.36, "LIVE PROOF (2,079)", C_ORANGE, C_WHITE, font_size=9.5)
    add_textbox(
        slide, 2.86, 6.10, 9.85, 0.74,
        "Live Staging Re-Triage:  Manual Review Queue dropped 446 → 84 (-81.2%) while auto-linking 139 verified corrections — zero unsafe auto-links in blinded 2025 audit.",
        font_name=FONT_BODY, font_size=11.0, bold=True, color=C_OBSIDIAN, valign=MSO_ANCHOR.MIDDLE,
    )

    set_notes(
        slide,
        """[TIME: 3:50 - 4:40 | SPEAKER: Shahmeer]
In Vertical 2, our job is keeping aircraft maintenance history honest so outdated fixes never mislead mechanics.
On 520 unseen 2025 candidate pairs, our deterministic rules + calibrated scoring beat raw local AI dramatically: 96.6% precision vs 62.9%, and calibration error dropped from 33.5% down to 4.6%.
In practice, Halite handles 85.2% of incoming reports automatically with under 1% wrong links (0.8%), cutting our live staging Review Queue by 81% — from 446 down to 84.
Crucially, anytime a report only partially supersedes or contradicts an old report, Halite never acts alone — it forces it to a human supervisor side-by-side regardless of score. Over to Usman for V3.""",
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
        "Speaker: Usman (0:50)",
    )

    kpis = [
        ("58× Safer", "Wrong Suggestions Cut", "74.5% → 1.3% on unseen 2025", C_ORANGE),
        ("71.4%", "Accuracy When Answering", "Admits uncertainty when weak", C_GREEN),
        ("Live Gemini 3.5", "Interactive Graph Chat", "Fast replies + 503 auto-failover", C_PURPLE),
    ]
    for i, (val, lbl, sub, col) in enumerate(kpis):
        add_kpi_card(slide, 0.45 + i * 4.21, 1.20, 4.01, 1.12, val, lbl, sub, accent=col, value_size=25.0)

    # Charts preserved clearly
    add_rect(slide, 0.45, 2.48, 4.45, 3.40, fill_color=C_WHITE, border_color=C_BORDER, border_pt=1.0, rounded=True, radius=0.05)
    add_textbox(slide, 0.60, 2.55, 4.15, 0.24, "2025 Safety Gate: Answer vs. Abstain", font_name=FONT_HEAD, font_size=10.0, bold=True, color=C_NAVY)
    add_picture_fit(slide, FIG_V3_P1, 0.53, 2.82, 4.29, 2.98)

    add_rect(slide, 5.06, 2.48, 4.45, 3.40, fill_color=C_WHITE, border_color=C_BORDER, border_pt=1.0, rounded=True, radius=0.05)
    add_textbox(slide, 5.21, 2.55, 4.15, 0.24, "Smart Follow-Up Questions (+8.9 pp)", font_name=FONT_HEAD, font_size=10.0, bold=True, color=C_NAVY)
    add_picture_fit(slide, FIG_V3_P2, 5.14, 2.82, 4.29, 2.98)

    # Right: Crisp live UX highlights
    add_accent_card(
        slide, 9.68, 2.48, 3.20, 3.40,
        "Live Copilot Features",
        [
            ("Clickable Proof:", "Every FAA ID opens highlighted source text."),
            ("False-Lead Alerts:", "Warns against superseded repairs."),
            ("Zero Fake IDs:", "Mistyped IDs auto-stamped Unverified."),
            ("Instant Backup:", "<0.5s offline Graph Mode."),
        ],
        accent=C_GREEN, title_size=12.0, body_size=10.6, space_after=6.5,
    )

    # Bottom clean FYP-2 bridge bar
    add_rect(slide, 0.45, 6.02, 12.43, 0.90, fill_color=C_NAVY_SOFT, border_color=C_NAVY, border_pt=1.0, rounded=True, radius=0.06)
    add_pill(slide, 0.64, 6.29, 2.05, 0.36, "LIVE + FYP-2 GOAL", C_NAVY, C_WHITE, font_size=9.5)
    add_textbox(
        slide, 2.86, 6.10, 9.85, 0.74,
        "Live Today:  All 2,079 records backfilled (8,316 coded fields) + verified 3-turn Gemini chat on 813SK.\nFYP-2 Goal:  Connect upgraded B7 search into the safety gate to raise confident answer coverage from 4.5% → 35–50%.",
        font_name=FONT_BODY, font_size=10.6, bold=True, color=C_OBSIDIAN, line_spacing=1.22, valign=MSO_ANCHOR.MIDDLE,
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
# Slide 9: Testing, Code Quality & Modularity (CLO4: 10% + 10% = 20%!)
# ---------------------------------------------------------------------------
def build_slide_09_cicd_testing(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide, 9,
        "4. Testing, Quality & Modularity  |  CLO4: Testing (10%) + Code Quality & Modularity (10%)",
        "Automated Testing, Modular Design & Live CI/CD",
        "Every code change passes automated quality, coverage, and real-database checks before going live",
        "Speaker: Usman (0:35)",
    )

    # Top: Clean Vector 5-Step CI/CD Flow (replaces dense image!)
    add_rect(slide, 0.45, 1.22, 12.43, 1.72, fill_color=C_WHITE, border_color=C_BORDER, border_pt=1.0, rounded=True, radius=0.05)
    add_textbox(slide, 0.65, 1.30, 8.0, 0.26, "AUTOMATED GITHUB ACTIONS PIPELINE  (LIVE ON EVERY PULL REQUEST)", font_name=FONT_HEAD, font_size=9.5, bold=True, color=C_NAVY)

    steps = [
        ("1. Pull Request", "Vertical review\n& Ruff lint", C_SLATE),
        ("2. Backend Tests", "1,065+ Pytest\n>= 80% cov gate", C_NAVY),
        ("3. Frontend Build", "359 Vitest tests\n+ Vite bundle", C_BLUE),
        ("4. Real-DB Smoke", "Docker Neo4j + PG\n+ Playwright E2E", C_ORANGE),
        ("5. Auto-Deploy", "Staging VM + Vercel\n+ /health check", C_GREEN),
    ]
    for i, (st, sd, col) in enumerate(steps):
        sx = 0.65 + i * 2.46
        sw = 2.18
        add_rect(slide, sx, 1.66, sw, 1.10, fill_color=C_BG_LIGHT, border_color=col, border_pt=1.3, rounded=True, radius=0.08)
        add_rect(slide, sx, 1.66, sw, 0.34, fill_color=col, border_color=None)
        add_textbox(slide, sx + 0.08, 1.70, sw - 0.16, 0.26, st, font_name=FONT_HEAD, font_size=9.8, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)
        add_textbox(slide, sx + 0.08, 2.08, sw - 0.16, 0.60, sd, font_name=FONT_BODY, font_size=9.6, color=C_OBSIDIAN, align=PP_ALIGN.CENTER, line_spacing=1.2)
        if i < 4:
            add_arrow_badge(slide, sx + sw + 0.05, 2.12, 0.18, 0.22, "right", C_ORANGE)

    # Middle: 4 Big Clean KPI Cards
    kpis = [
        ("1,065+", "Backend Tests", "81.4% coverage (CI fails <80%)", C_GREEN),
        ("359", "Frontend Tests", "44 UI suites + Chromium E2E", C_NAVY),
        ("339", "Verified Commits", "Balanced across all 3 owners", C_ORANGE),
        ("Zero-Leak", "Automated Guards", "Blocks test-year & pkg drift", C_PURPLE),
    ]
    for i, (val, lbl, sub, col) in enumerate(kpis):
        add_kpi_card(slide, 0.45 + i * 3.16, 3.14, 2.95, 1.18, val, lbl, sub, accent=col, value_size=24.0)

    # Bottom: 2 Clean Cards matching the exact 2 CLO4 criteria (Testing 10% + Code Quality/Modularity 10%)
    add_accent_card(
        slide, 0.45, 4.52, 6.08, 2.38,
        "Module Testing Rigor (CLO4 — 10% Marks)",
        [
            ("All 9 Modules Covered:", "Unit, API, database, and UI tests run on every PR."),
            ("Real Database Smoke:", "Spins up live Neo4j + PostgreSQL in Docker to test real queries."),
            ("Live Smoke Verification:", "Deploy automatically checks /api/health & live Gemini response."),
        ],
        accent=C_GREEN, title_size=12.0, body_size=11.0, space_after=7.0,
    )
    add_accent_card(
        slide, 6.80, 4.52, 6.08, 2.38,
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
        "Speaker: Umar (0:25)",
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

    tbl = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(0.45), Inches(1.24), Inches(sum(col_widths)), Inches(4.85)).table
    style_table(tbl, headers, rows, col_widths, header_font_size=10.2, body_font_size=10.0, status_col=4, bold_cols=(0,))

    add_rect(slide, 0.45, 6.26, 12.43, 0.64, fill_color=C_GREEN_BG, border_color=C_GREEN, border_pt=1.0, rounded=True, radius=0.06)
    add_textbox(
        slide, 0.68, 6.34, 12.00, 0.48,
        "14 of 17 register items DONE  •  2 transparent FYP-2 targets (causal graph links & human spot-checks)  •  Supervisor-signed in Report Appendix A.",
        font_name=FONT_BODY, font_size=10.8, bold=True, color=C_OBSIDIAN, valign=MSO_ANCHOR.MIDDLE,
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
        "Speaker: Umar (0:30)",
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

    tbl = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(0.45), Inches(1.22), Inches(sum(col_widths)), Inches(4.10)).table
    style_table(tbl, headers, rows, col_widths, header_font_size=10.0, body_font_size=9.6, status_col=None, bold_cols=(0, 2))

    # Bottom 3-column ownership strip
    add_rect(slide, 0.45, 5.50, 12.43, 1.40, fill_color=C_ORANGE_SOFT, border_color=C_ORANGE, border_pt=1.0, rounded=True, radius=0.06)
    add_textbox(slide, 0.68, 5.58, 11.95, 0.28, "LIVE OWNERSHIP DEFENSE — WHAT EACH STUDENT CAN EXPLAIN OR MODIFY LIVE IN Q&A:", font_name=FONT_HEAD, font_size=10.0, bold=True, color=C_ORANGE_DARK)

    owners = [
        ("Umar (V1)", "Shorthand dictionary, Top-50 reranker weights & Neo4j queries"),
        ("Shahmeer (V2)", "0.50 checklist vs calibrated cutoffs, partial-supersede lock & UI"),
        ("Usman (V3)", "Safety gate thresholds, Gemini retry/failover, ID check & CI/CD"),
    ]
    for i, (who, what) in enumerate(owners):
        ox = 0.68 + i * 4.05
        add_rect(slide, ox, 5.92, 3.85, 0.84, fill_color=C_WHITE, border_color=C_BORDER, border_pt=0.8, rounded=True, radius=0.08)
        add_textbox(slide, ox + 0.12, 5.98, 3.60, 0.26, who, font_name=FONT_HEAD, font_size=10.2, bold=True, color=C_OBSIDIAN)
        add_textbox(slide, ox + 0.12, 6.26, 3.60, 0.46, what, font_name=FONT_BODY, font_size=9.4, color=C_SLATE, line_spacing=1.12)

    set_notes(
        slide,
        """[TIME: 6:30 - 7:00 | SPEAKER: Umar]
Slide 11 covers Form 13 and our Responsible GenAI Ownership Defense (CLO5).
We used zero Core-replacement tools. Google Gemini 3.5 Flash-Lite only phrases live interactive answers while our deterministic Neo4j validator checks every citation ID; local Ollama handles background scans; and all core ranking, conflict calibration, and safety decisions are student-owned Python code verified by over 1,420 automated tests.
All three signatures and our supervisor's countersignature are in Report Appendix B, and each of us can explain or modify our vertical live right now.""",
    )


# ---------------------------------------------------------------------------
# Slide 12: Live Demonstration & Backup Plan (CLO4: 15% + CLO6: 5%)
# ---------------------------------------------------------------------------
def build_slide_12_live_demo(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide, 12,
        "6. Live Demonstration  |  CLO4: Live Demo (15%) & CLO6: Presentation / Q&A (5%)",
        "Live Product Walkthrough — 3 Quick Acts",
        "Real FAA aircraft cases (813SK / 508AE / 860NW) running live on https://halite-mu.vercel.app",
        "All Speakers (Live Demo)",
    )

    acts = [
        ("ACT 1  •  Search & Graph", "Lead: Muhammad Umar", C_NAVY, [
            ("1. Live Health:", "Show Neo4j (2,079) + Gemini 3.5 live badges."),
            ("2. Asset 813SK:", "View timeline & filter Knowledge Graph."),
            ("3. Search & Eval:", "Run shorthand query + show B7 52% Top-5."),
        ]),
        ("ACT 2  •  Integrity & Review", "Lead: Shahmeer Atif", C_ORANGE, [
            ("1. Intake & Guard:", "Show new report conflict screening."),
            ("2. Review Queue:", "Compare Old vs. New + partial safety lock."),
            ("3. Atomic Action:", "Resolve conflict + check Fleet Insights."),
        ]),
        ("ACT 3  •  Live AI Copilot", "Lead: Muhammad Usman", C_GREEN, [
            ("1. 813SK 3-Turn Chat:", "Show live Gemini + Graph multi-turn case."),
            ("2. Click Citations:", "Open highlighted FAA text + superseded alert."),
            ("3. Backup & Print:", "Show <0.5s Instant Graph Mode + PDF export."),
        ]),
    ]

    for idx, (at, lead, accent, items) in enumerate(acts):
        x = 0.45 + idx * 4.21
        w = 4.01
        add_rect(slide, x, 1.26, w, 3.86, fill_color=C_WHITE, border_color=C_BORDER, border_pt=1.0, rounded=True, radius=0.06)
        add_rect(slide, x, 1.26, w, 0.48, fill_color=accent, border_color=None)
        add_textbox(slide, x + 0.16, 1.34, w - 0.32, 0.32, at, font_name=FONT_HEAD, font_size=12.5, bold=True, color=C_WHITE)
        add_textbox(slide, x + 0.16, 1.84, w - 0.32, 0.28, lead, font_name=FONT_MONO, font_size=10.2, bold=True, color=accent)
        add_bullets(slide, x + 0.16, 2.22, w - 0.32, 2.75, items, font_size=11.5, space_after=11.0, bullet_color=accent, line_spacing=1.20)

    # Sleek Dark Demo & Contingency Strip
    add_rect(slide, 0.45, 5.34, 12.43, 1.56, fill_color=C_OBSIDIAN, border_color=C_ORANGE, border_pt=1.4, rounded=True, radius=0.06)
    add_pill(slide, 0.68, 5.56, 2.20, 0.36, "LIVE + BACKUP READY", C_ORANGE, C_WHITE, font_size=9.5)
    add_textbox(slide, 3.06, 5.54, 9.55, 0.38, "Thank You! Switching Now to the Live Demo — Questions Welcome", font_name=FONT_HEAD, font_size=14.0, bold=True, color=C_WHITE)
    add_textbox(
        slide, 0.68, 6.04, 11.95, 0.76,
        "• Live App: https://halite-mu.vercel.app    |    Saved 3-Turn Case Ready on Aircraft 813SK\n• Double Contingency:  One-click Instant Graph Mode (<0.5s if Wi-Fi/API blips)  +  Pre-recorded offline demo video ready",
        font_name=FONT_MONO, font_size=9.5, color=RGBColor(0xE2, 0xE8, 0xF0), line_spacing=1.30,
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
