"""FAST-NUCES BS FYP Handbook (3rd Ed., Aug 2026) A4 PDF Layout & MultiBuild Engine."""
from __future__ import annotations

import html
from pathlib import Path
from typing import Any

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

# Page geometry per Handbook pp. 17-22: A4, Left 2.0", Right 1.0", Top 1.5", Bottom 1.0"
PAGE_W, PAGE_H = A4
MARGIN_L = 2.0 * inch
MARGIN_R = 1.0 * inch
MARGIN_T = 1.5 * inch
MARGIN_B = 1.0 * inch
CONTENT_W = PAGE_W - MARGIN_L - MARGIN_R  # ~379.27 pt (5.27 in)
CONTENT_H = PAGE_H - MARGIN_T - MARGIN_B  # ~661.89 pt (9.19 in)

NAVY = colors.HexColor("#1B365D")
SLATE = colors.HexColor("#334155")
MUTED = colors.HexColor("#64748B")
ROW_ALT = colors.HexColor("#F8FAFC")
BORDER = colors.HexColor("#CBD5E1")
CALLOUT_BG = colors.HexColor("#F1F5F9")

REPORT_TITLE_SHORT = "Halite: AI-Powered Maintenance Diagnostics and Asset Intelligence Platform"


def register_handbook_fonts() -> None:
    """Register Times New Roman, Arial, and monospace TrueType families (Windows or macOS)."""
    win_fonts = Path(r"C:\Windows\Fonts")
    mac_fonts = Path("/System/Library/Fonts/Supplemental")
    if win_fonts.exists():
        fonts_dir = win_fonts
        mappings = {
            "TNR": "times.ttf",
            "TNR-Bold": "timesbd.ttf",
            "TNR-Italic": "timesi.ttf",
            "TNR-BoldItalic": "timesbi.ttf",
            "Arial": "arial.ttf",
            "Arial-Bold": "arialbd.ttf",
            "Arial-Italic": "ariali.ttf",
            "Arial-BoldItalic": "arialbi.ttf",
            "Mono": "consola.ttf",
        }
    elif mac_fonts.exists():
        fonts_dir = mac_fonts
        mappings = {
            "TNR": "Times New Roman.ttf",
            "TNR-Bold": "Times New Roman Bold.ttf",
            "TNR-Italic": "Times New Roman Italic.ttf",
            "TNR-BoldItalic": "Times New Roman Bold Italic.ttf",
            "Arial": "Arial.ttf",
            "Arial-Bold": "Arial Bold.ttf",
            "Arial-Italic": "Arial Italic.ttf",
            "Arial-BoldItalic": "Arial Bold Italic.ttf",
            "Mono": "Courier New.ttf",
        }
    else:
        raise FileNotFoundError("Required handbook fonts not found in C:\\Windows\\Fonts or /System/Library/Fonts/Supplemental")
    for alias, fname in mappings.items():
        path = fonts_dir / fname
        if not path.exists():
            raise FileNotFoundError(f"Required handbook font not found: {path}")
        pdfmetrics.registerFont(TTFont(alias, str(path)))

    pdfmetrics.registerFontFamily(
        "TNR",
        normal="TNR",
        bold="TNR-Bold",
        italic="TNR-Italic",
        boldItalic="TNR-BoldItalic",
    )
    pdfmetrics.registerFontFamily(
        "Arial",
        normal="Arial",
        bold="Arial-Bold",
        italic="Arial-Italic",
        boldItalic="Arial-BoldItalic",
    )


