"""Rebuild docs/fyp1-final/USMAN_INVESTIGATION_CHAPTER.pdf directly from verified 2026-12-05 data."""
from __future__ import annotations

import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import CondPageBreak, Paragraph, SimpleDocTemplate, Spacer

from report_layout import (
    CONTENT_W,
    NAVY,
    SLATE,
    build_styles,
    make_table,
    register_handbook_fonts,
    scaled_image,
)

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
SRC_MD = HERE.parent / "USMAN_FINAL_REPORT_DRAFT.md"
OUT_PDF = HERE.parent / "USMAN_INVESTIGATION_CHAPTER.pdf"


def md_to_rl(text: str) -> str:
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"`([^`]+)`", r'<font face="Mono" size="9.2">\1</font>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", text)
    return text


def main() -> None:
    register_handbook_fonts()
    styles = build_styles()
    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=A4,
        leftMargin=1.0 * inch,
        rightMargin=1.0 * inch,
        topMargin=1.0 * inch,
        bottomMargin=0.9 * inch,
        title="Halite Investigation Sessions (V3) — FYP-1 Final Chapter",
        author="Muhammad Usman Al Haq (23I-0585)",
    )
    ch_w = A4[0] - 2.0 * inch
    story = []

    title_style = ParagraphStyle(
        "ChTitle", parent=styles["H1"], fontSize=18, leading=23, alignment=TA_CENTER, spaceAfter=6
    )
    sub_style = ParagraphStyle(
        "ChSub", parent=styles["Caption"], fontSize=10, alignment=TA_CENTER, textColor=SLATE, spaceAfter=14
    )
    body_style = ParagraphStyle("ChBody", parent=styles["Body"], alignment=TA_JUSTIFY, spaceAfter=6)
    bullet_style = ParagraphStyle("ChBullet", parent=styles["Bullet"], spaceAfter=4)

    lines = SRC_MD.read_text(encoding="utf-8").splitlines()
    i = 0
    para_buf: list[str] = []

    def flush_para() -> None:
        nonlocal para_buf
        if para_buf:
            story.append(Paragraph(md_to_rl(" ".join(para_buf).strip()), body_style))
            para_buf = []

    while i < len(lines):
        raw = lines[i].rstrip()
        stripped = raw.strip()
        if not stripped:
            flush_para()
            i += 1
            continue

        if stripped.startswith("# "):
            flush_para()
            story.append(Paragraph(md_to_rl(stripped[2:].strip()), title_style))
            story.append(Paragraph(
                "Author: Muhammad Usman Al Haq (23I-0585) | Synced to main (2026-12-05)", sub_style
            ))
            i += 1
            continue

        if stripped.startswith("## "):
            flush_para()
            story.append(Paragraph(md_to_rl(stripped[3:].strip()), styles["H2"]))
            i += 1
            continue

        # Markdown table block
        if stripped.startswith("|") and i + 1 < len(lines) and lines[i + 1].strip().startswith("|"):
            flush_para()
            headers = [md_to_rl(c.strip()) for c in stripped.strip("|").split("|")]
            i += 2  # skip separator row
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cols = [md_to_rl(c.strip()) for c in lines[i].strip().strip("|").split("|")]
                rows.append(cols[:len(headers)])
                i += 1
            n = len(headers)
            widths = [ch_w * 0.40] + [ch_w * (0.60 / max(1, n - 1))] * (n - 1) if n >= 2 else [ch_w]
            story.append(CondPageBreak(90))
            story.append(make_table(headers, rows, widths, styles))
            story.append(Spacer(1, 8))
            continue

        if stripped.startswith("- "):
            flush_para()
            story.append(Paragraph(f"&bull;&nbsp;&nbsp;{md_to_rl(stripped[2:].strip())}", bullet_style))
            i += 1
            continue

        para_buf.append(stripped)
        i += 1

    flush_para()

    # Append high-res V3 frozen 2025 figures at end
    story.append(Paragraph("Appendix Figures: Frozen 2025 V3 Results", styles["H2"]))
    for idx, (fname, cap) in enumerate([
        ("fig_v3_frozen_2025_p1.png", "Figure 1: Frozen 2025 Selective Accuracy vs. Coverage Trade-Off."),
        ("fig_v3_frozen_2025_p2.png", "Figure 2: Question Budget Comparison (EIG vs. Random vs. Coded-Only)."),
        ("fig_v3_frozen_2025_p3.png", "Figure 3: Part-Change Strata & Retrieval Coverage Gap (71.97% Omission)."),
    ]):
        story.append(CondPageBreak(220))
        story.append(scaled_image(ASSETS / fname, max_w=ch_w, max_h=200.0))
        story.append(Paragraph(cap, styles["Caption"]))

    doc.build(story)
    print(f"Built synced chapter PDF -> {OUT_PDF}")


if __name__ == "__main__":
    main()
