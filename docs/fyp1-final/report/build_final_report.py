"""Build the unified, handbook-compliant FYP-1 Final Report PDF:
docs/fyp1-final/FYP1-FinalReport-F26-131-Halite.pdf
"""
from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    CondPageBreak,
    Image,
    NextPageTemplate,
    PageBreak,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from report_layout import (
    BORDER,
    CALLOUT_BG,
    CONTENT_W,
    NAVY,
    ROW_ALT,
    SLATE,
    HaliteReportDoc,
    TrackedParagraph,
    build_index_table,
    build_styles,
    make_table,
    register_handbook_fonts,
    scaled_image,
)

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
OUT_PDF = HERE.parent / "FYP1-FinalReport-F26-131-Halite.pdf"


def make_story(index_store: dict[str, list], styles: dict[str, ParagraphStyle]) -> list[Any]:
    story: list[Any] = []
    fig_counter = 0
    tbl_counter = 0

    def add_chapter(title: str, toc_label: str | None = None, mode: str = "body") -> None:
        story.append(PageBreak())
        story.append(
            TrackedParagraph(
                title,
                styles["H1"],
                track_kind="toc",
                track_level=1,
                track_label=toc_label or title,
                chapter_title=toc_label or title,
                section_mode=mode,
            )
        )

    def add_h2(title: str, track: bool = True) -> None:
        story.append(
            TrackedParagraph(
                title,
                styles["H2"],
                track_kind="toc" if track else None,
                track_level=2,
                track_label=title,
            )
        )

    def add_h3(title: str) -> None:
        story.append(Paragraph(title, styles["H3"]))

    def _fmt(text: str) -> str:
        return text.replace("<code>", '<font face="Mono" size="9.5">').replace("</code>", "</font>")

    def p(text: str, style_key: str = "Body") -> None:
        story.append(Paragraph(_fmt(text), styles[style_key]))

    def bullets(items: list[str]) -> None:
        for item in items:
            story.append(Paragraph(f"&bull;&nbsp;&nbsp;{_fmt(item)}", styles["Bullet"]))

    def add_fig(filename: str, caption: str, max_h: float = 240.0) -> None:
        nonlocal fig_counter
        fig_counter += 1
        img_path = ASSETS / filename
        lbl = f"Figure {fig_counter}: {caption}"
        story.append(CondPageBreak(max_h + 65))
        story.append(Spacer(1, 4))
        story.append(scaled_image(img_path, max_w=CONTENT_W, max_h=max_h))
        story.append(
            TrackedParagraph(
                lbl,
                styles["Caption"],
                track_kind="lof",
                track_label=lbl,
            )
        )

    def add_tbl(
        caption: str,
        headers: list[str],
        rows: list[list[str]],
        fractions: list[float],
        right_cols: set[int] | None = None,
        center_cols: set[int] | None = None,
    ) -> None:
        nonlocal tbl_counter
        tbl_counter += 1
        lbl = f"Table {tbl_counter}: {caption}"
        widths = [f * CONTENT_W for f in fractions]
        story.append(CondPageBreak(95))
        story.append(
            TrackedParagraph(
                lbl,
                styles["TableCaption"],
                track_kind="lot",
                track_label=lbl,
            )
        )
        story.append(make_table(headers, rows, widths, styles, right_cols=right_cols, center_cols=center_cols))
        story.append(Spacer(1, 8))

    # =========================================================================
    # TITLE PAGE (No header, no page number)
    # =========================================================================
    story.append(Spacer(1, 0.55 * inch))
    story.append(Paragraph("Project ID: F26-131", ParagraphStyle(
        "PidStyle", parent=styles["TitleMetaBold"], fontSize=13, spaceAfter=18
    )))
    story.append(Paragraph(
        "Halite: AI-Powered Maintenance Diagnostics<br/>and Asset Intelligence Platform",
        styles["TitleMain"],
    ))
    story.append(Spacer(1, 10))
    story.append(Paragraph("FYP-I Final Report (Version 2.0)", styles["SubtitleMain"]))
    story.append(Spacer(1, 0.45 * inch))

    story.append(Paragraph("<b>Project Team</b>", styles["TitleMetaBold"]))
    story.append(Paragraph("Shahmeer Atif (23I-0711)", styles["TitleMeta"]))
    story.append(Paragraph("Muhammad Umar (23I-0782)", styles["TitleMeta"]))
    story.append(Paragraph("Muhammad Usman Al Haq (23I-0585)", styles["TitleMeta"]))
    story.append(Spacer(1, 0.35 * inch))

    story.append(Paragraph("<b>Supervised By</b>", styles["TitleMetaBold"]))
    story.append(Paragraph("Syed Muhammad Saad Salman", styles["TitleMeta"]))
    story.append(Spacer(1, 0.65 * inch))

    story.append(Paragraph("<b>FAST School of Computing</b>", styles["TitleMetaBold"]))
    story.append(Paragraph(
        "National University of Computer and Emerging Sciences<br/>Islamabad, Pakistan<br/>December 2026",
        styles["TitleMeta"],
    ))

    # =========================================================================
    # FRONTMATTER (Roman page numbers: i, ii, iii...)
    # =========================================================================
    story.append(NextPageTemplate("frontmatter"))

    # --- Students' Submission ---
    add_chapter("Students' Submission", mode="frontmatter")
    p(
        "This report, entitled <i>Halite: AI-Powered Maintenance Diagnostics and Asset Intelligence Platform</i> "
        "(Project ID: <b>F26-131</b>), is submitted as the FYP-I Final Report in partial fulfillment of the requirements "
        "for the degree of BS Computer Science (Session 2023&ndash;2027) at FAST School of Computing, National University "
        "of Computer and Emerging Sciences (NUCES), Islamabad."
    )
    story.append(Spacer(1, 14))
    sub_rows = [
        [Paragraph("<b>Shahmeer Atif</b> (23I-0711)", styles["BodyLeft"]),
         [scaled_image(ASSETS / "sig_shahmeer.png", max_w=120, max_h=48),
          Paragraph("___________________________", styles["Cell"])]],
        [Paragraph("<b>Muhammad Umar</b> (23I-0782)", styles["BodyLeft"]),
         [scaled_image(ASSETS / "sig_umar.png", max_w=120, max_h=48),
          Paragraph("___________________________", styles["Cell"])]],
        [Paragraph("<b>Muhammad Usman Al Haq</b> (23I-0585)", styles["BodyLeft"]),
         [scaled_image(ASSETS / "sig_usman.png", max_w=120, max_h=48),
          Paragraph("___________________________", styles["Cell"])]],
    ]
    sub_tbl = Table(sub_rows, colWidths=[CONTENT_W * 0.50, CONTENT_W * 0.50])
    sub_tbl.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("LINEBELOW", (0, 0), (-1, -2), 0.35, BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(sub_tbl)

    # --- Anti-Plagiarism Declaration (Exact Handbook p. 19 + All 4 Verified Signatures) ---
    add_chapter("Anti-Plagiarism Declaration", mode="frontmatter")
    p(
        "This is to declare that the above FYP report produced under the title:<br/>"
        "<b>Halite: AI-Powered Maintenance Diagnostics and Asset Intelligence Platform (Project ID: F26-131)</b><br/>"
        "is the sole contribution of the authors and no part hereof has been reproduced on an as-is basis (cut and paste) "
        "which can be considered as plagiarism. All referenced parts have been used to argue the idea and have been cited "
        "properly. We will be responsible and liable for any consequence if violation of this declaration is determined."
    )
    p("<b>Date:</b> December 6, 2026")
    story.append(Spacer(1, 8))

    decl_rows = [
        [Paragraph("<b>Student 1</b><br/>Name: Shahmeer Atif (23I-0711)", styles["Cell"]),
         [scaled_image(ASSETS / "sig_shahmeer.png", max_w=115, max_h=44),
          Paragraph("_________________________________", styles["Cell"])]],
        [Paragraph("<b>Student 2</b><br/>Name: Muhammad Umar (23I-0782)", styles["Cell"]),
         [scaled_image(ASSETS / "sig_umar.png", max_w=115, max_h=44),
          Paragraph("_________________________________", styles["Cell"])]],
        [Paragraph("<b>Student 3</b><br/>Name: Muhammad Usman Al Haq (23I-0585)", styles["Cell"]),
         [scaled_image(ASSETS / "sig_usman.png", max_w=115, max_h=44),
          Paragraph("_________________________________", styles["Cell"])]],
        [Paragraph("<b>Supervisor (Faculty)</b><br/>Name: Syed Muhammad Saad Salman", styles["Cell"]),
         [scaled_image(ASSETS / "supervisor_signature.png", max_w=125, max_h=52),
          Paragraph("_________________________________<br/><i>Verified Supervisor Signature</i>", styles["Cell"])]],
    ]
    decl_tbl = Table(decl_rows, colWidths=[CONTENT_W * 0.52, CONTENT_W * 0.48])
    decl_tbl.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LINEBELOW", (0, 0), (-1, -2), 0.35, BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(decl_tbl)

    # --- Authors' Declaration ---
    add_chapter("Authors' Declaration", mode="frontmatter")
    p(
        "The authors declare that the software modules, empirical benchmarks, architectural documentation, and analysis "
        "presented in this FYP-I Final Report represent original team work conducted during 2026 under Project ID "
        "<b>F26-131</b>, and have not been submitted or presented previously to any other institution or organization. "
        "All third-party libraries, datasets, open-weight ML models, blinded AI audit protocols, and coding assistants "
        "are disclosed transparently in <b>Appendix B (Form 13)</b> in accordance with the FAST-NUCES BS FYP Handbook."
    )

    # --- Abstract (Strictly 111 words: Handbook rule 50 to 125 words) ---
    add_chapter("Abstract", mode="frontmatter")
    p(
        "Maintenance teams accumulate historical service reports whose diagnostic utility degrades when follow-up inspections "
        "supersede earlier component findings. Halite addresses this problem by combining an evidence-aware Neo4j maintenance "
        "knowledge graph and a PostgreSQL operational store across three vertical subsystems: (1) temporal-safe hybrid "
        "BM25 and dense evidence retrieval (<i>B5</i> Reciprocal Rank Fusion reaching 20.6% Top-1 and 40.4% Top-5 on "
        "held-out 2025 FAA correction pairs); (2) citation-masked conflict integrity with calibrated logistic routing "
        "(4.6% ECE, 85.2% automated workload); and (3) durable multi-turn diagnostic investigations with calibrated "
        "beliefs, Expected Information Gain questioning (+8.92 pp over random at budget 2), and sentence-level grounding "
        "checks validated across live continuous integration and deployment."
    )

    # --- Acknowledgments ---
    add_chapter("Acknowledgments", mode="frontmatter")
    p(
        "The Halite team expresses sincere gratitude to our faculty supervisor, <b>Syed Muhammad Saad Salman</b>, for "
        "consistent technical scrutiny, methodological feedback, and guidance on evidence rigor and academic honesty "
        "throughout FYP-I. We thank the Faculty Review Panel and the FYP Committee at FAST School of Computing, NUCES "
        "Islamabad, for structured evaluation criteria."
    )
    p(
        "We also acknowledge the United States Federal Aviation Administration (FAA) for maintaining the public-domain "
        "Service Difficulty Reporting (SDR) archive (17 U.S.C. &sect; 105), and the open-source communities maintaining "
        "FastAPI, Neo4j, PostgreSQL, React, FastEmbed, Ollama, scikit-learn, and Pytest."
    )

    # --- Executive Summary (~1.5 pages) ---
    add_chapter("Executive Summary", mode="frontmatter")
    p(
        "<b>Problem Statement.</b> Industrial and aviation maintenance technicians rely on years of unstructured textual "
        "service logs to diagnose faults. Keyword search fails to model temporal provenance: a retrieved repair report may "
        "later have been invalidated or replaced by a follow-up inspection naming a different root-cause component. Treating "
        "obsolete records as current facts&mdash;or allowing a language model to hallucinate unverified record identifiers&mdash;"
        "creates operational risk."
    )
    p(
        "<b>FYP-I Final Architecture &amp; Scope Delivery.</b> Moving beyond the single-year Mid-I vertical slice, Halite "
        "FYP-I Final delivers eight of nine proposal modules across full and functional-slice scopes (<b>M01</b> Auth/RBAC/Tenancy, "
        "<b>M02</b> Assets, <b>M03</b> Knowledge Graph with Part/System/Model hubs, <b>M04</b> Hybrid Retrieval &amp; Durable "
        "Investigations, <b>M05</b> Calibrated Record Integrity, <b>M06</b> Intake Slice, <b>M08</b> Descriptive Fleet Insights "
        "Slice, and <b>M09</b> Admin &amp; Ops Slice). Organized under strict vertical ownership (<i>Umar</i> for V1 Retrieval, "
        "<i>Shahmeer</i> for V2 Integrity and Platform Shell, <i>Usman</i> for V3 Investigations, Home Telemetry, and CI/CD), "
        "the system separates deterministic graph retrieval and risk-bounded decision rules from local LLM phrasing "
        "(<code>phi4-mini</code> 3.8B via Ollama)."
    )
    p(
        "<b>Summary of Held-Out Empirical Findings (2025 Frozen Split).</b> All three verticals independently audited their "
        "Mid-I flaws (V1 D1&ndash;D4, V2 D1&ndash;D10, V3 bounded runtime and calibration gaps) and executed strict "
        "submission-time temporal evaluations (2023 fit, 2024 tune/select, untouched 2025 test):"
    )
    bullets([
        "<b>V1 Retrieval &amp; Ranking (Muhammad Umar):</b> Hybrid RRF (<i>B5: B2+B3</i>) led across splits (27.0% Top-1 / 47.0% "
        "Top-5 on 2024 n=345; 20.6% Top-1 / 40.4% Top-5 on 2025 n=141), outperforming dense-only (18.4%) and graph-only (5.7%). "
        "Serving latency meets NFR-02 (p50 = 182.68 ms, p95 = 276.17 ms &le; 500 ms).",
        "<b>V2 Record Integrity (Shahmeer Atif):</b> Citation-masked (M2) evaluation showed a frozen deterministic rule (96.6% "
        "precision, 91.7% recall, 1.4% false-link rate) outperformed deployed <code>phi4-mini</code> (62.9% P, 80.9% R). Fitting "
        "L2 logistic confidence cut calibration error from 33.5% to <b>4.6% ECE</b>, automating 85.2% of pairs (4.0% raw / 0% "
        "blinded-audited wrong-link share among auto-links).",
        "<b>V3 Investigations &amp; Grounding (Muhammad Usman Al Haq):</b> Temperature-scaled softmax beliefs with an "
        "<i>other</i> bucket and stopping threshold (tau_answer = 0.80, g_min = 0.50 bits) reduced Top-3 wrong suggestions from "
        "74.52% (abstention off) to <b>1.27%</b> (Top-1 answered accuracy 71.43% vs 19.75% baseline at 4.46% coverage on n=157). "
        "Expected Information Gain outperformed random questioning by <b>+8.92 pp</b> at budget 2. Real 30-call staging "
        "<code>phi4-mini</code> verification achieved <b>96.97% (64/66)</b> valid in-evidence citations versus 0/47 without evidence.",
    ])
    p(
        "<b>CI/CD &amp; Release Honesty.</b> On GitHub main commit <code>94c204e</code> (310 non-merge commits across all three "
        "authors), automated CI passed Ruff lint, 9-module backend pytest coverage (<b>81.72%</b>, gate &ge; 80%), 359 Vitest "
        "frontend tests, Docker Compose real Neo4j/PostgreSQL integration, Playwright UI tests, automatic VM deployment, "
        "and live Vercel site verification."
    )

    # --- List of Abbreviations ---
    add_chapter("List of Abbreviations", mode="frontmatter")
    abbr_rows = [
        ["API", "Application Programming Interface"],
        ["ATA / JASC", "Air Transport Association / Joint Aircraft System-Component Code"],
        ["BM25", "Okapi Best Matching 25 Lexical Ranking Function"],
        ["CI / CD", "Continuous Integration / Continuous Deployment"],
        ["ECE", "Expected Calibration Error"],
        ["EIG", "Expected Information Gain (measured in Shannon bits)"],
        ["FAA", "United States Federal Aviation Administration"],
        ["FYP", "Final Year Project"],
        ["LLM", "Large Language Model"],
        ["M1 / M2", "Citation-Masking Levels 1 (light) and 2 (strict) in Record Integrity"],
        ["MRR / nDCG", "Mean Reciprocal Rank / Normalized Discounted Cumulative Gain"],
        ["RBAC", "Role-Based Access Control"],
        ["RRF", "Reciprocal Rank Fusion"],
        ["SDR", "Service Difficulty Report"],
        ["SPA", "Single-Page Application"],
        ["UAT / SUS", "User Acceptance Testing / System Usability Scale"],
    ]
    add_tbl("Abbreviations Used in the Report", ["Term", "Expansion"], abbr_rows, [0.24, 0.76])

    # --- Table of Contents / List of Figures / List of Tables ---
    add_chapter("Table of Contents", mode="frontmatter")
    story.append(build_index_table(index_store.get("toc", []), is_toc=True, styles=styles))

    add_chapter("List of Figures", mode="frontmatter")
    story.append(build_index_table(index_store.get("lof", []), is_toc=False, styles=styles))

    add_chapter("List of Tables", mode="frontmatter")
    story.append(build_index_table(index_store.get("lot", []), is_toc=False, styles=styles))

    # =========================================================================
    # BODY CHAPTERS (Arabic page numbers starting at 1; suppressed on Chapter 1 p.1)
    # =========================================================================
    story.append(NextPageTemplate("body"))

    # -------------------------------------------------------------------------
    # CHAPTER 1: INTRODUCTION AND PROJECT VISION
    # -------------------------------------------------------------------------
    add_chapter("Chapter 1: Introduction and Project Vision", mode="body")

    add_h2("1.1 Project Overview and Motivation")
    p(
        "Halite is an AI-powered maintenance diagnostics and asset-intelligence platform engineered for safety-aware decision "
        "support over historical service archives. Rather than indexing maintenance logs as a flat collection of isolated "
        "text blobs, Halite constructs a temporal and structural knowledge graph anchored on individual aircraft tails, "
        "chronological inspection chains, and verified correction links. When a technician enters an aircraft tail and symptom, "
        "Halite retrieves strictly prior evidence, ranks candidate components deterministically, isolates contradicted or "
        "superseded interventions, asks high-information clarifying questions when uncertain, and binds every narrative sentence "
        "back to stored source records."
    )
    p(
        "Halite is strictly a diagnostic <i>decision-support aid</i>. It never authorizes maintenance release, certifies "
        "airworthiness, or treats ranking scores as failure probabilities. Every metric and model status indicator exposed in "
        "the UI carries explicit operational meaning and provenance."
    )

    add_h2("1.2 Problem Statement")
    p(
        "Given an identified physical asset (aircraft tail), a natural-language symptom, and a large archive of multi-year "
        "FAA Service Difficulty Reports (SDRs) in which follow-up filings frequently revise, contradict, or supersede earlier "
        "diagnoses, design and validate an end-to-end platform that: (1) prevents temporal data leakage during retrieval and "
        "evaluation, (2) detects and governs superseding record relationships with risk-bounded human-in-the-loop review, "
        "and (3) sustains durable multi-turn diagnostic investigations capable of calibrated abstention and verifiable "
        "sentence-level citation grounding."
    )

    add_h2("1.3 Project Objectives and FYP-I Completion Status")
    p(
        "All thirteen objectives defined in the initial proposal remain active. Table 2 summarizes objective-level progress "
        "at FYP-I Final, showing eleven objectives fully or substantially completed and verified on live staging or frozen "
        "held-out benchmarks, with Objectives 9 and 10 scoped primarily for FYP-II."
    )
    obj_rows = [
        ["1", "Structured maintenance knowledge graph", "Met", "2,079 records, 118 aircraft, 300 Parts, 159 Systems, 13 AircraftModels in Neo4j Aura"],
        ["2", "Record ingestion and normalization", "Met (Slice)", "FAA CSV ingest, coded-field parser, free-text &amp; .txt intake slice (PDF dropped after pypdf cleanup)"],
        ["3", "Asset-aware historical retrieval", "Met", "Same-tail chronology (PRECEDED_BY) + same-model fleet graph + D1-fixed exclusion"],
        ["4", "Semantic & hybrid retrieval", "Met", "B2 BM25 + B3 FastEmbed (bge-small-en-v1.5) + B5 RRF beating dense/graph baselines"],
        ["5", "Evidence-aware diagnostic ranking", "Met", "Deterministic B5/B1 ranking + calibrated softmax beliefs with explicit Other bucket"],
        ["6", "Interactive conversational investigation", "Met", "PostgreSQL persistent sessions, multi-turn belief shift, EIG questioning, A4 PDF report"],
        ["7", "Detect superseded & contradictory findings", "Met", "Rule R1 + citation-masked M2 benchmark + calibrated logistic confidence (4.6% ECE)"],
        ["8", "Human review for uncertain decisions", "Met", "Paginated Review Workbench with rationale-enforced Reject & immutable audit trail"],
        ["9", "Educational diagnostic scenarios (Academy)", "FYP-II", "Consent-gated closed-session cases prepared at data contract boundary"],
        ["10", "Recurring-fault and fleet analytics", "Partial", "Descriptive Fleet Insights (/app/integrity/insights) live; full drilldown & UAT in FYP-II"],
        ["11", "Secure multi-user SaaS application", "Met (FYP-I)", "JWT + Argon2 + RBAC + PostgreSQL tenancy & cross-user 403/404 isolation live"],
        ["12", "Evaluation against controlled baselines", "Met", "Leakage-free 2023/2024/2025 protocol implemented & frozen across V1, V2, and V3"],
        ["13", "Automated CI/CD & release verification", "Met", "Ruff, 81.72% pytest cov, 359 Vitest, Docker Compose + Playwright, live CD"],
    ]
    add_tbl("Project Objectives and Verified FYP-I Final Status", ["#", "Objective", "Status", "Verified Evidence"], obj_rows, [0.06, 0.30, 0.14, 0.50], center_cols={0})

    add_h2("1.4 Updated Scope of Nine System Modules")
    p(
        "Per university criteria, FYP-I Final requires meaningful implementation of at least 60% of committed scope. Across "
        "the nine proposal modules (Table 3), eight modules are delivered either completely (5 full) or as verified functional "
        "slices (3 slices), leaving only M07 (Technician Academy) and expanded M08/M09 analytics/enterprise features as planned FYP-II deliverables."
    )
    mod_rows = [
        ["M01", "Workspace & Identity", "Shahmeer / Umar", "Met", "PostgreSQL users/orgs, Argon2 passwords, JWT, invites, RBAC (/app/team)"],
        ["M02", "Assets & History", "Shahmeer", "Met", "118 aircraft, searchable fleet records, chronological tail view, validity badges"],
        ["M03", "Knowledge Graph", "Umar", "Met", "Neo4j Aura subgraph visualization + Part/System/Model taxonomy overlay"],
        ["M04", "Diagnostics & Investigations", "Usman / Umar", "Met", "Evidence Search (B1&ndash;B5), Eval Lab, Conversational Investigations, EIG, Grounding, PDF"],
        ["M05", "Record Integrity", "Shahmeer", "Met", "Rule R1 links, M2 features, INTEGRITY_POLICY toggle, Review Workbench, Open Cases"],
        ["M06", "Report Intelligence", "Shahmeer / Usman", "Slice Met", "CSV batch upload, single-record form, coded FAA backfill, free-text &amp; .txt intake"],
        ["M07", "Technician Academy", "Usman", "FYP-II", "RQ5 prospective training study using consented closed sessions scheduled in FYP-II"],
        ["M08", "Fleet Analytics", "Shahmeer", "Slice Met", "Descriptive monthly & ATA trends and repeat faults (/app/integrity/insights), non-predictive label"],
        ["M09", "Administration & Ops", "Usman / Umar", "Slice Met", "TeamAccess invites, /api/health runtime honesty contract, /api/ops/logs telemetry"],
    ]
    add_tbl("Scope and Delivery Status of Proposal Modules (M01&ndash;M09)", ["ID", "Module", "Owner(s)", "Status", "Implemented Capability"], mod_rows, [0.08, 0.21, 0.17, 0.12, 0.42])

    add_h2("1.5 Ethical, Legal, Privacy, and DEI Considerations")
    bullets([
        "<b>Airworthiness &amp; Safety Guardrails:</b> Outputs state explicitly that rankings reflect historical support rather than "
        "certified failure probabilities; degraded-mode explanations display explicit banners when local LLM inference is unavailable.",
        "<b>Public-Domain Corpus Hygiene:</b> Raw FAA SDR dumps are public domain (17 U.S.C. &sect; 105), excluded from git, "
        "and fetched reproducibly via <code>backend/scripts/fetch_sdr_data.py</code>.",
        "<b>Privacy &amp; Least-Privilege Isolation:</b> Authenticated investigation sessions are isolated per user/organization in "
        "PostgreSQL; client logout purges local session artifacts; cross-user lookups return HTTP 404 to avoid existence leakage.",
        "<b>Honest Empirical Disclosure:</b> Circular Mid-I F1 (0.762) was retired openly (CHG-003), AI-assisted label audits are "
        "disclosed explicitly alongside kappa statistics (never masqueraded as human labels), and marginal failures (e.g., 10.01% "
        "Clopper-Pearson upper bound) are reported without omission.",
    ])

    # -------------------------------------------------------------------------
    # CHAPTER 2: RESEARCH ON EXISTING SOLUTIONS & COMPLEX COMPUTING PROBLEM
    # -------------------------------------------------------------------------
    add_chapter("Chapter 2: Research on Existing Solutions and Complex Problem", mode="body")

    add_h2("2.1 Literature & Methodological Positioning")
    p(
        "Halite bridges three active lines of applied computing research while addressing specific failure modes observed in "
        "real aviation maintenance text:"
    )
    bullets([
        "<b>Graph-Constrained &amp; Hybrid RAG (Lewis et al., 2020; Asai et al., 2023; Edge et al., 2024):</b> Standard dense RAG "
        "retrieves semantically similar passages but overlooks entity topology and temporal invalidation. Halite constrains "
        "candidate pools via tail/model structure and fuses lexical BM25 with FastEmbed dense vectors via parameter-free RRF.",
        "<b>Confidence Calibration &amp; Selective Classification (Guo et al., 2017; Geifman &amp; El-Yaniv, 2017):</b> Uncalibrated "
        "heuristic scores over-predict certainty when candidates are missing. Halite applies temperature-scaled softmax with an "
        "explicit <i>other</i> probability mass (V3) and L2 logistic calibration for integrity links (V2), bounding error via selective abstention.",
        "<b>Attributable Generation &amp; Citation Verification (Rashkin et al., 2023; Min et al., 2023; Es et al., 2024):</b> "
        "Separates identifier existence (graph membership) from textual support (sentence span alignment and lexical/semantic thresholds).",
    ])

    add_h2("2.2 Three-Year FAA SDR Data Profiling & Correction Ground Truth")
    p(
        "Unlike Mid-I (which inspected only 2,079 records / 141 pairs from 2025), FYP-I Final processes three complete FAA SDR "
        "annual exports (2023, 2024, 2025) totaling approximately 196,000 raw filings and 981 extracted correction pairs where "
        "a supplemental report explicitly begins with <code>SUPPLEMENTAL REPORT FOR &lt;record_id&gt;</code>. Auditing these 981 pairs "
        "revealed two crucial properties that motivated CHG-002 and CHG-005: (1) original and correcting reports share the same "
        "<code>DifficultyDate</code> (occurrence date) and can only be separated temporally using <code>SubmissionDate</code>; "
        "and (2) ~65.2% of correction pairs shift component classification (separating named-to-named part changes from blank-to-named completions)."
    )

    add_h2("2.3 Comparison of Existing Maintenance Retrieval Solutions")
    comp_rows = [
        ["Traditional CMMS", "Keyword / exact JASC fields", "No", "None", "Audit logs without causal correction links"],
        ["Flat Dense / Vector RAG", "Embedding cosine similarity", "No", "Optional LLM summary", "Surfaces superseded repairs equally with current ones"],
        ["External Cloud LLM Chat", "Prompted context / weights", "Ad hoc", "Opaque", "Hallucinates record IDs; leaks sensitive logs &amp; hits rate quotas"],
        ["<b>Halite (F26-131)</b>", "Hybrid B5 RRF + Neo4j Graph", "<b>Explicit SUPERSEDES + R1/M2</b>", "<b>Calibrated Softmax + EIG</b>", "<b>Graph-checked IDs + UTF-16 grounding spans</b>"],
    ]
    add_tbl("Comparison of Existing Approaches vs. Halite FYP-I Final", ["Approach", "Retrieval Basis", "Validity Tracking", "Uncertainty Policy", "Provenance &amp; Safety"], comp_rows, [0.20, 0.22, 0.18, 0.18, 0.22])

    add_h2("2.4 Complex Computing Problem Analysis")
    p(
        "Halite solves a genuine Complex Computing Problem extending far beyond CRUD persistence: (1) <b>Heterogeneous, "
        "shorthand-heavy free text</b> with blank initial part names and domain abbreviations (<code>IAW</code>, <code>C/W</code>, "
        "<code>XMTR</code>, <code>FSEU</code>); (2) <b>Non-monotonic temporal truth</b> where earlier findings become invalid "
        "only after later inspection reports arrive; (3) <b>Quadratic candidate spaces</b> across long-lived airframes (e.g., tail "
        "<code>813SK</code> with 153 records produces 11,628 ordered pairs); (4) <b>In-domain vs. out-of-set shift</b> where 71.97% of "
        "V3 test cases omit the eventual target component from top-10 candidate retrieval, making calibrated abstention mandatory; "
        "and (5) <b>Sub-second API responsiveness alongside heavy local 3.8B inference latency</b> on CPU-constrained infrastructure."
    )

    # -------------------------------------------------------------------------
    # CHAPTER 3: UPDATED SRS & TRACEABILITY MATRIX (Form 5 Clause 2)
    # -------------------------------------------------------------------------
    add_chapter("Chapter 3: Updated Software Requirements and Traceability", mode="body")

    add_h2("3.1 Use Case Evolution Since Mid-I")
    p(
        "Proposal use cases <code>UC-01</code> (Authentication), <code>UC-02</code> (Team/Asset governance), and descriptive "
        "slices of <code>UC-11</code> (Fleet Insights) and <code>UC-12</code> (Workspace Administration), which were deferred at "
        "Mid-I, have been integrated into Halite FYP-I Final alongside hardened multi-turn investigations (<code>UC-05/06</code>), "
        "server-audited conflict reviews (<code>UC-08</code>), and A4 printable case reports. Only <code>UC-10</code> (Interactive "
        "Learner Training Academy) remains deferred to FYP-II."
    )

    add_h2("3.2 Functional Requirements Traceability Matrix (FR-01 to FR-35)")
    p(
        "Table 5 presents all 35 proposal functional requirements with their updated FYP-I Final verification status, owning "
        "vertical, implementation module, and automated test evidence. Compared to Mid-I (16 Met, 8 Partial, 11 Deferred), FYP-I "
        "Final achieves <b>27 Met, 4 Partial, and 4 Deferred</b> (all 4 deferred items belong strictly to M07 Technician Academy)."
    )
    fr_rows = [
        ["FR-01", "Authenticate authorized users", "Shahmeer", "Met", "auth.py, auth_service.py; test_auth.py (Argon2 + JWT)"],
        ["FR-02", "Associate users with organizations", "Shahmeer", "Met", "identity.py; organization-scoped queries"],
        ["FR-03", "Enforce role-based permissions", "Shahmeer / Usman", "Met", "Technician/Supervisor/Admin RBAC; 403/404 isolation tests"],
        ["FR-04", "Prevent cross-tenant access", "Usman / Shahmeer", "Partial", "PostgreSQL sessions enforce org/user isolation; Neo4j graph tenancy FYP-II"],
        ["FR-05", "Register &amp; manage maintenance assets", "Shahmeer", "Met", "RegisterAircraft.jsx + POST /api/maintenance/assets (supervisor/admin); edit/delete FYP-II"],
        ["FR-06", "Chronological records per aircraft", "Shahmeer", "Met", "maintenance.py; PRECEDED_BY order; 404 unknown asset"],
        ["FR-07", "Search &amp; sort assets by identifier", "Shahmeer", "Met", "Assets.jsx + Assets.test"],
        ["FR-08", "Display record validity &amp; conflict state", "Shahmeer", "Met", "ServiceRecords.jsx + corrected-by banners &amp; R1 badges"],
        ["FR-09", "Accept CSV, single-form &amp; free-text/.txt intake", "Shahmeer", "Partial", "CSV + form + free-text/.txt intake slice; PDF/DOCX deferred FYP-II"],
        ["FR-10", "Extract structured &amp; coded FAA fields", "Shahmeer / Usman", "Partial", "CSV &amp; coded backfill (backfill_coded_fields.py); LLM field check"],
        ["FR-11", "Retain original immutable record text", "Shahmeer", "Met", "Reject/ingest preserve source FAA text verbatim"],
        ["FR-12", "Flag ambiguous or invalid intake fields", "Shahmeer", "Met", "Per-field validation alerts + skip breakdown in intake"],
        ["FR-13", "Create temporal &amp; taxonomy graph edges", "Umar", "Met", "ABOUT, PRECEDED_BY, INVOLVES, CONCERNS, OF_MODEL"],
        ["FR-14", "Traverse historical &amp; model subgraph", "Umar", "Met", "Graph.jsx + Part/System/Model toggle"],
        ["FR-15", "Expose edge provenance in graph", "Umar", "Met", "Ingest vs computed legend &amp; styling"],
        ["FR-16", "Accept natural-language symptom input", "Usman", "Met", "investigations / quick diagnose (1..4000 chars, 422 invalid)"],
        ["FR-17", "Hybrid lexical + dense evidence retrieval", "Umar", "Met", "B2 BM25 + B3 FastEmbed + B5 RRF; EvidenceSearchPage"],
        ["FR-18", "Deterministic ranking &amp; calibrated beliefs", "Umar / Usman", "Met", "B5 ranker + softmax temperature + Other bucket"],
        ["FR-19", "Display clickable supporting record refs", "Usman", "Met", "Citation links + UTF-16 source-word hover spans"],
        ["FR-20", "Ask EIG clarifying questions on ambiguity", "Usman", "Met", "live_questions.py EIG selection, 3-question cap, g_min=0.50"],
        ["FR-21", "Verify citations &amp; sentence grounding", "Usman", "Met", "citation_validation.py + grounding.py runtime states"],
        ["FR-22", "Persist durable investigation sessions", "Usman", "Met", "PostgreSQL sessions/turns/snapshots + A4 PDF report"],
        ["FR-23", "Compare new records with earlier candidates", "Shahmeer", "Met", "integrity/candidates.py (same asset, earlier submission)"],
        ["FR-24", "Classify conflict &amp; extract R1 citations", "Shahmeer", "Met", "integrity/citations.py Rule R1 + classify.py"],
        ["FR-25", "Route uncertain pairs with calibrated policy", "Shahmeer", "Met", "integrity/{calibrate,policy,live_policy}.py; INTEGRITY_POLICY"],
        ["FR-26", "Record supervisor decisions with rationale", "Shahmeer", "Met", "ReviewQueue.jsx; mandatory note on Reject; server-confirmed"],
        ["FR-27", "Full actor &amp; timestamp audit trail", "Shahmeer", "Met", "integrity_db review_decisions + audit_events table"],
        ["FR-28", "Start a structured learner training case", "Usman", "Deferred", "FYP-II M07 (RQ5 consented closed-session bank)"],
        ["FR-29", "Record technician learner steps", "Usman", "Deferred", "FYP-II M07"],
        ["FR-30", "Provide evidence-linked learner feedback", "Usman", "Deferred", "FYP-II M07"],
        ["FR-31", "Store learner completion &amp; mastery log", "Usman", "Deferred", "FYP-II M07"],
        ["FR-32", "Display descriptive monthly &amp; ATA trends", "Shahmeer", "Partial", "Fleet Insights (/app/integrity/insights) slice live; export FYP-II"],
        ["FR-33", "Identify repeated faults on same aircraft", "Shahmeer", "Met", "insights.py repeat-fault rollups verified"],
        ["FR-34", "Filter records by asset, component, date", "Shahmeer / Umar", "Met", "ServiceRecords &amp; EvidenceSearch filters live"],
        ["FR-35", "Explicitly label descriptive vs predictive stats", "Shahmeer", "Met", "UI &amp; API disclaimer on Fleet Insights page"],
    ]
    add_tbl("Functional Requirements Traceability Matrix (FR-01 to FR-35)", ["ID", "Requirement", "Owner", "Status", "Implementation &amp; Verification"], fr_rows, [0.09, 0.29, 0.14, 0.10, 0.38])

    add_h2("3.3 Non-Functional Requirements Traceability Matrix (NFR-01 to NFR-10)")
    nfr_rows = [
        ["NFR-01", "Service availability &amp; health transparency", "Met", "/api/health contract checked by verify-production-site.yml"],
        ["NFR-02", "Retrieval API latency p95 &le; 500 ms", "Met", "Measured latency_mid_heuristic.json: p50=182.68 ms, p95=276.17 ms; home ?view=summary 3.3 KB"],
        ["NFR-03", "LLM diagnostic latency measured cleanly", "Met", "600s staging reference run 47524371435: 30/30 ok (prose 206.16s); M4 7B 60/60 ok (prose 16.30s–24.92s)"],
        ["NFR-04", "Backend code coverage &ge; 80%", "Met", "CI run 47530756362 enforces &ge;80% across 9 modules; achieved 81.72%"],
        ["NFR-05", "Zero unauthorized cross-tenant access", "Met", "RBAC + PostgreSQL session org scoping + 403/404 isolation tests pass (graph tenancy FYP-II)"],
        ["NFR-06", "Safe degradation on external/model faults", "Met", "Bounded retries, 503 stateless guard, explicit allow_degraded fallback"],
        ["NFR-07", "Zero unverified citations presented as fact", "Met", "Graph ID check + grounding_runtime audit marks"],
        ["NFR-08", "Formal SUS / human usability testing", "FYP-II", "Clean UI heuristics implemented; formal technician UAT scheduled FYP-II"],
        ["NFR-09", "Reproducible setup &amp; CI verification", "Met", "Docker Compose real-graph/Postgres smoke + Playwright E2E green"],
        ["NFR-10", "Actor &amp; timestamp traceability on reviews", "Met", "PostgreSQL audit_events + reviewed_by persisted per action"],
    ]
    add_tbl("Non-Functional Requirements Traceability Matrix (NFR-01 to NFR-10)", ["ID", "Requirement", "Status", "Verification Evidence"], nfr_rows, [0.09, 0.31, 0.12, 0.48])

    # -------------------------------------------------------------------------
    # CHAPTER 4: ITERATION PLAN, VERTICAL ARCHITECTURE & DESIGN EVOLUTION
    # -------------------------------------------------------------------------
    add_chapter("Chapter 4: Iteration Plan, Architecture, and Design Evolution", mode="body")

    add_h2("4.1 Vertical Ownership & Inter-Module Contracts")
    p(
        "In response to FAST-NUCES guidance ensuring every team member owns schema design, backend logic, user interface, "
        "automated testing, and empirical validation end-to-end (DEC-20261120 / CHG-001), Halite transitioned from horizontal "
        "layers to three isolated vertical slices mediated by explicit service interfaces:"
    )
    bullets([
        "<b>Vertical 1 &mdash; Retrieval &amp; Ranking (Muhammad Umar):</b> <code>backend/retrieval/</code>, <code>backend/evaluation/</code>, "
        "<code>backend/common/faa_text.py</code>, Evidence Search, Evaluation Lab, and 3D Knowledge Graph taxonomy.",
        "<b>Vertical 2 &mdash; Record Integrity &amp; App Shell (Shahmeer Atif):</b> <code>backend/integrity/</code>, Conflict Engine, "
        "Authentication/RBAC shell, Review Workbench, Intake, Integrity Dashboard, Fleet Insights, and Open Cases.",
        "<b>Vertical 3 &mdash; Investigation Sessions &amp; CI/CD Infra (Muhammad Usman Al Haq):</b> <code>backend/investigation/</code>, "
        "Home Telemetry Dashboard, Conversational Investigations UI, EIG Questions, Grounding/Source Spans, Printable PDF Reports, "
        "Backend Vertical Prep, and GitHub Actions Coverage/Production Verification Gates.",
    ])

    add_fig("fig_system_architecture.png", "Halite FYP-1 Final Three-Vertical Production and Research Architecture.", max_h=245.0)

    add_h2("4.2 Major Design Evolution Since Mid-I (Form 5 Rationale)")
    evo_rows = [
        ["Circular Mid-I F1 (0.762) exposed answer inside 800-char prompt", "Strict citation-masked M2 benchmark + 2023/2024/2025 split + L2 calibration (V2)", "Eliminates leakage; drops ECE from 33.5% to 4.6% &amp; surfaces rule superiority"],
        ["Broken D1&ndash;D4 heuristic retrieval (UUID vs tail, symptom-blind scores)", "Frozen B0 vs fixed B1 vs B2 BM25 / B3 Dense / B5 RRF with knowledge-time filter (V1)", "Lifts 2025 Top-5 accuracy from 31.9% (B0/B1) to 40.4% (B5 RRF)"],
        ["Transient browser-only Copilot + slow Groq rate limits", "PostgreSQL session snapshots + EIG beliefs + Ollama phi4-mini + degraded fallback (V3)", "Enables exact replay, RBAC security, and graceful outage tolerance"],
        ["Legacy 1,185 KB Home JSON &amp; bloated 1.29 MB JS bundle", "Route lazy splitting (~954 KB), SWR cache, single-SQL ?view=summary (3.3 KB) (V3)", "Maintains sub-second UX on Vercel free tier without trimming features"],
    ]
    add_tbl("Design Evolution from FYP-I Mid to FYP-I Final", ["Mid-I Limitation", "FYP-I Final Design Decision", "Measured Engineering Benefit"], evo_rows, [0.30, 0.38, 0.32])

    add_h2("4.3 Dual-Store Persistence Schema (Neo4j Graph + PostgreSQL)")
    p(
        "<b>Neo4j Aura Graph Store</b> holds <b>2,079</b> operational <code>ServiceRecord</code> nodes linked via <code>ABOUT</code> "
        "edges to <b>118</b> <code>Asset</code> nodes, chronologically ordered per tail via <code>PRECEDED_BY</code>, and annotated "
        "by <b>300</b> normalized <code>Part</code> hubs (2,054 <code>INVOLVES</code> edges), <b>159</b> ATA <code>System</code> hubs "
        "(2,079 <code>CONCERNS</code> edges), and <b>13</b> <code>AircraftModel</code> nodes (118 <code>OF_MODEL</code> edges). "
        "Integrity decisions add immutable <code>SUPERSEDES</code> or <code>NOT_SUPERSEDES</code> edges."
    )
    p(
        "<b>PostgreSQL Relational Store</b> separates operational transactional integrity from graph traversal: "
        "<code>users</code>, <code>organisations</code>, <code>invites</code>, and <code>audit_events</code> (M01 identity/RBAC); "
        "<code>review_decisions</code> and <code>calibration_models</code> (V2 audit provenance); <code>evaluation_runs</code> "
        "(V1 benchmark persistence); and <code>diagnostic_sessions</code>, <code>session_turns</code>, and "
        "<code>session_snapshots</code> (V3 immutable replay state storing frozen beliefs, entropy, evidence IDs, and word spans). "
        "Figure 2 illustrates both stores and their cross-vertical relationships."
    )
    add_fig("fig_data_schema.png", "Dual-Store Persistence Schema Across Neo4j Aura Graph DB and PostgreSQL Relational Tables.", max_h=230.0)

    # -------------------------------------------------------------------------
    # CHAPTER 5: IMPLEMENTATION DETAILS, REPRODUCIBILITY & CI/CD
    # -------------------------------------------------------------------------
    add_chapter("Chapter 5: Implementation Details, Reproducibility, and CI/CD", mode="body")

    add_h2("5.1 Reproducible Setup & Environment Configuration")
    p(
        "To reproduce the live stack locally from commit <code>94c204e</code>, operators start PostgreSQL and Neo4j via "
        "<code>docker compose up -d</code>, configure <code>backend/.env</code> (connecting Neo4j URI, PostgreSQL DSN, JWT secret, "
        "<code>OLLAMA</code> / OpenAI-compatible local endpoint, and optional flags <code>RETRIEVAL_MODE</code>, "
        "<code>INTEGRITY_POLICY</code>, and <code>SESSION_GROUNDING_FILE</code>), install Python dependencies via "
        "<code>pip install -r backend/requirements-dev.txt</code>, and start the React Vite client pointing <code>VITE_API_URL</code> "
        "to the API gateway. Table 8 summarizes critical runtime toggles."
    )
    cfg_rows = [
        ["RETRIEVAL_MODE", "mid_heuristic (safe parity) / hybrid_rrf / bm25", "Selects active diagnostic ranking channel while preserving graceful BM25 fallback"],
        ["INTEGRITY_POLICY", "handweighted (staging default) / calibrated", "Selects legacy hand-weighted score or pre-registered calibrated logistic routing"],
        ["SESSION_GROUNDING_FILE", "empty (disabled) / experimental path", "Loads sentence-grounding calibration thresholds pending final human sign-off"],
        ["LLM_PROVIDER &amp; DEMO_MODE", "openai_compatible (phi4-mini) / false", "Selects local Ollama runtime or explicit deterministic mock mode for isolated tests"],
    ]
    add_tbl("Core Reproducibility Configuration Flags", ["Environment Flag", "Accepted Values", "Operational Role"], cfg_rows, [0.27, 0.28, 0.45])

    add_h2("5.2 Algorithmic Logic Across Verticals")
    p(
        "<b>V1 Hybrid Ranking (<code>backend/evaluation/</code> &amp; <code>retrieval/service.py</code>):</b> Raw narratives pass through "
        "<code>faa_text.split_symptom_and_finding</code> to strip post-hoc repair spoilers and extract <code>CITATION_RE</code> tokens. "
        "Okapi BM25 scores lexical term overlap while ONNX FastEmbed (<code>BAAI/bge-small-en-v1.5</code>) computes 384-d cosine "
        "similarity. Reciprocal Rank Fusion aggregates component rank positions via <code>score(p) = sum_r 1/(60 + rank_r(p))</code>, "
        "subject to strict knowledge-time filtering (<code>submitted_ts &lt; query_submitted_ts</code>) and <code>SUPERSEDES</code> demotion."
    )
    p(
        "<b>V2 Rule R1 &amp; Calibrated Integrity Engine (<code>backend/integrity/</code>):</b> Incoming reports are first scanned "
        "by <code>citations.py</code> (Rule R1): explicit FAA supplemental references link directly without an LLM call. For "
        "unannounced candidates, M2 masking strips citation headers/status boilerplate before feature extraction and optional "
        "3.8B classification. An L2-regularized logistic regressor fitted on 2023 and selected (L2 regularization and thresholds) on 2024 outputs posterior link probabilities; "
        "thresholds <code>t_high</code> and <code>t_low</code> (target false-link bound alpha=0.03) route ambiguous pairs cleanly to humans."
    )
    p(
        "<b>V3 Calibrated Beliefs, EIG &amp; Grounding (<code>backend/investigation/</code>):</b> Up to ten ranked component "
        "scores <i>s_i</i> are transformed via temperature-scaled softmax augmented with an explicit out-of-set mass <i>c</i>: "
        "<code>b_i = exp(s_i/T) / (exp(c/T) + sum_j exp(s_j/T))</code>, yielding residual mass <code>b_other</code>. If leading "
        "named belief <code>max(b_i) &ge; tau_answer (0.80)</code> with &ge;2 active evidence records, Halite answers. Otherwise, "
        "if budget (&le;3 questions) remains and best attribute maximizes Expected Information Gain "
        "<code>EIG(A) = H(B) - E_a[H(B|A=a)] &ge; g_min (0.50 bits)</code>, Halite asks a clarifying question; else it abstains safely. "
        "Prose generation runs strictly separated from decision logic behind a 2,048-byte prompt cap, <code>allow_degraded</code> "
        "fallback, citation graph check, and UTF-16 word-span highlighting (<code>grounding.py::source_matches</code>). "
        "Figure 3 depicts the complete end-to-end execution sequence across retrieval, deterministic policy, generation, and persistence."
    )
    add_fig("fig_investigation_sequence.png", "End-to-End Multi-Turn Investigation Sequence Across Vertical Ports and Persistence.", max_h=230.0)

    add_h2("5.3 CI/CD Pipeline, Live Deployment & Contribution Evidence")
    p(
        "Directly addressing the FYP Committee's CI/CD and individual-contribution requirements, Halite operates an automated "
        "GitHub Actions pipeline gating every pull request and commit to <code>main</code>. At head commit <code>94c204e</code>, "
        "<code>git shortlog</code> verifies <b>310 non-merge commits</b> across all three students: <b>Muhammad Usman Al Haq (152)</b>, "
        "<b>Shahmeer Atif (106)</b>, and <b>Muhammad Umar (52)</b>, cleanly segregated by vertical ownership."
    )
    add_fig("fig_cicd_pipeline.png", "Halite Automated CI/CD Verification Flow, Live Deployment Health, and Individual Commit History.", max_h=205.0)
    p(
        "Authoritative CI run <code>47530756362</code> passed all three workflows: (1) <b>Backend CI</b> (Ruff zero errors; Pytest "
        "across all 9 modules <code>api</code>, <code>agents</code>, <code>services</code>, <code>graph</code>, <code>db</code>, "
        "<code>investigation</code>, <code>integrity</code>, <code>retrieval</code>, <code>evaluation</code> reaching <b>81.72%</b> "
        "coverage against the 80% hard floor); (2) <b>Frontend CI</b> (359 Vitest tests + production Vite bundle); and "
        "(3) <b>Docker Compose Full-Stack Smoke + Playwright E2E</b> (real Neo4j + PostgreSQL verification and signed-in UI checks). "
        "Post-merge deployment workflow <code>47531100193</code> and live production probe <code>47531335111</code> verified "
        "<code>https://dev1.corp.curatech.pk/halite-api/api/health</code> matching exact commit <code>94c204e</code>."
    )

    # -------------------------------------------------------------------------
    # CHAPTER 6: TESTING EVIDENCE, EMPIRICAL BENCHMARKS & ERROR ANALYSIS
    # -------------------------------------------------------------------------
    add_chapter("Chapter 6: Testing Evidence, Empirical Benchmarks, and Error Analysis", mode="body")

    add_h2("6.1 Verification Across Functional, Edge, and Degraded Scenarios")
    test_rows = [
        ["V1 Evaluation Consistency", "test_umar_report_numbers.py, suite_b, protocol", "Leakage guard fails closed; all report stats match JSON logs verbatim"],
        ["V2 Integrity &amp; Review Lock", "test_integrity_*.py (unit, calibration, policy, heldout)", "2025 split hash-locked; empty reject note returns 422; human decisions immutable"],
        ["V3 Sessions, RBAC &amp; Degraded", "test_investigation_sessions.py, test_investigation_degraded.py", "Cross-user session access returns 404; LLM failure preserves ranking via fallback"],
        ["Frontend &amp; Live Browser E2E", "359 Vitest unit/integration + verify-production-site.cjs", "Dark/light themes, phone/desktop responsiveness, source hover highlights verified"],
    ]
    add_tbl("Automated Test & Edge-Case Verification Matrix", ["Verification Scope", "Executed Suites", "Observed Outcome"], test_rows, [0.26, 0.34, 0.40])

    add_h2("6.2 V1 Retrieval & Ranking Empirical Results (Muhammad Umar)")
    p(
        "Evaluated under strict submission-time leakage discipline across 2024 Selection (<code>n=345</code>, 7 skipped) and "
        "untouched 2025 Held-Out Test (<code>n=141</code>, 0 skipped), Hybrid RRF (<b>B5: B2+B3</b>) outperforms dense-only, "
        "graph-only, and frozen Mid-I baselines across both years (Table 10, Figure 5). Coordinate-ascent weight fitting "
        "(<b>B6</b>) collapsed onto pure BM25 on 2024 (<code>a_bm25=1.0</code>, <code>b_dense=0.0</code>) and trailed "
        "unweighted RRF on 2025 (19.1% vs 20.6%), confirming zero-parameter RRF avoids overfitting."
    )
    v1_rows = [
        ["B0 Mid Frozen", "20.0% / 32.5%", "14.9% [9.2, 20.6]", "27.7%", "31.9%"],
        ["B1 Mid Fixed (D1&ndash;D3)", "21.2% / 32.5%", "19.9% [13.5, 26.2]*", "28.4%", "31.9%"],
        ["B2 BM25 Lexical", "26.4% / 45.5%", "19.9% [12.8, 27.0]", "34.0%", "39.7%"],
        ["B3 Dense (bge-small)", "26.1% / 46.1%", "18.4% [12.1, 25.5]", "33.3%", "36.9%"],
        ["B4 Graph Scope Only", "6.4% / 17.4%", "5.7% [2.1, 9.9]", "10.6%", "13.5%"],
        ["<b>B5 Hybrid RRF (B2+B3)</b>", "<b>27.0% / 47.0%</b>", "<b>20.6% [14.2, 27.7]</b>", "<b>36.2%</b>", "<b>40.4%</b>"],
        ["B5 Triple RRF (B2+B3+B4)", "&mdash;", "19.1% [12.8, 26.2]", "34.8%", "39.7%"],
        ["B6 Fitted Linear (2024)", "24.4% / 47.5%", "19.1% [12.8, 26.2]", "32.6%", "39.7%"],
    ]
    add_tbl("V1 Suite B Accuracy Across 2024 Tune (n=345) and 2025 Held-Out Test (n=141)", ["Method", "2024 Top-1 / Top-5", "2025 Top-1 [95% CI]", "2025 Top-3", "2025 Top-5"], v1_rows, [0.27, 0.20, 0.25, 0.14, 0.14], right_cols={1, 2, 3, 4})
    add_fig("fig_v1_suite_b_2025.png", "V1 Suite B Resolution-Part Accuracy Across B0&ndash;B6 with 95% Bootstrap Intervals (n=141).", max_h=190.0)
    p(
        "<i>*Note: Standalone B1 rerun (suite_b_test_2025_with_b2.json) reached 19.9% Top-1 while the B0&ndash;B5 bundle matched 14.9%.</i> "
        "<b>RQ3 &amp; Latency:</b> Correction demotion (lambda=0.3) nudged 2024 correcting-part promotion from 87.5% to 88.1% (n=160) and "
        "tied at 90.2% (11.0% Top-1) on 2025 (n=82). Serving latency on 141 test queries achieved p50 = <b>182.68 ms</b> and "
        "p95 = <b>276.17 ms</b> (Target &le; 500 ms). Manual export of 30 2025 B2 failures identified symptom-to-root-cause "
        "vocabulary shift as the primary bottleneck (50.0%, 15/30), followed by part synonymy (20.0%, 6/30) and multi-cause "
        "blank-part logs (13.3%, 4/30)."
    )

    add_h2("6.3 V2 Record Integrity Empirical Results (Shahmeer Atif)")
    p(
        "Under pre-registered M2 citation masking on untouched 2025 pairs (520 pairs/decisions), a zero-LLM deterministic text rule "
        "achieved <b>96.6% [93.5, 99.3]</b> precision, <b>91.7% [87.3, 95.7]</b> recall, and <b>1.4% [0.3, 2.6]</b> false-link rate "
        "&mdash; beating the deployed 3.8B <code>phi4-mini</code> classifier (62.9% precision, 80.9% recall, 20.7% false-link rate) "
        "without overlapping intervals (Figure 6). Thirty analyzed errors traced misses to unannounced follow-ups lacking explicit "
        "contradiction phrasing (10/15) and false positives to left/right sibling location pairs (10/15)."
    )
    v2_rows = [
        ["Calibration Error (ECE, 2025 rank-1)", "<b>4.6% [3.8, 6.9]</b>", "33.5% [28.8, 39.2]"],
        ["Brier Score (2025 rank-1)", "<b>0.032 [0.019, 0.048]</b>", "0.359 [0.333, 0.385]"],
        ["Auto-accepted / Dismissed / Human Review", "75 / 368 / 77 (<b>85.2% automated</b>)", "Hand-weighted legacy routing (>0.7 almost all false)"],
        ["Wrong-link share in auto-accepted (n=75)", "4.0% raw (upper bound 10.01%); <b>0/75</b> after AI audit", "33.5% miscalibration gap"],
    ]
    add_tbl("V2 Held-Out 2025 Integrity Calibration & Risk-Bounded Policy Results", ["Metric (2025 Held-Out Split)", "L2 Fitted Policy (FYP-I Final)", "Legacy Hand-Weighted Score"], v2_rows, [0.36, 0.34, 0.30])
    add_fig("fig_v2_systems_2025.png", "V2 Held-Out 2025 M2 Detection Performance: Deterministic Rule vs. 3.8B Classifier.", max_h=175.0)
    add_fig("fig_v2_reliability_2025.png", "V2 Reliability Calibration Curve on 2025 Rank-1 Pairs (4.6% ECE vs. 33.5% Legacy).", max_h=175.0)
    add_fig("fig_v2_risk_coverage_2025.png", "V2 Selective Risk-Coverage Trade-Off at Primary Operating Point (alpha=0.03).", max_h=175.0)
    p(
        "<i>Transparent Boundary Disclosure:</i> Under raw benchmark labels, the 3/75 (4.0%) automatic error count yields a one-sided "
        "Clopper-Pearson upper bound of <b>10.01%</b>, crossing the 10% protocol target marginally due to sample size. A secondary "
        "pre-registered blinded audit by two AI raters (<code>Claude Opus</code> and <code>Sonnet</code>; agreement 52/52, 2025 "
        "kappa=1.00) classified all 3 flagged auto-links as genuine unannounced corrections (audited share 0/75, bound 3.9%); "
        "raw numbers remain primary pending human spot-checks."
    )
    v2_head_rows = [
        ["True corrections auto-linked", "144 (of 157 positives)", "72 (of 157 positives)"],
        ["Wrong links among auto-accepted", "5 of 149 (3.4%)", "3 of 75 (4.0% raw; 0/75 AI-audited)"],
        ["Sent to human review", "0 (binary accept/dismiss)", "77 (14.8% review load)"],
        ["True corrections silently dismissed", "13", "16 (10.2% of positives; exploratory)"],
    ]
    add_tbl(
        "Exploratory Head-to-Head Comparison (2025, n=520 pairs): Best Text Rule vs. Shipped Calibrated Policy",
        ["Outcome on 2025 Held-Out Pairs", "Best Rule (Top-1 Only)", "Calibrated Policy (alpha=0.03, t_high=0.9584)"],
        v2_head_rows,
        [0.42, 0.28, 0.30],
    )
    p(
        "<b>Why the Rule Beats the Shipped Policy &mdash; and Why Both Remain Needed (Exploratory):</b> As shown in Table 12, "
        "the frozen text rule dominates on raw 2025 counts because 2024 label noise (unlabelled real corrections blocking "
        "alpha=0.02) forced <code>t_high=0.9584</code> to be conservative. However, a binary text rule cannot output a calibrated "
        "probability, expose a configurable risk dial (<code>alpha/beta</code>), or compute a finite-sample Clopper-Pearson upper "
        "bound. Crucially, all 981 announced pairs originate from a single operator (<code>AALA</code>) where 787/981 supplementals "
        "copy the original narrative verbatim and append the update; collecting multi-operator labels via <code>review_decisions</code> "
        "is therefore an explicit FYP-II priority."
    )

    add_h2("6.4 V3 Investigation Sessions, EIG & Grounding Results (Muhammad Usman Al Haq)")
    p(
        "The frozen 2025 diagnostic policy test evaluated <b>157</b> correction pairs (140 originals, pre-access manifest hash "
        "verified) at Usman's pre-registered operating point (<code>tau_answer=0.80, g_min=0.50 bits</code>). Enabling calibrated "
        "abstention cut catastrophic Top-3 outcome misses across all cases from <b>74.52% to 1.27%</b> and raised accuracy among "
        "answered cases from <b>19.75% to 71.43% (5/7)</b> at 4.46% coverage (Table 13, Figure 9). Across fixed question budgets, "
        "EIG outperformed random questioning by <b>+8.92 pp</b> at budget 2 (21.02% vs 12.10%, 95% CI [3.07, 14.67]). Importantly, "
        "113/157 (71.97%) cases lacked the true outcome component in the top-10 candidate list&mdash;identifying upstream retrieval "
        "recall expansion as the key FYP-II priority."
    )
    v3_rows = [
        ["Answers / Total Cases", "7 / 157 (4.46% [1.32, 8.13])", "157 / 157 (100% [100, 100])"],
        ["Top-1 Accuracy Among Answers", "<b>71.43% [33.33, 100.0] (5/7)</b>", "19.75% [13.66, 26.18] (31/157)"],
        ["Top-3 Accuracy Among Answers", "<b>71.43% [33.33, 100.0] (5/7)</b>", "25.48% [18.40, 32.69] (40/157)"],
        ["Top-3 Wrong Suggestions / All Cases", "<b>1.27% [0.00, 3.33] (2/157)</b>", "74.52% [67.31, 81.60] (117/157)"],
        ["Mean Questions Asked / Case", "1.46 [1.35, 1.57]", "1.46 [1.35, 1.57]"],
    ]
    add_tbl("V3 Frozen 2025 Decision Layer Results (tau_answer=0.80, g_min=0.50 bits)", ["Measurement (n=157 pairs)", "Frozen 0.80 / 0.50 Policy", "Abstention Off Baseline"], v3_rows, [0.36, 0.34, 0.30])
    add_fig("fig_v3_frozen_2025_p1.png", "V3 Frozen 2025 Selective Accuracy vs. Coverage Trade-Off.", max_h=175.0)
    add_fig("fig_v3_frozen_2025_p2.png", "V3 Question Selection Budget Comparison: Expected Information Gain vs. Random.", max_h=175.0)
    add_fig("fig_v3_frozen_2025_p3.png", "V3 Retrieval Coverage Gap & Error Strata Breakdown (71.97% Top-10 Omission).", max_h=175.0)

    p(
        "<b>Blinded Grounding Calibration &amp; Real 600s Staging <code>phi4-mini</code> Comparison:</b> Scoring the 150-pair "
        "constructed FAA grounding packet with two independent blinded AI raters and a blinded adjudicator achieved 91.33% agreement "
        "(137/150, Cohen's <b>kappa = 0.8610</b>), fitting experimental thresholds (<code>theta_lo=0.40, theta_hi=1.00</code>) with "
        "<b>88.24% (45/51)</b> disjoint validation accuracy (<code>supported</code> P=100%, R=94.12%). Applying this scorer to 30 real "
        "<code>phi4-mini</code> completions at 600s deadline (GitHub Actions run <code>47524371435</code>, zero timeouts, Table 14) "
        "demonstrated that supplying retrieved graph evidence raised valid in-evidence citations from <b>0/47 (0%)</b> in the "
        "no-evidence baseline to <b>64/66 (96.97%)</b>, while still revealing 86.01% advisory/paraphrase weakness and slow CPU "
        "inference (mean 206.16 s evidence prose)&mdash;empirically justifying Halite's degraded deterministic fallback."
    )
    gnd_rows = [
        ["Completions Without Timeout (600s)", "20 / 20 (10 facts, 10 prose)", "10 / 10 (prose)"],
        ["Valid In-Evidence Citations", "<b>64 / 66 (96.97%)</b>", "0 / 47 (0.0%)"],
        ["Strict Unsupported + Uncited Rate", "123 / 143 (86.01%)", "47 / 47 (100.0%)"],
        ["Mean / Max Latency (CPU Staging)", "206.16 s mean / 265.37 s max (prose); 45.24 s (facts)", "59.92 s mean / 121.19 s max"],
    ]
    add_tbl("Real Staging phi4-mini 30-Call Grounding & Latency Reference (Run 47524371435)", ["Metric", "Evidence-Grounded Arm", "No-Evidence Baseline"], gnd_rows, [0.34, 0.36, 0.30])
    p(
        "<b>Apple M4 7B Interactive Model Comparison (<code>WP-S10</code>, PR #92):</b> Executing Usman's frozen 20-prompt, "
        "30-call comparison bundle directly on Shahmeer's Apple Silicon M4 (16 GiB RAM, local Ollama 0.31.1, experimental "
        "lexical thresholds <code>theta_lo=0.40, theta_hi=1.00</code>) yielded <b>60/60</b> valid completions with zero provider "
        "errors across two 7B candidates (Table 15). Compared against the 206.16 s CPU staging baseline (different hardware), both "
        "7B models deliver interactive demo latency (16.30 s to 24.92 s prose) with a clear speed-versus-citation trade-off: "
        "<code>qwen2.5:7b-instruct</code> is 34.6% faster (16.30 s mean prose; 6.65 s no-evidence baseline, 51/51 uncited) with 96.30% (26/27) in-evidence citations, whereas "
        "<code>mistral:7b-instruct</code> emits nearly twice as many citations (49/52, 94.23%) and lowers strict unsupported+uncited "
        "sentences from 92.05% to 77.11% (8.80 s no-evidence baseline, 52/52 uncited). Final model selection remains Usman's owner decision."
    )
    m4_rows = [
        ["qwen2.5:7b-instruct (7.6B)", "10/10 (4.75 s)", "10/10 (16.30 s mean / 15.50 s med)", "26/27 (96.30%)", "81/88 (92.05%)"],
        ["mistral:7b-instruct (7.2B)", "10/10 (5.79 s)", "10/10 (24.92 s mean / 25.09 s med)", "49/52 (94.23%)", "64/83 (77.11%)"],
    ]
    add_tbl(
        "Apple M4 Frozen 20-Prompt Interactive 7B Comparison (Evidence Arm + 10 No-Evidence Checks Each, 60/60 Ok)",
        ["Installed Model", "Facts Valid (Mean s)", "Prose Valid (Latency)", "In-Evidence Citations", "Unsupported + Uncited"],
        m4_rows,
        [0.24, 0.16, 0.24, 0.18, 0.18],
    )

    # -------------------------------------------------------------------------
    # CHAPTER 7: R&D CONTINUATION, FYP-2 PLAN, RISKS & LIMITATIONS
    # -------------------------------------------------------------------------
    add_chapter("Chapter 7: R&amp;D Continuation, FYP-II Plan, and Limitations", mode="body")

    add_h2("7.1 Structured FYP-II Engineering & Evaluation Plan")
    p(
        "To resolve the quantitative bottlenecks discovered in FYP-I Final, each vertical enters FYP-II with a pre-registered "
        "baseline and acceptance protocol (satisfying Form 5 Clause 6):"
    )
    bullets([
        "<b>V1 Retrieval Expansion (Umar):</b> Execute full 2,000-query multi-year Suite A/A-masked benchmark on staging VM corpus; "
        "mine causal <code>(SymptomPattern)-[:RESOLVED_BY]-&gt;(Part)</code> links from confirmed corrections to cut the 50% "
        "symptom-to-root-cause gap; ablate curated FAA abbreviations on 2024 tune; test cross-encoder top-candidate reranking.",
        "<b>V2 Integrity Hardening &amp; Reviewer Kappa (Shahmeer):</b> Enable <code>INTEGRITY_POLICY=calibrated</code> in production "
        "after staging re-triage dry-run; expand candidate classification from top-1 to top-3 (~8% recall recovery); add left/right "
        "location-token guard against sibling findings; conduct a 60-item human supervisor agreement study (Cohen's kappa).",
        "<b>V3 Grounding Sign-Off, Model Selection &amp; Academy Study (Usman):</b> Complete human spot-check of grounding labels before "
        "enabling <code>SESSION_GROUNDING_FILE</code>; record final interactive model choice from M4-verified 7B runs "
        "(<code>qwen2.5:7b-instruct</code> 16.30 s vs. <code>mistral:7b-instruct</code> 24.92 s, Table 15); expand upstream retrieval coverage beyond the 71.97% top-10 "
        "omission rate; launch M07 Technician Academy (RQ5) using consented closed investigations with pre/post learner testing.",
        "<b>Formal Usability Evaluation (NFR-08):</b> Conduct moderated task-completion and System Usability Scale (SUS &ge; 75) "
        "evaluation with domain reviewers across Assets, Review Workbench, and Conversational Investigations.",
    ])

    add_h2("7.2 Consolidated Threats to Validity, Risks, and Limitations")
    risk_rows = [
        ["Single-operator announcement skew", "V2 / V3", "All 2023&ndash;2025 supplemental headers come from operator AALA", "Unannounced evaluation relies on blinded audits rather than header presence alone"],
        ["Upstream top-10 omission (71.97%)", "V1 / V3", "Decision policy abstains cleanly when true part is missing", "Candidate expansion and causal symptom edges targeted in FYP-II Week 1&ndash;4"],
        ["AI-rater vs. human label boundary", "V2 / V3", "AI rater audits (kappa 0.86&ndash;1.00) cannot prove human truth", "Reported strictly as secondary/experimental pending human review sign-off"],
        ["CPU staging LLM latency (206s prose)", "V3", "3.8B inference on 2 vCPU VM exceeds interactive UX budgets", "Served safely via allow_degraded fallback on staging + M4 GPU/Unified RAM for live demo"],
        ["Marginal CI upper bound (10.01%)", "V2", "Small auto-accept sample (n=75) crosses 10% alpha boundary", "Retain default handweighted mode until top-3 expansion and larger held-out validation"],
    ]
    add_tbl("Threats to Validity, Technical Risks, and Controls", ["Limitation / Threat", "Vertical", "Impact", "Mitigation / Control"], risk_rows, [0.24, 0.11, 0.30, 0.35])

    # -------------------------------------------------------------------------
    # CHAPTER 8: USER MANUAL
    # -------------------------------------------------------------------------
    add_chapter("Chapter 8: System User Manual", mode="body")
    p(
        "Halite is accessed via the production web interface backed by <code>https://dev1.corp.curatech.pk/halite-api</code>. "
        "After signing in at <code>/login</code> with organization credentials, users navigate across six role-appropriate "
        "workspaces:"
    )
    bullets([
        "<b>Executive Home Dashboard (<code>/app</code>):</b> Displays live telemetry cards (Neo4j 2,079-record status, model mode, "
        "review queue counts, active ranker mode), recent investigation summaries (loaded via 3.3 KB <code>?view=summary</code>), "
        "and quick navigation links.",
        "<b>Assets &amp; Knowledge Graph (<code>/app/assets</code>, <code>/app/graph</code>):</b> Filter 118 aircraft by tail (e.g., "
        "<code>813SK</code>), inspect chronological FAA records with validity banners, and explore interactive 3D subgraphs toggling "
        "<code>Part / System / AircraftModel</code> taxonomy overlays.",
        "<b>Evidence Search &amp; Evaluation Lab (<code>/app/search</code>, <code>/app/evaluation</code>):</b> Compare Lexical BM25, "
        "Dense, Heuristic, and Hybrid RRF rankings side-by-side; inspect superseded warnings linking to correcting reports; "
        "examine 2024/2025 Evaluation Lab charts and Case Replay.",
        "<b>Conversational Investigations (<code>/app/investigations</code>, <code>/app/investigations/experiments</code>):</b> Open an aircraft case, "
        "discuss symptoms in a clean turn-by-turn thread paired with animated live Relative Support bars, answer EIG clarifying "
        "questions, hover cited sentences to illuminate UTF-16 source spans, export an escaped A4 PDF report on close, or inspect "
        "frozen experimental results on <code>/app/investigations/experiments</code>.",
        "<b>Record Integrity, Intake &amp; Fleet Insights (<code>/app/integrity/review</code>, <code>/app/review-queue</code>, "
        "<code>/app/integrity</code>, <code>/app/integrity/cases</code>, <code>/app/maintenance-ingest</code>, "
        "<code>/app/integrity/insights</code>):</b> Upload FAA CSV or free-text/.txt records with field checks, accept/reject proposed links "
        "(mandatory rationale on rejection), monitor ECE &amp; Open Cases, and inspect descriptive fleet trends.",
    ])

    # -------------------------------------------------------------------------
    # CHAPTER 9: CONCLUSIONS AND RECOMMENDATIONS
    # -------------------------------------------------------------------------
    add_chapter("Chapter 9: Conclusions and Recommendations", mode="body")
    p(
        "Halite FYP-I Final establishes that combining explicit graph provenance with calibrated, deterministic decision gates "
        "produces substantially safer and more transparent maintenance decision support than uncalibrated heuristics or "
        "unconstrained language-model generation:"
    )
    bullets([
        "<b>RQ1 &amp; RQ2 (Hybrid Retrieval):</b> Graph recency alone (<code>B4</code>: 5.7% Top-1) fails without symptom semantics, "
        "while zero-parameter Hybrid RRF combining lexical BM25 and CPU-efficient FastEmbed ONNX (<code>B5</code>: 20.6% Top-1, "
        "40.4% Top-5, p95 = 276.17 ms) outperforms every baseline cleanly on held-out 2025 pairs.",
        "<b>RQ3 &amp; Integrity Automation:</b> Under strict citation masking, deterministic text rules (96.6% P / 91.7% R) and "
        "calibrated L2 probabilities (4.6% ECE) enable ~85% automated candidate routing while surfacing genuine edge cases where "
        "3.8B classifiers struggle.",
        "<b>RQ4 &amp; Grounding Safety:</b> Calibrated abstention eliminates 98% of wrongful top-3 suggestions (74.52% down to 1.27%), "
        "EIG questioning boosts budget-constrained diagnosis by +8.92 pp, and graph-constrained prompts lift in-evidence citation "
        "accuracy from 0% to 96.97%.",
    ])
    p(
        "<b>Recommendations for FYP-II:</b> Prioritize expanding upstream candidate recall (solving the 71.97% top-10 omission gap "
        "and 50% symptom-to-root-cause mismatch), completing human review sign-off over AI-rater audit samples, deploying M4-verified "
        "7B&ndash;8B local inference, and executing controlled technician trials for the M07 Academy and SUS usability benchmarks."
    )

    # -------------------------------------------------------------------------
    # REFERENCES
    # -------------------------------------------------------------------------
    add_chapter("References", mode="body")
    refs = [
        "[1] A. Aamodt and E. Plaza, &ldquo;Case-based reasoning: Foundational issues, methodological variations, and system approaches,&rdquo; <i>AI Communications</i>, vol. 7, no. 1, pp. 39&ndash;59, 1994.",
        "[2] P. Lewis et al., &ldquo;Retrieval-augmented generation for knowledge-intensive NLP tasks,&rdquo; in <i>Advances in Neural Information Processing Systems (NeurIPS)</i>, 2020.",
        "[3] A. Asai, Z. Wu, Y. Wang, A. Sil, and H. Hajishirzi, &ldquo;Self-RAG: Learning to retrieve, generate, and critique through self-reflection,&rdquo; arXiv:2310.11511, 2023.",
        "[4] D. Edge et al., &ldquo;From local to global: A graph RAG approach to query-focused summarization,&rdquo; Microsoft Research / arXiv:2404.16130, 2024.",
        "[5] C. Guo, G. Pleiss, Y. Sun, and K. Q. Weinberger, &ldquo;On calibration of modern neural networks,&rdquo; in <i>Proceedings of ICML</i>, PMLR 70, pp. 1321&ndash;1330, 2017.",
        "[6] Y. Geifman and R. El-Yaniv, &ldquo;Selective classification for deep neural networks,&rdquo; in <i>Advances in Neural Information Processing Systems (NeurIPS)</i>, vol. 30, 2017.",
        "[7] H. Rashkin et al., &ldquo;Measuring attribution in natural language generation models,&rdquo; <i>Computational Linguistics</i>, vol. 49, no. 4, pp. 777&ndash;840, 2023.",
        "[8] S. Min et al., &ldquo;FActScore: Fine-grained atomic evaluation of factual precision in long form text generation,&rdquo; in <i>Proceedings of EMNLP</i>, 2023.",
        "[9] S. Es, J. James, L. Espinosa Anke, and S. Schockaert, &ldquo;RAGAs: Automated evaluation of retrieval augmented generation,&rdquo; in <i>EACL System Demonstrations</i>, pp. 150&ndash;158, 2024.",
        "[10] Federal Aviation Administration, &ldquo;Service Difficulty Reporting (SDR) System Data Archive (2023&ndash;2025),&rdquo; U.S. Dept. of Transportation, Public Domain under 17 U.S.C. &sect; 105.",
        "[11] FAST School of Computing, &ldquo;BS Final Year Project Handbook (3rd Edition),&rdquo; National University of Computer and Emerging Sciences (NUCES), Islamabad, August 2026.",
        "[12] C. J. Clopper and E. S. Pearson, &ldquo;The use of confidence or fiducial limits illustrated in the case of the binomial,&rdquo; <i>Biometrika</i>, vol. 26, no. 4, pp. 404&ndash;413, 1934.",
        "[13] J. Cohen, &ldquo;A coefficient of agreement for nominal scales,&rdquo; <i>Educational and Psychological Measurement</i>, vol. 20, no. 1, pp. 37&ndash;46, 1960.",
        "[14] I. P. Fellegi and A. B. Sunter, &ldquo;A theory for record linkage,&rdquo; <i>Journal of the American Statistical Association</i>, vol. 64, no. 328, pp. 1183&ndash;1210, 1969.",
        "[15] S. Robertson and H. Zaragoza, &ldquo;The probabilistic relevance framework: BM25 and beyond,&rdquo; <i>Foundations and Trends in Information Retrieval</i>, vol. 3, no. 4, pp. 333&ndash;389, 2009.",
        "[16] G. V. Cormack, C. L. A. Clarke, and S. Buettcher, &ldquo;Reciprocal rank fusion outperforms Condorcet and individual rank learning methods,&rdquo; in <i>Proceedings of SIGIR</i>, pp. 758&ndash;759, 2009.",
    ]
    for r in refs:
        story.append(Paragraph(r, styles["Ref"]))

    # -------------------------------------------------------------------------
    # APPENDIX A: FORM 10 — PANEL ACTION REGISTER (Exact Handbook p. 45)
    # -------------------------------------------------------------------------
    add_chapter("Appendix A: Form 10 &mdash; Panel Action Register", toc_label="Appendix A: Form 10 &mdash; Panel Action Register", mode="body")
    p(
        "Submitted in compliance with FAST-NUCES BS FYP Handbook (3rd Edition, Form 10, p. 45). Records proposal/Mid-I defense "
        "outcomes, formally logged methodological changes from Mid-I (CHG-001 to CHG-006), and internally verified engineering "
        "remediation actions (INT-001 to INT-007)."
    )
    f10_rows = [
        ["MID-001", "Mid-I Defense", "No panel change requests or negative comments; vertical slice approved cleanly", "All (logged Usman)", "Mid-I", "Done", "docs/work/usman/WORK_LOG.md; Mid report ch.3", "Accepted / Carry fwd"],
        ["CHG-001", "Proposal &sect;14", "Reorganize horizontal split into 3 end-to-end vertical sub-problems (V1/V2/V3)", "All", "FYP-1 Final", "Done", "DEC-20261120; 310 non-merge commits across 3 authors", "Carry fwd (panel confirm)"],
        ["CHG-002", "Proposal &sect;9.2", "Expand evaluation from 2,079 records to 3-year FAA temporal split (2023/2024/2025)", "Umar", "FYP-1 Final", "Done", "BENCHMARK_PROTOCOL.md; suite_b_*.json", "Carry fwd (panel confirm)"],
        ["CHG-003", "Proposal &sect;11.9 / Mid", "Retire circular F1 0.762; adopt citation-masked M2 benchmark + L2 ECE 4.6%", "Shahmeer", "FYP-1 Final", "Done", "RECORD_INTEGRITY_EVIDENCE.md; PR #81/#84/#85", "Carry fwd (panel confirm)"],
        ["CHG-004", "Proposal &sect;10.8", "Fix softmax+Other beliefs, Answer/Ask/Abstain gate (0.80/0.50), EIG questions", "Usman", "FYP-1 Final", "Done", "DECISION_LAYER_DESIGN.md; PR #48/#56", "Carry fwd (panel confirm)"],
        ["CHG-005", "Mid-I Report", "Separate named-to-named part shifts &amp; enforce SubmissionDate temporal split", "Umar / Shahmeer", "FYP-1 Final", "Done", "test_temporal_isolation.py; 981 pairs", "Carry fwd (panel confirm)"],
        ["CHG-006", "Timeline PDF", "Prioritize calibrated policy, EIG, grounding (Must); slice intake &amp; insights", "All", "FYP-1 Final", "Done", "Main commit 94c204e live on staging + Vercel", "Carry fwd (panel confirm)"],
        ["INT-001", "WP-S0 Audit", "Split vertical extension ports (graph/repo, db/models) &amp; retire software fixtures", "Usman", "FYP-1 Final", "Done", "PRs #27, #42, #43, #48; refactor-equivalence.json", "Internal QA Accepted"],
        ["INT-002", "WP-S1 Audit", "Separate JSON vs prose model modes; add allow_degraded &amp; 2,048-B prompt cap", "Usman", "FYP-1 Final", "Done", "prose.py; test_investigation_degraded.py", "Internal QA Accepted"],
        ["INT-003", "WP-S2/#82/#83", "PostgreSQL session snapshots, RBAC, ChatGPT/Gemini UX, 3.3 KB summary payload", "Usman", "FYP-1 Final", "Done", "PRs #48, #56, #82, #83; site verify 47531335111", "Internal QA Accepted"],
        ["INT-004", "WP-S6/#S8/#S10", "Source-word spans, 150-pair blinded audit (kappa 0.861), 600s staging ref (64/66)", "Usman", "FYP-1 Final", "Done", "PR #87 (94c204e); grounding_calibration_v1", "Human spot-check open"],
        ["INT-005", "V1 D1&ndash;D4 Audit", "Fix UUID tail exclusion, symptom weights, SUPERSEDES validity &amp; scan cap", "Umar / Usman", "FYP-1 Final", "Done", "8b962f6; test_diagnostics_validity.py (94c204e)", "Internal QA Accepted"],
        ["INT-006", "V2 D1&ndash;D10 Audit", "Wire Rule R1 links, atomic review graph updates &amp; INTEGRITY_POLICY toggle", "Shahmeer", "FYP-1 Final", "Done", "PRs #81, #84, #85; test_integrity_*.py", "Internal QA Accepted"],
        ["INT-007", "WP-S11 CI Gate", "Enforce Ruff + >=80% pytest cov across all 9 modules (achieved 81.72%) + E2E", "Usman", "FYP-1 Final", "Done", "CI run 47530756362; 359 Vitest + Docker/Playwright", "Internal QA Accepted"],
    ]
    add_tbl(
        "Official Form 10 &mdash; Panel Action Register (Exact Handbook Schema)",
        ["Action ID", "Raised at", "Required action / criticism", "Owner(s)", "Due by", "Status", "Evidence link / note", "Panel status"],
        f10_rows,
        [0.11, 0.105, 0.215, 0.115, 0.085, 0.080, 0.175, 0.115],
    )
    f10_sig_rows = [[
        Paragraph("<b>Supervisor Sign-Off (Form 10):</b><br/>Syed Muhammad Saad Salman<br/>Date: December 6, 2026", styles["Cell"]),
        [Image(str(ASSETS / "supervisor_signature.png"), width=125, height=58),
         Paragraph("________________________________<br/><i>Faculty Supervisor Signature</i>", styles["Cell"])]
    ]]
    f10_sig = Table(f10_sig_rows, colWidths=[CONTENT_W * 0.52, CONTENT_W * 0.48])
    f10_sig.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "BOTTOM"), ("TOPPADDING", (0, 0), (-1, -1), 8)]))
    story.append(f10_sig)

    # -------------------------------------------------------------------------
    # APPENDIX B: FORM 13 — EXTERNAL TOOL / API / GENAI DISCLOSURE (Handbook p. 46)
    # -------------------------------------------------------------------------
    add_chapter("Appendix B: Form 13 &mdash; External Tool / API / GenAI Disclosure Sheet", toc_label="Appendix B: Form 13 &mdash; Tool / API / GenAI Disclosure", mode="body")
    p(
        "Submitted in compliance with FAST-NUCES BS FYP Handbook (3rd Edition, Form 13, p. 46, and AI Log Countersignature Policy, "
        "p. 65). Declares contribution boundaries and validation controls for every external tool, model, AI rater, and API across "
        "all three project verticals."
    )
    f13_rows = [
        ["Coding Agents (Claude Code, OpenAI Codex, Antigravity / Cursor)",
         "V1, V2, V3 backend modules, React views, tests, CI workflows, Knowledge Bank ADRs, chapter drafts",
         "Core-assist",
         "Students defined vertical boundaries, hypotheses (RQ1&ndash;RQ5), temporal split rules, thresholds (alpha=0.03; tau=0.80, g_min=0.50), defect audits, UX flows, and manual edits",
         "Automated Ruff lint, 81.72% 9-module pytest cov, 359 Vitest, Docker/Playwright E2E, temporal no-leak assertions, and test_umar_report_numbers.py"],
        ["Blinded AI Raters (Claude Opus/Sonnet in V2; AI Rater A/B + Adjudicator C in V3)",
         "V2 57/52-item presumed-negative check; V3 150-pair grounding calibration packet",
         "Core-assist (audit only; not humans)",
         "Designed blinded sampling rubrics (LABEL_RUBRIC.md, grounding_packet.py), stripped arms, built deterministic eval scripts",
         "Disclosed explicitly with kappa (0.87/1.00; 0.8610); kept secondary/experimental (SESSION_GROUNDING_FILE off until human review)"],
        ["phi4-mini (3.8B GGUF via Ollama local runtime)",
         "V2 candidate classifier; V3 observation extractor &amp; explanation phrasing",
         "Support (measured system)",
         "Replaced SaaS LLM limits; isolated JSON vs prose modes, 2,048-B prompt cap, deterministic degraded fallback, calibrated rules beating LLM",
         "Graph citation checker verifies IDs; ranking &amp; Answer/Ask/Abstain decisions remain strictly non-LLM"],
        ["FastEmbed ONNX (BAAI / bge-small-en-v1.5, 384-d)",
         "V1 dense B3/hybrid B5 rankers; V3 optional semantic grounding port",
         "Core-assist (pretrained encoder)",
         "Built ONNX mmap cache, faa_text narrative cleaner, k=60 RRF fusion, live BM25 fallback",
         "Verified on leakage-free 2024 tune (n=345) &amp; 2025 held-out (n=141) with 1,000 bootstrap draws"],
        ["Data, UI &amp; Infra (Neo4j, PostgreSQL, FastAPI, React, Vite, ReportLab, GitHub Actions, Vercel)",
         "Graph traversal, identity/session DB, REST API, SPA charts, CI/CD, PDF generation",
         "Support",
         "Dual-store schema, RBAC tenancy, ?view=summary 360x compression, Handbook A4 PDF compiler",
         "Verified via live Docker Compose smoke, staging health SHA checks, and site E2E"],
    ]
    add_tbl(
        "Official Form 13 &mdash; External Tool / API / GenAI Disclosure Sheet",
        ["Tool / API / model / template used", "Used in which part?", "Support / core category", "Student contribution beyond tool", "Validation / risk control"],
        f13_rows,
        [0.18, 0.19, 0.14, 0.26, 0.23],
    )
    p(
        "<b>Student Declaration (Handbook p. 46):</b> We confirm that the above disclosure is accurate to the best of our knowledge. "
        "Hiding core tool, API, or GenAI use may lead to mark deduction, re-defense, re-scoping, or academic integrity action."
    )
    f13_sig_rows = [
        [Paragraph("<b>Member 1:</b> Shahmeer Atif (23I-0711)", styles["Cell"]),
         [scaled_image(ASSETS / "sig_shahmeer.png", max_w=105, max_h=38),
          Paragraph("___________________________", styles["Cell"])],
         Paragraph("Date: Dec 6, 2026", styles["Cell"])],
        [Paragraph("<b>Member 2:</b> Muhammad Umar (23I-0782)", styles["Cell"]),
         [scaled_image(ASSETS / "sig_umar.png", max_w=105, max_h=38),
          Paragraph("___________________________", styles["Cell"])],
         Paragraph("Date: Dec 6, 2026", styles["Cell"])],
        [Paragraph("<b>Member 3:</b> Muhammad Usman Al Haq (23I-0585)", styles["Cell"]),
         [scaled_image(ASSETS / "sig_usman.png", max_w=105, max_h=38),
          Paragraph("___________________________", styles["Cell"])],
         Paragraph("Date: Dec 6, 2026", styles["Cell"])],
        [Paragraph("<b>Supervisor AI Log Countersignature (p. 65):</b><br/>Syed Muhammad Saad Salman", styles["Cell"]),
         [scaled_image(ASSETS / "supervisor_signature.png", max_w=115, max_h=48),
          Paragraph("___________________________", styles["Cell"])],
         Paragraph("Date: Dec 6, 2026", styles["Cell"])],
    ]
    f13_sig = Table(f13_sig_rows, colWidths=[CONTENT_W * 0.42, CONTENT_W * 0.38, CONTENT_W * 0.20])
    f13_sig.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, 0), (-1, -2), 0.35, BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(f13_sig)

    return story


def main() -> None:
    register_handbook_fonts()
    styles = build_styles()
    index_store: dict[str, list] = {"toc": [], "lof": [], "lot": []}

    prev_snapshot = None
    for pass_num in range(1, 5):
        current_store = {
            "toc": copy.deepcopy(index_store["toc"]),
            "lof": copy.deepcopy(index_store["lof"]),
            "lot": copy.deepcopy(index_store["lot"]),
        }
        doc = HaliteReportDoc(str(OUT_PDF), index_store=index_store)
        story = make_story(current_store, styles)
        doc.build(story)

        snapshot = (index_store["toc"], index_store["lof"], index_store["lot"])
        print(f"Pass {pass_num}: TOC={len(index_store['toc'])}, LOF={len(index_store['lof'])}, LOT={len(index_store['lot'])}")
        if prev_snapshot == snapshot and pass_num >= 2:
            print(f"Converged cleanly on pass {pass_num} -> {OUT_PDF}")
            break
        prev_snapshot = copy.deepcopy(snapshot)


if __name__ == "__main__":
    main()