def int_to_roman(n: int) -> str:
    vals = [
        (1000, "m"), (900, "cm"), (500, "d"), (400, "cd"),
        (100, "c"), (90, "xc"), (50, "l"), (40, "xl"),
        (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i"),
    ]
    res = []
    for v, sym in vals:
        while n >= v:
            res.append(sym)
            n -= v
    return "".join(res)


def build_styles() -> dict[str, ParagraphStyle]:
    """Exact Handbook typography: TNR 11pt 1.5 spacing; Arial 16/14/13 headings."""
    return {
        "TitleMain": ParagraphStyle(
            "TitleMain", fontName="TNR-Bold", fontSize=26, leading=32,
            alignment=TA_CENTER, textColor=NAVY, spaceAfter=10,
        ),
        "SubtitleMain": ParagraphStyle(
            "SubtitleMain", fontName="TNR-Bold", fontSize=20, leading=26,
            alignment=TA_CENTER, textColor=SLATE, spaceAfter=18,
        ),
        "TitleMeta": ParagraphStyle(
            "TitleMeta", fontName="TNR", fontSize=12, leading=18,
            alignment=TA_CENTER, textColor=colors.black, spaceAfter=6,
        ),
        "TitleMetaBold": ParagraphStyle(
            "TitleMetaBold", fontName="TNR-Bold", fontSize=12, leading=18,
            alignment=TA_CENTER, textColor=NAVY, spaceAfter=6,
        ),
        "H1": ParagraphStyle(
            "H1", fontName="Arial-Bold", fontSize=16, leading=21,
            textColor=NAVY, spaceBefore=4, spaceAfter=12, keepWithNext=True,
        ),
        "H2": ParagraphStyle(
            "H2", fontName="Arial-Bold", fontSize=14, leading=18.5,
            textColor=NAVY, spaceBefore=12, spaceAfter=6, keepWithNext=True,
        ),
        "H3": ParagraphStyle(
            "H3", fontName="Arial-BoldItalic", fontSize=13, leading=17,
            textColor=SLATE, spaceBefore=9, spaceAfter=4, keepWithNext=True,
        ),
        "Body": ParagraphStyle(
            "Body", fontName="TNR", fontSize=11, leading=16.5,  # 1.5x line spacing
            alignment=TA_JUSTIFY, spaceAfter=6, textColor=colors.black,
        ),
        "BodyLeft": ParagraphStyle(
            "BodyLeft", fontName="TNR", fontSize=11, leading=16.5,
            alignment=TA_LEFT, spaceAfter=6, textColor=colors.black,
        ),
        "Bullet": ParagraphStyle(
            "Bullet", fontName="TNR", fontSize=11, leading=16.5,
            alignment=TA_LEFT, leftIndent=16, firstLineIndent=-10, spaceAfter=4,
            textColor=colors.black,
        ),
        "Caption": ParagraphStyle(
            "Caption", fontName="TNR-Italic", fontSize=9.5, leading=13,
            alignment=TA_CENTER, textColor=SLATE, spaceBefore=3, spaceAfter=8,
        ),
        "TableCaption": ParagraphStyle(
            "TableCaption", fontName="TNR-Bold", fontSize=10, leading=13.5,
            alignment=TA_LEFT, textColor=NAVY, spaceBefore=8, spaceAfter=4,
        ),
        "Cell": ParagraphStyle(
            "Cell", fontName="TNR", fontSize=8.5, leading=11.0,
            alignment=TA_LEFT, textColor=colors.black,
        ),
        "CellRight": ParagraphStyle(
            "CellRight", fontName="TNR", fontSize=8.5, leading=11.0,
            alignment=TA_RIGHT, textColor=colors.black,
        ),
        "CellCenter": ParagraphStyle(
            "CellCenter", fontName="TNR", fontSize=8.5, leading=11.0,
            alignment=TA_CENTER, textColor=colors.black,
        ),
        "CellHeader": ParagraphStyle(
            "CellHeader", fontName="Arial-Bold", fontSize=8.1, leading=10.5,
            alignment=TA_LEFT, textColor=colors.white,
        ),
        "CellHeaderRight": ParagraphStyle(
            "CellHeaderRight", fontName="Arial-Bold", fontSize=8.1, leading=10.5,
            alignment=TA_RIGHT, textColor=colors.white,
        ),
        "CellCompact": ParagraphStyle(
            "CellCompact", fontName="TNR", fontSize=7.5, leading=9.8,
            alignment=TA_LEFT, textColor=colors.black,
        ),
        "CellCompactRight": ParagraphStyle(
            "CellCompactRight", fontName="TNR", fontSize=7.5, leading=9.8,
            alignment=TA_RIGHT, textColor=colors.black,
        ),
        "CellCompactCenter": ParagraphStyle(
            "CellCompactCenter", fontName="TNR", fontSize=7.5, leading=9.8,
            alignment=TA_CENTER, textColor=colors.black,
        ),
        "CellHeaderCompact": ParagraphStyle(
            "CellHeaderCompact", fontName="Arial-Bold", fontSize=7.3, leading=9.3,
            alignment=TA_LEFT, textColor=colors.white,
        ),
        "CellHeaderCompactRight": ParagraphStyle(
            "CellHeaderCompactRight", fontName="Arial-Bold", fontSize=7.3, leading=9.3,
            alignment=TA_RIGHT, textColor=colors.white,
        ),
        "CodeBlock": ParagraphStyle(
            "CodeBlock", fontName="Mono", fontSize=8.2, leading=11.0,
            backColor=CALLOUT_BG, borderPadding=6, leftIndent=6, rightIndent=6,
            spaceBefore=4, spaceAfter=8, textColor=colors.HexColor("#0F172A"),
        ),
        "Callout": ParagraphStyle(
            "Callout", fontName="TNR-Italic", fontSize=10.2, leading=14.5,
            backColor=CALLOUT_BG, borderPadding=7, leftIndent=8, rightIndent=8,
            spaceBefore=4, spaceAfter=8, textColor=SLATE,
        ),
        "TOC1": ParagraphStyle(
            "TOC1", fontName="TNR-Bold", fontSize=10.5, leading=14, textColor=NAVY,
        ),
        "TOC2": ParagraphStyle(
            "TOC2", fontName="TNR", fontSize=10, leading=13.5, leftIndent=14, textColor=colors.black,
        ),
        "TOCRight": ParagraphStyle(
            "TOCRight", fontName="TNR", fontSize=10, leading=13.5, alignment=TA_RIGHT, textColor=SLATE,
        ),
        "Ref": ParagraphStyle(
            "Ref", fontName="TNR", fontSize=10.2, leading=14.5,
            alignment=TA_JUSTIFY, leftIndent=20, firstLineIndent=-20, spaceAfter=5,
        ),
    }


class TrackedParagraph(Paragraph):
    """Paragraph tagged with metadata for MultiBuild TOC/LOF/LOT collection."""

    def __init__(self, text: str, style: ParagraphStyle, track_kind: str | None = None,
                 track_level: int = 1, track_label: str | None = None,
                 chapter_title: str | None = None, section_mode: str | None = None):
        super().__init__(text, style)
        self.track_kind = track_kind
        self.track_level = track_level
        self.track_label = track_label or text
        self.chapter_title = chapter_title
        self.section_mode = section_mode


class HaliteReportDoc(BaseDocTemplate):
    """Custom MultiBuild Document implementing exact FAST-NUCES Handbook pagination & headers."""

    def __init__(self, filename: str, index_store: dict[str, Any], **kw: Any):
        super().__init__(
            filename,
            pagesize=A4,
            leftMargin=MARGIN_L,
            rightMargin=MARGIN_R,
            topMargin=MARGIN_T,
            bottomMargin=MARGIN_B,
            title="Halite: AI-Powered Maintenance Diagnostics and Asset Intelligence Platform (F26-131)",
            author="Shahmeer Atif, Muhammad Umar, Muhammad Usman Al Haq",
            subject="FYP-1 Final Report (FAST-NUCES)",
            **kw,
        )
        self.index_store = index_store
        self._first_frontmatter_pdf_page: int | None = None
        self._first_body_pdf_page: int | None = None
        self._current_chapter_title: str = ""
        self._is_chapter_first_page: bool = False
        self._current_mode: str = "cover"
        self._collected_toc: list[tuple[int, str, str]] = []
        self._collected_lof: list[tuple[str, str]] = []
        self._collected_lot: list[tuple[str, str]] = []

        frame = Frame(MARGIN_L, MARGIN_B, CONTENT_W, CONTENT_H, id="normal_frame",
                      leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)

        self.addPageTemplates([
            PageTemplate(id="cover", frames=[frame], onPageEnd=self._draw_cover),
            PageTemplate(id="blank", frames=[frame], onPageEnd=self._draw_cover),
            PageTemplate(id="frontmatter", frames=[frame], onPageEnd=self._draw_frontmatter),
            PageTemplate(id="body", frames=[frame], onPageEnd=self._draw_body),
        ])

    def handle_documentBegin(self) -> None:
        super().handle_documentBegin()
        self._first_frontmatter_pdf_page = None
        self._first_body_pdf_page = None
        self._current_chapter_title = ""
        self._is_chapter_first_page = False
        self._current_mode = "cover"
        self._collected_toc = []
        self._collected_lof = []
        self._collected_lot = []

    def _page_label(self) -> str:
        pdf_page = self.page
        if self._current_mode == "frontmatter":
            # Page 1 is Title Page, Page 2 is required Blank Page; frontmatter starts on Page 3 -> Roman 'i'
            start_pg = self._first_frontmatter_pdf_page or 3
            return int_to_roman(max(1, pdf_page - start_pg + 1))
        if self._current_mode == "body":
            if self._first_body_pdf_page is None:
                self._first_body_pdf_page = pdf_page
            return str(max(1, pdf_page - self._first_body_pdf_page + 1))
        return ""

    def afterFlowable(self, flowable: Any) -> None:
        if not isinstance(flowable, TrackedParagraph):
            return
        if flowable.section_mode:
            self._current_mode = flowable.section_mode
            if flowable.section_mode == "frontmatter" and self._first_frontmatter_pdf_page is None:
                self._first_frontmatter_pdf_page = self.page
            if flowable.section_mode == "body" and self._first_body_pdf_page is None:
                self._first_body_pdf_page = self.page
        if flowable.chapter_title:
            self._current_chapter_title = flowable.chapter_title
            self._is_chapter_first_page = True

        lbl = self._page_label()
        if flowable.track_kind == "toc":
            self._collected_toc.append((flowable.track_level, flowable.track_label, lbl))
        elif flowable.track_kind == "lof":
            self._collected_lof.append((flowable.track_label, lbl))
        elif flowable.track_kind == "lot":
            self._collected_lot.append((flowable.track_label, lbl))

    def handle_pageEnd(self) -> None:
        # Flush updated index lists so multiBuild knows when page numbers converge
        self.index_store["toc"] = list(self._collected_toc)
        self.index_store["lof"] = list(self._collected_lof)
        self.index_store["lot"] = list(self._collected_lot)
        super().handle_pageEnd()
        # Any next page in the same chapter is no longer the chapter's first page
        self._is_chapter_first_page = False

    def _draw_cover(self, canvas, doc) -> None:
        pass  # Title page has no page number or running header

    def _draw_frontmatter(self, canvas, doc) -> None:
        canvas.saveState()
        start_pg = self._first_frontmatter_pdf_page or 3
        roman_num = int_to_roman(max(1, doc.page - start_pg + 1))
        canvas.setFont("TNR", 10)
        canvas.setFillColor(SLATE)
        canvas.drawCentredString((MARGIN_L + PAGE_W - MARGIN_R) / 2.0, MARGIN_B * 0.55, roman_num)
        canvas.restoreState()

    def _draw_body(self, canvas, doc) -> None:
        if self._first_body_pdf_page is None:
            self._first_body_pdf_page = doc.page
        arabic = doc.page - self._first_body_pdf_page + 1

        # Handbook p. 22: No page number / running header on the first page of a chapter/appendix
        if self._is_chapter_first_page:
            return

        canvas.saveState()
        header_y = PAGE_H - MARGIN_T + 22
        rule_y = PAGE_H - MARGIN_T + 14

        # Odd page -> Report Title; Even page -> Chapter/Appendix Title (Handbook p. 22)
        raw_title = html.unescape(self._current_chapter_title or REPORT_TITLE_SHORT)
        header_text = REPORT_TITLE_SHORT if (arabic % 2 == 1) else raw_title
        canvas.setFont("TNR-Italic", 9)
        canvas.setFillColor(MUTED)
        canvas.drawString(MARGIN_L, header_y, header_text[:90])

        # Page number top-right per Handbook p. 22
        canvas.setFont("TNR", 10)
        canvas.setFillColor(colors.black)
        canvas.drawRightString(PAGE_W - MARGIN_R, header_y, str(arabic))

        canvas.setStrokeColor(BORDER)
        canvas.setLineWidth(0.5)
        canvas.line(MARGIN_L, rule_y, PAGE_W - MARGIN_R, rule_y)
        canvas.restoreState()


def make_table(
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float],
    styles: dict[str, ParagraphStyle],
    right_cols: set[int] | None = None,
    center_cols: set[int] | None = None,
    repeat_rows: int = 1,
    compact: bool = False,
) -> Table:
    right_cols = right_cols or set()
    center_cols = center_cols or set()

    hdr_l = styles["CellHeaderCompact"] if compact else styles["CellHeader"]
    hdr_r = styles["CellHeaderCompactRight"] if compact else styles["CellHeaderRight"]
    cell_l = styles["CellCompact"] if compact else styles["Cell"]
    cell_r = styles["CellCompactRight"] if compact else styles["CellRight"]
    cell_c = styles["CellCompactCenter"] if compact else styles["CellCenter"]
    pad_x = 2.5 if compact else 4
    pad_y = 2.5 if compact else 3

    header_row = [
        Paragraph(h, hdr_r if i in right_cols else hdr_l)
        for i, h in enumerate(headers)
    ]
    data = [header_row]
    for row in rows:
        data_row = []
        for i, cell in enumerate(row):
            st = cell_r if i in right_cols else (
                cell_c if i in center_cols else cell_l
            )
            txt = str(cell).replace("_", "_<font size=1> </font>") if "_" in str(cell) and "<" not in str(cell) else str(cell)
            data_row.append(Paragraph(txt, st))
        data.append(data_row)

    tbl = Table(data, colWidths=col_widths, repeatRows=repeat_rows, splitByRow=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ROW_ALT]),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("LINEBELOW", (0, 0), (-1, 0), 1.0, NAVY),
        ("LEFTPADDING", (0, 0), (-1, -1), pad_x),
        ("RIGHTPADDING", (0, 0), (-1, -1), pad_x),
        ("TOPPADDING", (0, 0), (-1, -1), pad_y),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad_y),
    ]))
    return tbl


def scaled_image(img_path: Path, max_w: float = CONTENT_W, max_h: float = 280.0) -> Image:
    with PILImage.open(img_path) as im:
        iw, ih = im.size
    ratio = min(max_w / float(iw), max_h / float(ih))
    return Image(str(img_path), width=iw * ratio, height=ih * ratio)


def build_index_table(entries: list[tuple], is_toc: bool, styles: dict[str, ParagraphStyle]) -> Table:
    """Render converged TOC / LOF / LOT entries as clean right-aligned page-number tables."""
    if not entries:
        entries = [(1, "Initializing index...", "1")] if is_toc else [("Initializing list...", "1")]
    rows = []
    for item in entries:
        if is_toc:
            lvl, label, pg = item
            st = styles["TOC1"] if lvl == 1 else styles["TOC2"]
        else:
            label, pg = item
            st = styles["TOC2"]
            st = ParagraphStyle("ListRow", parent=styles["TOC2"], leftIndent=0)
        rows.append([Paragraph(label, st), Paragraph(str(pg), styles["TOCRight"])])

    tbl = Table(rows, colWidths=[CONTENT_W - 42, 42])
    tbl.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#E2E8F0")),
    ]))
    return tbl
