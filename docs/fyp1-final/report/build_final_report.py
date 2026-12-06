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
    KeepTogether,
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

    def code_block(text: str) -> None:
        story.append(Paragraph(text.replace("\n", "<br/>"), styles["CodeBlock"]))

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
        compact: bool = False,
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
        story.append(make_table(headers, rows, widths, styles, right_cols=right_cols, center_cols=center_cols, compact=compact))
        story.append(Spacer(1, 8))

    # =========================================================================
    # TITLE PAGE (No header, no page number)
    # =========================================================================
    story.append(Spacer(1, 0.85 * inch))
    story.append(Paragraph("Project ID: F26-131", ParagraphStyle(
        "PidStyle", parent=styles["TitleMetaBold"], fontSize=13, spaceAfter=18
    )))
    story.append(Paragraph(
        "Halite: AI-Powered<br/>Maintenance Diagnostics and<br/>Asset Intelligence Platform",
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
    # FRONTMATTER (Roman page numbers starting at i on Students' Submission)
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

    # --- Executive Summary (Single crisp page) ---
    add_chapter("Executive Summary", mode="frontmatter")
    p(
        "<b>Problem Statement.</b> Maintenance teams rely on unstructured historical service logs to diagnose faults, "
        "yet keyword search ignores temporal provenance: retrieved repairs may be superseded by later inspections naming a "
        "different root-cause component. Treating obsolete logs as facts&mdash;or allowing an LLM to fabricate record IDs&mdash;creates operational risk."
    )
    p(
        "<b>Architecture &amp; Scope Delivery.</b> Moving beyond Mid-I's single-year slice, Halite FYP-I Final delivers eight of nine "
        "proposal modules (<b>M01</b> Auth/RBAC, <b>M02</b> Assets, <b>M03</b> Knowledge Graph, <b>M04</b> Hybrid Retrieval &amp; "
        "Durable Investigations, <b>M05</b> Calibrated Record Integrity, <b>M06</b> Intake Slice, <b>M08</b> Fleet Insights Slice, "
        "and <b>M09</b> Admin &amp; Ops Slice) under strict vertical ownership (<i>Umar</i> V1, <i>Shahmeer</i> V2 &amp; Shell, "
        "<i>Usman</i> V3, Home &amp; CI/CD), separating deterministic graph logic from local LLM phrasing (<code>phi4-mini</code> 3.8B via Ollama)."
    )
    p(
        "<b>Held-Out Empirical Findings (2025 Frozen Split).</b> Each vertical audited its Mid-I flaws (V1 D1&ndash;D4, V2 D1&ndash;D10, "
        "V3 runtime/calibration gaps) and ran submission-time temporal evaluations (2023 fit, 2024 tune/select, untouched 2025 test):"
    )
    bullets([
        "<b>V1 Retrieval &amp; Ranking (Muhammad Umar):</b> Hybrid RRF (<i>B5: B2+B3</i>) led numerically across splits (27.0% Top-1 / 47.0% "
        "Top-5 on 2024 n=345; 20.6% Top-1 / 40.4% Top-5 on 2025 n=141; 95% CIs overlap <i>B1/B2</i>), beating dense-only (18.4%) and graph-only (5.7%). "
        "Serving latency meets NFR-02 (p50 = 182.68 ms, p95 = 276.17 ms &le; 500 ms).",
        "<b>V2 Record Integrity (Shahmeer Atif):</b> Citation-masked (M2) evaluation showed a frozen deterministic rule (96.6% "
        "precision, 91.7% recall, 1.4% false-link rate) beat deployed <code>phi4-mini</code> (62.9% P, 80.9% R). Fitting "
        "L2 logistic confidence cut calibration error from 33.5% to <b>4.6% ECE</b>, automating 85.2% of pairs (4.0% raw / 0% "
        "blinded-audited wrong-link share); live staging dry-run re-triage cut review backlog by "
        "<b>81.2%</b> (446 &rarr; 84) while wiring 139 deterministic Rule R1 links.",
        "<b>V3 Investigations &amp; Grounding (Muhammad Usman Al Haq):</b> Temperature-scaled softmax beliefs with an "
        "<i>other</i> bucket (tau_answer = 0.80, g_min = 0.50 bits) cut wrongful Top-3 suggestions across 157 cases from "
        "74.52% to <b>1.27%</b> at 4.46% coverage (7/157 answered; 71.43% [5/7] Top-1 vs. 19.75% baseline). "
        "EIG questioning beat random by <b>+8.92 pp</b> at budget 2, and all <b>2,079/2,079</b> staging Neo4j records "
        "(8,316 coded FAA fields, 0 conflicts) were backfilled idempotently (<code>WP-S5</code>). Real 30-call staging "
        "<code>phi4-mini</code> achieved <b>96.97% (64/66)</b> valid in-evidence citations vs. 0/47 without evidence, and "
        "Apple M4 7B runs (<code>WP-S10</code>) completed 60/60 interactive calls (16.30&ndash;24.92 s prose).",
    ])
    p(
        "<b>CI/CD &amp; Release Honesty.</b> Frozen staging verification (<code>94c204e</code>, site verify <code>47531335111</code>) "
        "and submission baseline <code>main@e02fb26</code> (<b>323 non-merge commits</b>, CI <code>47666886425</code>, deploy "
        "<code>47667318916</code>) passed Ruff lint, <b>1,043 pytest</b> tests across 9 modules at <b>81.72%</b> coverage (&ge;80% gate), "
        "<b>359 Vitest</b> tests, Docker Compose Neo4j/PostgreSQL integration, Playwright E2E, and Vercel CD (Appendices A &amp; B)."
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

    add_h2("1.3 Business Opportunity, Constraints, and Stakeholders")
    p(
        "<b>Business Opportunity &amp; Operational Constraints:</b> Maintenance organizations lose diagnostic accuracy and incur repeat "
        "troubleshooting hours when technicians retrieve unflagged, superseded inspection narratives. Halite delivers an auditable "
        "decision-support workbench designed around five operational constraints: (1) strict advisory framing (never issuing maintenance "
        "release or certifying airworthiness); (2) reliance on public-domain FAA SDR text [10], where supplemental inspection headers derive "
        "from a single operator (<code>AALA</code>); (3) zero external SaaS LLM egress during production inference; (4) interactive vs. "
        "batch compute asymmetry (2 vCPU staging VM running <code>phi4-mini</code> at 206s prose vs. local Apple M4 7B runs at 16&ndash;25s); "
        "and (5) full temporal leakage prevention across 2023/2024/2025 benchmarks."
    )
    bullets([
        "<b>Stakeholder 1 &mdash; Line Maintenance Technicians:</b> Need fast, tail-grounded evidence highlighting current active components "
        "and warning against invalidated past repairs, with clarifying EIG prompts instead of silent guesswork.",
        "<b>Stakeholder 2 &mdash; Maintenance Supervisors &amp; QA Reviewers:</b> Need bounded human-in-the-loop conflict triage with deterministic "
        "Rule R1 pre-screening, configurable error tolerance (<code>alpha</code>), mandatory rejection notes, and immutable audit logs.",
        "<b>Stakeholder 3 &mdash; Fleet Leads &amp; Workspace Administrators:</b> Need multi-tenant RBAC isolation, recurring ATA/tail trend "
        "visibility clearly labeled as descriptive, and reproducible deployment health verification.",
    ])

    add_h2("1.4 Project Objectives and FYP-I Completion Status")
    p(
        "All thirteen objectives defined in the initial proposal remain active. Table 2 summarizes objective-level progress "
        "at FYP-I Final, showing eleven objectives fully or substantially completed and verified on live staging or frozen "
        "held-out benchmarks, with Objectives 9 and 10 scoped primarily for FYP-II."
    )
    obj_rows = [
        ["1", "Structured maintenance knowledge graph", "Met", "2,079 records, 118 aircraft, 300 Parts, 159 Systems, 13 AircraftModels in Neo4j Aura"],
        ["2", "Record ingestion and normalization", "Met (Slice)", "FAA CSV ingest, coded-field parser, free-text &amp; .txt intake slice (PDF dropped after pypdf cleanup)"],
        ["3", "Asset-aware historical retrieval", "Met", "Same-tail chronology (PRECEDED_BY) + same-model fleet graph + D1-fixed exclusion"],
        ["4", "Semantic &amp; hybrid retrieval", "Met", "B2 BM25 + B3 FastEmbed (bge-small-en-v1.5) + B5 RRF beating dense/graph baselines"],
        ["5", "Evidence-aware diagnostic ranking", "Met", "Deterministic B5/B1 ranking + calibrated softmax beliefs with explicit Other bucket"],
        ["6", "Interactive conversational investigation", "Met", "PostgreSQL persistent sessions, multi-turn belief shift, EIG questioning, A4 PDF report"],
        ["7", "Detect superseded &amp; contradictory findings", "Met", "Rule R1 + citation-masked M2 benchmark + calibrated logistic confidence (4.6% ECE)"],
        ["8", "Human review for uncertain decisions", "Met", "Paginated Review Workbench with rationale-enforced Reject &amp; immutable audit trail"],
        ["9", "Educational diagnostic scenarios (Academy)", "FYP-II", "Consent-gated closed-session cases prepared at data contract boundary"],
        ["10", "Recurring-fault and fleet analytics", "Partial", "Descriptive Fleet Insights (/app/integrity/insights) live; full drilldown &amp; UAT in FYP-II"],
        ["11", "Secure multi-user SaaS application", "Met (FYP-I)", "JWT + Argon2 + RBAC + PostgreSQL tenancy &amp; cross-user 403/404 isolation live"],
        ["12", "Evaluation against controlled baselines", "Met", "Leakage-free 2023/2024/2025 protocol implemented &amp; frozen across V1, V2, and V3"],
        ["13", "Automated CI/CD &amp; release verification", "Met", "Ruff, 1,043 pytest (81.72% cov), 359 Vitest, Docker Compose + Playwright, live CD"],
    ]
    add_tbl("Project Objectives and Verified FYP-I Final Status", ["#", "Objective", "Status", "Verified Evidence"], obj_rows, [0.06, 0.30, 0.13, 0.51], center_cols={0}, compact=True)

    add_h2("1.5 Updated Scope of Nine System Modules")
    p(
        "Per university criteria [11], FYP-I Final requires meaningful implementation of at least 60% of committed scope. Across "
        "the nine proposal modules (Table 3), eight modules are delivered either completely (5 full) or as verified functional "
        "slices (3 slices), leaving only M07 (Technician Academy) and expanded M08/M09 analytics/enterprise features as planned FYP-II deliverables."
    )
    mod_rows = [
        ["M01", "Workspace &amp; Identity", "Shahmeer / Umar", "Met", "PostgreSQL users/orgs, Argon2 passwords, JWT, invites, RBAC (/app/team)"],
        ["M02", "Assets &amp; History", "Shahmeer", "Met", "118 aircraft, searchable fleet records, chronological tail view, validity badges"],
        ["M03", "Knowledge Graph", "Umar", "Met", "Neo4j Aura subgraph visualization + Part/System/Model taxonomy overlay"],
        ["M04", "Diagnostics &amp; Investigations", "Usman / Umar", "Met", "Evidence Search (B1&ndash;B5), Eval Lab, Conversational Investigations, EIG, Grounding, PDF"],
        ["M05", "Record Integrity", "Shahmeer", "Met", "Rule R1 links, M2 features, INTEGRITY_POLICY toggle, Review Workbench, Open Cases"],
        ["M06", "Report Intelligence", "Shahmeer / Usman", "Slice Met", "CSV batch upload, single-record form, coded FAA backfill, free-text &amp; .txt intake"],
        ["M07", "Technician Academy", "Usman", "FYP-II", "RQ5 prospective training study using consented closed sessions scheduled in FYP-II"],
        ["M08", "Fleet Analytics", "Shahmeer", "Slice Met", "Descriptive monthly &amp; ATA trends and repeat faults (/app/integrity/insights), non-predictive label"],
        ["M09", "Administration &amp; Ops", "Usman / Umar", "Slice Met", "TeamAccess invites, /api/health runtime honesty contract, /api/ops/logs telemetry"],
    ]
    add_tbl("Scope and Delivery Status of Proposal Modules (M01&ndash;M09)", ["ID", "Module", "Owner(s)", "Status", "Implemented Capability"], mod_rows, [0.08, 0.21, 0.165, 0.115, 0.43], compact=True)

    add_h2("1.6 Ethical, Legal, Privacy, and DEI Considerations")
    bullets([
        "<b>Airworthiness &amp; Safety Guardrails:</b> Outputs state explicitly that rankings reflect historical support rather than "
        "certified failure probabilities; degraded-mode explanations display explicit banners when local LLM inference is unavailable.",
        "<b>Public-Domain Corpus Hygiene:</b> Raw FAA SDR dumps [10] are public domain (17 U.S.C. &sect; 105), excluded from git, "
        "and fetched reproducibly via <code>backend/scripts/fetch_sdr_data.py</code>.",
        "<b>Privacy &amp; Least-Privilege Isolation:</b> Authenticated investigation sessions are isolated per user/organization in "
        "PostgreSQL; client logout purges local session artifacts; cross-user lookups return HTTP 404 to avoid existence leakage.",
        "<b>Honest Empirical Disclosure:</b> Circular Mid-I F1 (0.762) was retired openly (CHG-003, see Appendix A), AI-assisted label audits are "
        "disclosed explicitly alongside kappa statistics in Form 13 (see Appendix B) and never masqueraded as human labels, while "
        "marginal failures (e.g., 10.01% Clopper-Pearson upper bound) are reported without omission.",
    ])

    # -------------------------------------------------------------------------
    # CHAPTER 2: RESEARCH ON EXISTING SOLUTIONS & COMPLEX COMPUTING PROBLEM
    # -------------------------------------------------------------------------
    add_chapter("Chapter 2: Research on Existing Solutions and Complex Problem", mode="body")

    add_h2("2.1 Literature & Methodological Positioning")
    p(
        "Halite bridges three active lines of applied computing research rooted in classical case-based diagnostic reasoning [1] "
        "and formal record linkage [14], while addressing failure modes observed in real aviation maintenance text:"
    )
    bullets([
        "<b>Graph-Constrained &amp; Hybrid RAG [2&ndash;4]:</b> Standard dense RAG [2] retrieves semantically similar passages "
        "while critique-based [3] and graph-structured [4] extensions overlook maintenance temporal invalidation. Halite constrains "
        "candidate pools via tail/model structure and fuses lexical BM25 with FastEmbed dense vectors via parameter-free RRF.",
        "<b>Confidence Calibration &amp; Selective Classification [5, 6]:</b> Uncalibrated heuristic scores over-predict certainty when "
        "candidates are missing [5]. Halite applies temperature-scaled softmax with an explicit <i>other</i> probability mass (V3) "
        "and L2 logistic calibration for integrity links (V2), bounding error via selective abstention [6].",
        "<b>Attributable Generation &amp; Citation Verification [7&ndash;9]:</b> Drawing on attribution [7], atomic precision [8], and "
        "automated RAG evaluation [9], Halite separates identifier existence (graph membership) from textual support (sentence span alignment).",
    ])

    add_h2("2.2 Three-Year FAA SDR Data Profiling & Correction Ground Truth")
    p(
        "Unlike Mid-I (which inspected only 2,079 records / 141 pairs from 2025), FYP-I Final offline evaluation processes three "
        "complete FAA SDR annual exports [10] (2023, 2024, 2025) totaling approximately 196,000 raw filings and 981 extracted "
        "correction pairs where a supplemental report explicitly begins with <code>SUPPLEMENTAL REPORT FOR &lt;record_id&gt;</code>; "
        "the live interactive staging and demo Neo4j Aura store serves the curated <b>2,079-record / 118-aircraft</b> operational slice "
        "built by <code>fetch_sdr_data.py</code>. Auditing all 981 pairs revealed two properties that motivated CHG-002 and CHG-005 (see Appendix A): "
        "(1) original and correcting reports share <code>DifficultyDate</code> and separate temporally only via <code>SubmissionDate</code>; "
        "and (2) ~65.2% of correction pairs shift component classification (named-to-named changes vs. blank-to-named completions)."
    )

    story.append(CondPageBreak(175))
    add_h2("2.3 Comparison of Existing Maintenance Retrieval Solutions")
    p("Table 4 contrasts Halite's provenance-aware architecture against conventional maintenance tools and unconstrained LLM chat interfaces.")
    comp_rows = [
        ["Traditional CMMS", "Keyword / exact JASC fields", "No", "None", "Audit logs without causal correction links"],
        ["Flat Dense / Vector RAG", "Embedding cosine similarity", "No", "Optional LLM summary", "Surfaces superseded repairs equally with current ones"],
        ["External Cloud LLM Chat", "Prompted context / weights", "Ad hoc", "Opaque", "Hallucinates record IDs; leaks sensitive logs &amp; hits rate quotas"],
        ["<b>Halite (F26-131)</b>", "Hybrid B5 RRF + Neo4j Graph", "<b>Explicit SUPERSEDES + R1/M2</b>", "<b>Calibrated Softmax + EIG</b>", "<b>Graph-checked IDs + UTF-16 grounding spans</b>"],
    ]
    add_tbl("Comparison of Existing Approaches vs. Halite FYP-I Final", ["Approach", "Retrieval Basis", "Validity Tracking", "Uncertainty Policy", "Provenance &amp; Safety"], comp_rows, [0.20, 0.22, 0.18, 0.18, 0.22])

    add_h2("2.4 Complex Computing Problem Analysis")
    p(
        "Halite solves a genuine Complex Computing Problem extending far beyond CRUD persistence [11], mapped against all nine "
        "Seoul Accord Complex Problem characteristics in Handbook Appendix C.3 (Table 5):"
    )
    ccp_rows = [
        ["1. Conflicting requirements", "Balances sub-second API latency (&le;500 ms) against slow CPU 3.8B inference (206s) and low auto-link false-positive risk (&le;3% target alpha).", "All"],
        ["2. No obvious solution or depth of analysis", "Resolves non-monotonic temporal invalidation where originals &amp; fixes share DifficultyDate and require strict SubmissionDate slicing.", "V1 / V2"],
        ["3. Depth of knowledge", "Combines Neo4j graph provenance, BM25/ONNX dense RRF fusion [15, 16], L2-calibrated logistic linkage [14], and Shannon EIG belief updates.", "V1 / V2 / V3"],
        ["4. Unfamiliar issues", "Handles shorthand-heavy FAA narratives (IAW, C/W, XMTR), citation leakage masking (M1 vs. M2), and 71.97% top-10 candidate omission.", "V1 / V2 / V3"],
        ["5. Beyond standard practice", "Off-the-shelf RAG/LLMs surface superseded records and invent IDs; Halite enforces SUPERSEDES demotion, graph-checked citations, and Answer/Ask/Abstain gates.", "All"],
        ["6. Diverse stakeholders", "Serves Technicians (fast triage), Supervisors/QA (rationale-locked review, HTTP 422), Fleet Admins (RBAC &amp; audits), and Evaluators (held-out splits).", "All"],
        ["7. Significant consequences", "Aviation maintenance errors threaten safety; mitigated via calibrated abstention, non-certification disclaimers, rationalized rejections, and zero invented graph IDs.", "V2 / V3"],
        ["8. Interdependence", "Couples Neo4j Aura topology with PostgreSQL audit/session snapshots across vertical ports (V2 SUPERSEDES edges alter V1 validity and V3 evidence).", "All"],
        ["9. Ill-defined requirements or cause", "Initial symptoms under-specify root cause; resolved via multi-turn EIG questioning, blinded audits, and frozen 2023/2024/2025 benchmarks.", "V1 / V3"],
    ]
    add_tbl("Seoul Accord Complex Computing Problem (CCP) Mapping (Handbook Appendix C.3)", ["CCP Characteristic", "Technical Manifestation in Halite (F26-131)", "Verticals"], ccp_rows, [0.25, 0.61, 0.14], compact=True)

    # -------------------------------------------------------------------------
    # CHAPTER 3: UPDATED SRS & TRACEABILITY MATRIX (Form 5 Clause 2)
    # -------------------------------------------------------------------------
    add_chapter("Chapter 3: Updated Software Requirements and Traceability", mode="body")

    add_h2("3.1 Use Case Evolution Since Mid-I")
    p(
        "Proposal use cases <code>UC-01</code> (Authentication), <code>UC-02</code> (Team/Asset governance), and descriptive "
        "slices of <code>UC-11</code> (Fleet Insights) and <code>UC-12</code> (Workspace Administration), which were deferred at "
        "Mid-I, have been integrated into Halite FYP-I Final alongside hardened multi-turn investigations (<code>UC-05/06</code>), "
        "server-audited conflict reviews (<code>UC-08</code>), and A4 printable case reports (Figure 1). Only <code>UC-10</code> (Interactive "
        "Learner Training Academy) remains deferred to FYP-II."
    )
    add_fig("fig_use_case_diagram.png", "Halite System Use-Case Boundary and Role-Based Governance (UC-01 to UC-12).", max_h=255.0)

    add_h2("3.2 Functional Requirements Traceability Matrix (FR-01 to FR-35)")
    p(
        "Table 6 presents all 35 proposal functional requirements with their updated FYP-I Final verification status, owning "
        "vertical, implementation module, and explicit acceptance criteria verified by automated tests. Compared to Mid-I (16 Met, 8 Partial, 11 Deferred), FYP-I "
        "Final achieves <b>27 Met, 4 Partial, and 4 Deferred</b> (all 4 deferred items belong strictly to M07 Technician Academy)."
    )
    fr_rows = [
        ["FR-01", "Authenticate authorized users", "Shahmeer", "Met", "JWT issued at /login, Argon2 verified, logout revokes token (test_auth_rbac.py)"],
        ["FR-02", "Associate users with organizations", "Shahmeer", "Met", "User records bound to org_id; cross-org queries blocked (test_auth_rbac.py)"],
        ["FR-03", "Enforce role-based permissions", "Shahmeer / Usman", "Met", "Technician blocked (HTTP 403) from admin &amp; review mutations (test_auth_rbac.py)"],
        ["FR-04", "Prevent cross-tenant access", "Usman / Shahmeer", "Partial", "Postgres sessions return 404 cross-org (test_investigation_sessions.py); Neo4j graph tenancy FYP-II"],
        ["FR-05", "Register &amp; manage maintenance assets", "Shahmeer", "Met", "RegisterAircraft.jsx + POST /api/maintenance/assets creates Asset; edit/delete FYP-II"],
        ["FR-06", "Chronological records per aircraft", "Shahmeer", "Met", "PRECEDED_BY order returned per tail; unknown tail returns 404 (maintenance.py)"],
        ["FR-07", "Search &amp; sort assets by identifier", "Shahmeer", "Met", "Filter/sort by tail &amp; make renders deterministically (Assets.jsx + Assets.test)"],
        ["FR-08", "Display record validity &amp; conflict state", "Shahmeer", "Met", "ServiceRecords.jsx renders superseded banners &amp; R1 link badges"],
        ["FR-09", "Accept CSV, single-form &amp; .txt intake", "Shahmeer", "Partial", "CSV/form/.txt accepted; PDF returns explicit refusal without model call (test_integrity_intake.py)"],
        ["FR-10", "Extract structured &amp; coded FAA fields", "Shahmeer / Usman", "Partial", "CSV &amp; live Aura coded backfill verified (2,079/2,079, 8,316 fields, 0 conflicts); LLM extraction experimental"],
        ["FR-11", "Retain original immutable record text", "Shahmeer", "Met", "Ingest &amp; reject preserve verbatim source text (test_integrity_review.py)"],
        ["FR-12", "Flag ambiguous or invalid intake fields", "Shahmeer", "Met", "Invalid tail/date triggers per-field alerts + skipped breakdown (test_integrity_intake.py)"],
        ["FR-13", "Create temporal &amp; taxonomy graph edges", "Umar", "Met", "ABOUT, PRECEDED_BY, INVOLVES, CONCERNS, OF_MODEL edges materialized in Neo4j"],
        ["FR-14", "Traverse historical &amp; model subgraph", "Umar", "Met", "Graph.jsx toggles Part/System/Model overlays deterministically"],
        ["FR-15", "Expose edge provenance in graph", "Umar", "Met", "Ingest vs computed SUPERSEDES legend &amp; visual styles exposed"],
        ["FR-16", "Accept natural-language symptom input", "Usman", "Met", "1..4000 chars accepted; blank or >4000 chars returns HTTP 422 (test_api_copilot.py)"],
        ["FR-17", "Hybrid lexical + dense evidence retrieval", "Umar", "Met", "B2 BM25 + B3 FastEmbed + B5 RRF live in EvidenceSearchPage (test_retrieval_service.py)"],
        ["FR-18", "Deterministic ranking &amp; calibrated beliefs", "Umar / Usman", "Met", "Deterministic B5/B1 ranks + softmax temperature + explicit Other bucket"],
        ["FR-19", "Display clickable supporting record refs", "Usman", "Met", "Clickable IDs + UTF-16 word spans highlight source text (test_grounding_source_spans.py)"],
        ["FR-20", "Ask EIG clarifying questions on ambiguity", "Usman", "Met", "live_questions.py respects 3-question cap &amp; g_min=0.50 bits (test_live_questions.py)"],
        ["FR-21", "Verify citations &amp; sentence grounding", "Usman", "Met", "Graph ID check strips invented refs (test_citation_validation.py) + runtime flags"],
        ["FR-22", "Persist durable investigation sessions", "Usman", "Met", "Turns/snapshots replay across clients &amp; escape printable A4 PDF (test_investigation_sessions.py)"],
        ["FR-23", "Compare new records with earlier candidates", "Shahmeer", "Met", "Same-tail prior filter enforces submitted_ts ordering (test_integrity_candidates.py)"],
        ["FR-24", "Classify conflict &amp; extract R1 citations", "Shahmeer", "Met", "Rule R1 links explicit supplementals cleanly; M2 masks text (test_integrity_citations.py)"],
        ["FR-25", "Route uncertain pairs with calibrated policy", "Shahmeer", "Met", "INTEGRITY_POLICY switches handweighted vs t_high/t_low routing (test_integrity_policy.py)"],
        ["FR-26", "Record supervisor decisions with rationale", "Shahmeer", "Met", "Reject without note returns HTTP 422; state locks post-decision (test_api_maintenance.py)"],
        ["FR-27", "Full actor &amp; timestamp audit trail", "Shahmeer", "Met", "Each decision writes review_decisions + audit_events row (test_integrity_review.py)"],
        ["FR-28", "Start a structured learner training case", "Usman", "Deferred", "FYP-II M07 acceptance: learner launches consented closed-case simulation"],
        ["FR-29", "Record technician learner steps", "Usman", "Deferred", "FYP-II M07"],
        ["FR-30", "Provide evidence-linked learner feedback", "Usman", "Deferred", "FYP-II M07"],
        ["FR-31", "Store learner completion &amp; mastery log", "Usman", "Deferred", "FYP-II M07"],
        ["FR-32", "Display descriptive monthly &amp; ATA trends", "Shahmeer", "Partial", "Fleet Insights (/app/integrity/insights) slice live (test_integrity_insights.py); export FYP-II"],
        ["FR-33", "Identify repeated faults on same aircraft", "Shahmeer", "Met", "insights.py repeat-fault rollups verified per asset tail"],
        ["FR-34", "Filter records by asset, component, date", "Shahmeer / Umar", "Met", "ServiceRecords &amp; EvidenceSearch filter queries verified across params"],
        ["FR-35", "Explicitly label descriptive vs predictive stats", "Shahmeer", "Met", "UI &amp; API disclaimer shown alongside all Fleet Insights metrics"],
    ]
    add_tbl("Functional Requirements Traceability Matrix (FR-01 to FR-35)", ["ID", "Requirement", "Owner", "Status", "Acceptance Criteria &amp; Verified Implementation"], fr_rows, [0.09, 0.23, 0.13, 0.115, 0.435], compact=True)

    add_h2("3.3 Non-Functional Requirements Traceability Matrix (NFR-01 to NFR-10)")
    p(
        "Table 7 maps each non-functional quality target to its quantitative acceptance threshold and verified CI or benchmark result. "
        "Notably, <b>NFR-05</b> aligns with <b>FR-04</b> as <code>Partial</code> because PostgreSQL tenant isolation is verified while Neo4j "
        "multi-tenant graph partitioning is scheduled for FYP-II."
    )
    nfr_rows = [
        ["NFR-01", "Service availability &amp; health transparency", "Met", "/api/health returns graph/LLM/DB mode &amp; SHA; checked by verify-production-site.yml"],
        ["NFR-02", "Retrieval API latency p95 &le; 500 ms", "Met", "Target p95 &le; 500 ms met on 141 test queries (p50=182.68 ms, p95=276.17 ms); summary 3.3 KB"],
        ["NFR-03", "LLM diagnostic latency measured cleanly", "Met", "Staging 600s ref 47524371435: 30/30 ok (206.16s prose); Apple M4 7B: 60/60 ok (16.30s&ndash;24.92s)"],
        ["NFR-04", "Backend code coverage &ge; 80%", "Met", "CI enforces --cov-fail-under=80 across 9 modules; achieved 81.72% (1,043 pytest passed)"],
        ["NFR-05", "Zero unauthorized cross-tenant access", "Partial", "Postgres session org scoping + 403/404 isolation pass (test_investigation_sessions.py); Neo4j graph tenancy FYP-II"],
        ["NFR-06", "Safe degradation on external/model faults", "Met", "Bounded retries, stateless 503 guard, and allow_degraded ranking preserved (test_investigation_degraded.py)"],
        ["NFR-07", "Zero unverified graph IDs cited as fact", "Met", "citation_validation.py strips invented IDs + runtime grounding banner (lexical paraphrase calibration FYP-II)"],
        ["NFR-08", "Formal SUS / human usability testing", "FYP-II", "Acceptance target SUS &ge; 75 with domain technicians scheduled in FYP-II"],
        ["NFR-09", "Reproducible setup &amp; CI verification", "Met", "Docker Compose real Neo4j/Postgres smoke + Playwright Chromium E2E pass in CI"],
        ["NFR-10", "Actor &amp; timestamp traceability on reviews", "Met", "PostgreSQL audit_events + reviewed_by persisted per accept/reject action"],
    ]
    add_tbl("Non-Functional Requirements Traceability Matrix (NFR-01 to NFR-10)", ["ID", "Requirement", "Status", "Acceptance Criteria &amp; Verification Evidence"], nfr_rows, [0.11, 0.25, 0.105, 0.535], compact=True)

    # -------------------------------------------------------------------------
    # CHAPTER 4: ITERATION PLAN, VERTICAL ARCHITECTURE & DESIGN EVOLUTION
    # -------------------------------------------------------------------------
    add_chapter("Chapter 4: Iteration Plan, Architecture, and Design Evolution", mode="body")

    add_h2("4.1 Iterative Development Plan & Milestone History")
    p(
        "Following the iterative evolutionary lifecycle prescribed in the FAST-NUCES Handbook [11], Halite progressed through four "
        "planned increments across FYP-I and FYP-II. Table 8 documents the completed FYP-I Proposal, Mid-I, and FYP-I Final iterations "
        "alongside the planned FYP-II schedule."
    )
    iter_rows = [
        ["Proposal Defense", "Sep 14, 2026", "Problem framing, CCP validation, 13 objectives, 9 modules, POC-lite (approved 24.83/30; 0 panel changes)", "Proposal doc, Form 1; voluntary T1&ndash;T3 refinements", "Completed"],
        ["Iteration 1 (FYP-I Mid)", "Sep&ndash;Oct 18, 2026 (tag mid1-submission, 06bc614)", "Horizontal vertical slice: maintenance UI, 118-aircraft history, 3D graph, bounded lexical ranker, Copilot, conflict review, GitHub CI/CD", "200 backend + 171 frontend tests, verify_mid1_runtime.py, 2,079-record Aura DB", "Completed"],
        ["Iteration 2 (FYP-I Final)", "Oct 19&ndash;Dec 6, 2026 (94c204e &rarr; e02fb26)", "Vertical reorganization (V1/V2/V3): B0&ndash;B6 + B5 RRF; Rule R1 + M2 + L2 ECE 4.6% + staging re-triage; Auth/RBAC; Postgres sessions + EIG + WP-S5 Aura backfill + UTF-16 grounding + M4 7B bench", "1,043 pytest (81.72% cov) + 359 Vitest, Docker/Playwright E2E, live staging &amp; Vercel, WP-S5/re-triage receipts, Form 10/13", "Completed"],
        ["Iteration 3 (FYP-II Mid / Pre-Job Fair)", "FYP-II Wk 1&ndash;8", "V1 2,000-query Suite A + causal RESOLVED_BY edges; V2 top-3 expansion + L/R guard + staging calibrated cutover; V3 human grounding sign-off + live EIG cutover + Neo4j tenancy + M07 slice", "VM Suite A logs, 60-item V2 human kappa, staging health with calibrated policy &amp; live EIG", "Planned"],
        ["Iteration 4 (FYP-II Final)", "FYP-II Wk 9&ndash;15", "M07 Technician Academy pre/post study (RQ5), moderated technician UAT (SUS &ge; 75), PDF/DOCX intake &amp; fleet analytics export, Job Fair readiness", "Formal SUS report, Academy trial stats, final thesis &amp; handover", "Planned"],
    ]
    add_tbl(
        "Iterative Development Plan and Delivery Schedule (FYP-I to FYP-II)",
        ["Stage / Iteration", "Window / Tag", "Scope &amp; Core Use Cases", "Key Artefacts &amp; Verification", "Status"],
        iter_rows,
        [0.16, 0.16, 0.30, 0.27, 0.11],
        compact=True,
    )

    add_h2("4.2 Vertical Ownership & Inter-Module Contracts")
    p(
        "In response to FAST-NUCES guidance ensuring every team member owns schema design, backend logic, user interface, "
        "automated testing, and empirical validation end-to-end (DEC-20261120 / CHG-001, see Appendix A), Halite transitioned from horizontal "
        "layers to three isolated vertical slices mediated by explicit service interfaces (Figure 2):"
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

    add_fig("fig_system_architecture.png", "Halite FYP-1 Final Three-Vertical Production and Research Architecture.", max_h=275.0)

    story.append(CondPageBreak(155))
    add_h2("4.3 Major Design Evolution Since Mid-I (Form 5 Rationale)")
    evo_rows = [
        ["Circular Mid-I F1 (0.762) exposed answer inside 800-char prompt", "Strict citation-masked M2 benchmark + 2023/2024/2025 split + L2 calibration (V2)", "Eliminates leakage; drops ECE from 33.5% to 4.6% &amp; surfaces rule superiority"],
        ["Broken D1&ndash;D4 heuristic retrieval (UUID vs tail, symptom-blind scores)", "Frozen B0 vs fixed B1 vs B2 BM25 / B3 Dense / B5 RRF with knowledge-time filter (V1)", "Lifts 2025 Top-5 accuracy from 31.9% (B0/B1) to 40.4% (B5 RRF)"],
        ["Transient browser-only Copilot + slow Groq rate limits", "PostgreSQL session snapshots + EIG beliefs + Ollama phi4-mini + degraded fallback (V3)", "Enables exact replay, RBAC security, and graceful outage tolerance"],
        ["Legacy 1,185 KB Home JSON &amp; bloated 1.29 MB JS bundle", "Route lazy splitting (~954 KB), SWR cache, single-SQL ?view=summary (3.3 KB) (V3)", "Maintains sub-second UX on Vercel free tier without trimming features"],
    ]
    add_tbl("Design Evolution from FYP-I Mid to FYP-I Final", ["Mid-I Limitation", "FYP-I Final Design Decision", "Measured Engineering Benefit"], evo_rows, [0.30, 0.38, 0.32])

    add_h2("4.4 Dual-Store Persistence Schema & Domain Class Model")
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
        "Figure 3 illustrates both persistence schemas, and Figure 4 maps the unified UML Domain Class Model and cross-vertical service ports."
    )
    add_fig("fig_data_schema.png", "Dual-Store Persistence Schema Across Neo4j Aura Graph DB and PostgreSQL Relational Tables.", max_h=260.0)
    add_fig("fig_domain_class_diagram.png", "Halite Core Domain Class Model and Vertical Service Interfaces.", max_h=260.0)

    # -------------------------------------------------------------------------
    # CHAPTER 5: IMPLEMENTATION DETAILS, REPRODUCIBILITY & CI/CD
    # -------------------------------------------------------------------------
    add_chapter("Chapter 5: Implementation Details, Reproducibility, and CI/CD", mode="body")

    add_h2("5.1 Reproducible Setup & Environment Configuration")
    p(
        "Source code, CI workflows, and protocols live in the GitHub repository <code>https://github.com/umaritics/halite</code>, "
        "with the hosted staging backend deployed at <code>https://dev1.corp.curatech.pk/halite-api</code> and the web frontend "
        "served from <code>https://halite-mu.vercel.app</code>. "
        "The verified runtime toolchain targets <b>Python 3.11</b>, <b>Node.js 20</b>, <b>Neo4j 5.20 / Aura</b>, <b>PostgreSQL 16</b>, "
        "and local <b>Ollama</b> (<code>phi4-mini</code> 3.8B on staging; <code>qwen2.5:7b-instruct</code> / <code>mistral:7b-instruct</code> on Apple M4). "
        "From repo root (branch <code>main</code>, commit <code>94c204e</code> / <code>e02fb26</code>), operators start backing services via "
        "<code>docker compose up -d</code>, configure <code>backend/.env</code> (Neo4j URI, PostgreSQL DSN, JWT secret, Ollama base URL), "
        "fetch/build the FAA SDR corpus via <code>backend/scripts/fetch_sdr_data.py</code> (generating the 2,079-record CSV loaded via "
        "<code>POST /api/maintenance/ingest</code> plus offline 2023/2024/2025 pairs), and run verification or benchmarks from <code>backend/</code>:"
    )
    code_block(
        "git clone https://github.com/umaritics/halite.git &amp;&amp; cd halite\n"
        "cp backend/.env.example backend/.env &amp;&amp; docker compose up --build -d\n"
        "cd backend &amp;&amp; pip install -r requirements-dev.txt\n"
        "python scripts/fetch_sdr_data.py --years 2023 2024 2025 --out data/raw\n"
        "python -m pytest -q --cov-fail-under=80  # 1,043 passed, 81.72% cov\n"
        "python -m evaluation.run_suite_b --split test --ranker all \\\n"
        "  --out ../docs/mid1/logs/suite_b_test_2025_all_rankers.json\n"
        "python -m integrity.bench.build --raw-dir data/raw --year 2024 \\\n"
        "  --masking M2 --out data/processed/integrity_bench\n"
        "python -m integrity.bench.run candidates \\\n"
        "  --bench data/processed/integrity_bench/bench_2024_M2.jsonl \\\n"
        "  --out integrity/bench/results/candidates_2024_M2.json\n"
        "cd ../frontend &amp;&amp; npm ci &amp;&amp; npm test -- --run &amp;&amp; npm run build  # 359 Vitest"
    )
    p(
        "Table 10 summarizes the core environment flags governing retrieval ranking, calibrated integrity routing, experimental "
        "sentence grounding thresholds, and local LLM fallback, while Table 11 documents the live REST API gateway contract."
    )
    cfg_rows = [
        ["RETRIEVAL_MODE", "mid_heuristic (safe parity) / hybrid_rrf / bm25", "Selects active diagnostic ranking channel while preserving graceful BM25 fallback"],
        ["INTEGRITY_POLICY", "handweighted (staging default) / calibrated", "Selects legacy hand-weighted score or pre-registered calibrated logistic routing"],
        ["SESSION_GROUNDING_FILE", "empty (disabled) / experimental path", "Loads sentence-grounding calibration thresholds pending final human sign-off"],
        ["LLM_PROVIDER &amp; DEMO_MODE", "openai_compatible (phi4-mini) / false", "Selects local Ollama runtime or explicit deterministic mock mode for isolated tests"],
    ]
    add_tbl("Core Reproducibility Configuration Flags", ["Environment Flag", "Accepted Values", "Operational Role"], cfg_rows, [0.27, 0.28, 0.45])
    api_rows = [
        ["/api/auth/*, /api/admin/*", "auth.py (M01)", "Login/refresh/logout revocation, invite acceptance, admin user/role management"],
        ["/api/maintenance/{assets, records, ingest*}", "maintenance.py (M02/M06)", "Asset registration, tail chronology with validity state, CSV &amp; free-text/.txt intake"],
        ["/api/graph/{overview, component/*, export/context}", "graph.py (M03)", "3D Neo4j subgraph &amp; Part/System/Model traversal, decision metadata"],
        ["/api/retrieval/{summary, search, rank}, /api/evaluation/*", "retrieval.py, evaluation.py (V1)", "B1&ndash;B5 evidence search, Suite A/B evaluation summary &amp; case replay logs"],
        ["/api/integrity/{queue, calibration, insights}, /api/maintenance/review-queue/*", "integrity.py, maintenance.py (V2)", "Paginated conflict queue, ECE curve metrics, descriptive insights, rationale-locked accept/reject"],
        ["/api/sessions/*, /api/maintenance/{diagnose, copilot/turn}", "sessions.py, diagnostics.py (V3)", "Durable multi-turn PostgreSQL sessions, EIG questions, citations, quick diagnose"],
        ["/api/health, /api/ops/logs", "main.py, ops.py (M09)", "Runtime honesty probe (graph/LLM/DB mode, SHA) &amp; token-gated ops logs"],
    ]
    add_tbl(
        "Core REST API Surface and Role Access Contract",
        ["Endpoint Prefix", "Route Module (Slice)", "Operational Responsibility"],
        api_rows,
        [0.41, 0.21, 0.38],
        compact=True,
    )

    add_h2("5.2 Algorithmic Logic Across Verticals")
    p(
        "<b>V1 Hybrid Ranking (<code>backend/evaluation/</code> &amp; <code>retrieval/service.py</code>):</b> Raw narratives pass through "
        "<code>faa_text.split_symptom_and_finding</code> to strip post-hoc repair spoilers and extract <code>CITATION_RE</code> tokens. "
        "Okapi BM25 [15] scores lexical term overlap while ONNX FastEmbed (<code>BAAI/bge-small-en-v1.5</code>) computes 384-d cosine "
        "similarity. Reciprocal Rank Fusion [16] aggregates component rank positions via <code>score(p) = sum_r 1/(60 + rank_r(p))</code>, "
        "subject to strict knowledge-time filtering (<code>submitted_ts &lt; query_submitted_ts</code>) and <code>SUPERSEDES</code> demotion."
    )
    p(
        "<b>V2 Rule R1 &amp; Calibrated Integrity Engine (<code>backend/integrity/</code>):</b> Building on probabilistic record linkage "
        "principles [14], incoming reports are first scanned by <code>citations.py</code> (Rule R1): explicit FAA supplemental references "
        "link directly without an LLM call. For unannounced candidates, M2 masking strips citation headers/status boilerplate before feature "
        "extraction and optional 3.8B classification. An L2-regularized logistic regressor fitted on 2023 and selected (L2 regularization and "
        "thresholds) on 2024 outputs posterior link probabilities; thresholds <code>t_high</code> and <code>t_low</code> (target false-link bound "
        "alpha=0.03) route ambiguous pairs cleanly to humans."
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
        "Figure 5 depicts the complete end-to-end execution sequence across retrieval, deterministic policy, generation, and persistence."
    )
    add_fig("fig_investigation_sequence.png", "End-to-End Multi-Turn Investigation Sequence Across Vertical Ports and Persistence.", max_h=260.0)

    add_h2("5.3 CI/CD Pipeline, Live Deployment & Contribution Evidence")
    p(
        "Directly addressing the FYP Committee's Dec 2 CI/CD and individual-contribution requirements, Halite operates an automated "
        "GitHub Actions pipeline gating every pull request and commit to <code>main</code> (Figure 6 shows deployment topology; Figure 7 shows "
        "CI/CD stages and commit provenance). Across frozen staging freeze <code>94c204e</code> (310 non-merge commits) through final submission "
        "<code>main</code> baseline <code>e02fb26</code>, <code>git shortlog</code> records <b>323 non-merge commits</b> across all three students: "
        "<b>Muhammad Usman Al Haq (155)</b>, <b>Shahmeer Atif (114)</b>, and <b>Muhammad Umar (54)</b>, cleanly segregated by vertical ownership "
        "(69 of Usman's earlier commits appear on GitHub under misconfigured local git identity <code>Your Name &lt;i230585@isb.nu.edu.pk&gt;</code>, "
        "matching his student roll <code>23I-0585</code>; see Appendix A)."
    )
    add_fig("fig_deployment_diagram.png", "Halite Production Staging, Demo Hardware, and CI/CD Deployment Topology.", max_h=225.0)
    add_fig("fig_cicd_pipeline.png", "Halite Automated CI/CD Verification Flow, Live Deployment Health, and Individual Commit History.", max_h=238.0)
    p(
        "Authoritative CI runs <code>47530756362</code> (<code>94c204e</code>) and <code>47666886425</code> (<code>e02fb26</code>) passed all three "
        "workflows: (1) <b>Backend CI</b> (Ruff zero errors; <b>1,043</b> Pytest checks passing across all 9 modules <code>api</code>, "
        "<code>agents</code>, <code>services</code>, <code>graph</code>, <code>db</code>, <code>investigation</code>, <code>integrity</code>, "
        "<code>retrieval</code>, <code>evaluation</code> reaching <b>81.72%</b> coverage against the 80% hard floor); (2) <b>Frontend CI</b> "
        "(<b>359</b> Vitest tests + production Vite bundle); and (3) <b>Docker Compose Full-Stack Smoke + Playwright E2E</b> (real Neo4j + "
        "PostgreSQL verification and signed-in UI checks). Post-merge deployment workflow <code>47667318916</code> and live production probe "
        "<code>47531335111</code> verified <code>https://dev1.corp.curatech.pk/halite-api/api/health</code> matching live staging SHA <code>e02fb26</code>."
    )

    # -------------------------------------------------------------------------
    # CHAPTER 6: TESTING EVIDENCE, EMPIRICAL BENCHMARKS & ERROR ANALYSIS
    # -------------------------------------------------------------------------
    add_chapter("Chapter 6: Testing Evidence, Empirical Benchmarks, and Error Analysis", mode="body")

    add_h2("6.1 Verification Across Functional, Edge, and Degraded Scenarios")
    p(
        "Automated testing spans unit, contract, security/RBAC, temporal-lock, and live browser suites (1,043 backend pytest + 359 Vitest tests "
        "passing in CI). Table 12 summarizes suite-level gates, Table 13 documents 10 representative test cases (<code>TC-01</code> to "
        "<code>TC-10</code>), and Table 14 records five major bugs and open failure cases diagnosed across Mid-I and FYP-I Final as required by Form 5 [11]."
    )
    test_rows = [
        ["V1 Evaluation Consistency", "test_umar_report_numbers.py, suite_b, protocol", "Leakage guard fails closed; all report stats match JSON logs verbatim"],
        ["V2 Integrity &amp; Review Lock", "test_integrity_*.py (unit, calibration, policy, heldout)", "2025 split hash-locked; empty reject note returns 422; human decisions immutable"],
        ["V3 Sessions, RBAC &amp; Degraded", "test_investigation_sessions.py, test_investigation_degraded.py", "1,043 backend pytest pass (81.72% cov); cross-org returns 404; fallback preserves ranking"],
        ["Frontend &amp; Live Browser E2E", "359 Vitest specs + verify-production-site.cjs", "Dark/light themes, phone/desktop responsiveness, source hover highlights verified"],
    ]
    add_tbl("Automated Test & Edge-Case Verification Matrix", ["Verification Scope", "Executed Suites", "Observed Outcome"], test_rows, [0.26, 0.34, 0.40])

    tc_rows = [
        ["TC-01", "M01 Auth / RBAC (test_auth_rbac.py)", "Technician JWT calls POST .../review-queue/&lt;id&gt;/accept", "HTTP 403 Forbidden; review state unchanged", "HTTP 403 returned; supervisor role succeeds", "Pass (RBAC verified)"],
        ["TC-02", "M04 Tenant Session Isolation (test_investigation_sessions.py)", "Org B user GET/POST on Org A diagnostic session UUID", "HTTP 404 Not Found (no existence leak)", "HTTP 404 returned across clients", "Pass (Fixed cross-org leak)"],
        ["TC-03", "M05 Reject Rationale Guard (test_api_maintenance.py)", "Supervisor POST /reject with empty or whitespace-only note", "HTTP 422 validation error; graph link kept", "HTTP 422 returned; non-empty note succeeds", "Pass (Fixed D5&ndash;D7 lock)"],
        ["TC-04", "V2 Held-Out Split Lock (test_integrity_heldout.py)", "CLI bench run targeting 2025 without --unlock-test", "Fail-closed refusal; non-zero exit", "Refused; --unlock-test logs reason JSONL", "Pass (Leakage lock verified)"],
        ["TC-05", "V1 Own-Aircraft Exclusion (test_diagnostic_retrieval.py)", "Diagnostic query passes UUID record_id on tail N813SK", "Excludes self-record &amp; future records by tail", "UUID tail mismatch resolved; only priors returned", "Pass (Fixed Mid-I D1 d7982ba)"],
        ["TC-06", "V2 Rule R1 Citation Link (test_integrity_citations.py)", "Supplemental narrative referencing SUPPLEMENTAL REPORT FOR &lt;id&gt;", "Extracts cited ID &amp; links deterministically without LLM", "Exact ID extracted (order kept, deduped)", "Pass (Fixed D1 unwired R1)"],
        ["TC-07", "V2 Calibrated Routing Policy (test_integrity_policy.py)", "INTEGRITY_POLICY=calibrated on frozen t_high / t_low thresholds", "Routes high/mid/low confidence to auto/review/dismiss", "Deterministic routing; Clopper-Pearson upper bound checked", "Pass (PR #84/#85 verified)"],
        ["TC-08", "V3 Model Outage Fallback (test_investigation_degraded.py)", "Ollama endpoint raises connection error during active turn", "Preserves B5 ranking &amp; verified citations; sets degraded flag", "Ranking preserved; allow_degraded banner shown", "Pass (Fixed WP-S1 crash)"],
        ["TC-09", "V3 Citation Graph Guard (test_citation_validation.py)", "LLM prose cites fabricated record ID not present in retrieved set", "Invented ID stripped/flagged unverified; valid IDs clickable", "Invented ID caught in unverified list", "Pass (NFR-07 enforced)"],
        ["TC-10", "M06 Intake Validation &amp; PDF Drop (test_integrity_intake.py)", "Upload PDF or CSV/txt with invalid tail/submission date", "PDF refused (no model call); bad fields flagged per column", "PDF refused cleanly; invalid fields flagged", "Pass (FR-09/FR-12 verified)"],
    ]
    add_tbl(
        "Representative Functional, Edge-Case, and Regression Test Cases (TC-01 to TC-10)",
        ["TC ID", "Module &amp; Suite", "Test Input", "Expected Result", "Actual Result", "Bug / Fix &amp; Status"],
        tc_rows,
        [0.08, 0.175, 0.215, 0.195, 0.185, 0.15],
        compact=True,
    )
    bug_rows = [
        ["BUG-01", "V1 Retrieval", "Own-aircraft future records leaked into tail-based fleet ranking", "API passed UUID node ID while exclusion check matched tail strings (D1)", "Fixed UUID/tail matching in d7982ba; locked via test_diagnostic_retrieval.py (Resolved)"],
        ["BUG-02", "V2 Integrity", "Explicit supplemental citations missed; rejected links lingered in Neo4j", "Rule R1 left unwired; reject mutation skipped atomic edge removal (D1, D5&ndash;D7)", "Wired citations.py Rule R1 + atomic graph lock in PR #58 (policy toggle PR #84) (Resolved)"],
        ["BUG-03", "V2 Benchmark", "Mid-I conflict detector reported misleading F1 = 0.762 under leakage", "SUPPLEMENTAL REPORT FOR string exposed inside 800-char prompt (DEC-20261124)", "Retired F1 0.762; built strict citation-masked M2 split + L2 ECE 4.6% (Resolved)"],
        ["BUG-04", "V3 Runtime / UX", "Ollama timeout crashed turns &amp; Home endpoint returned 1,185 KB payload", "Unbounded prose inference &amp; unaggregated snapshot list query (WP-S1/S2)", "Added allow_degraded fallback + 3.3 KB ?view=summary in PR #48/#83 (Resolved)"],
        ["BUG-05", "V2 / V3 Open", "V2 raw auto upper bound 10.01% (&gt;10% at n=75); V3 71.97% top-10 omission", "Small auto-accept sample &amp; symptom-to-part vocabulary gap in lexical search", "Kept handweighted default &amp; abstention gate; targeted FYP-II OPEN-001..003 (Open)"],
    ]
    add_tbl(
        "Diagnosed FYP-I Defects Fixed and Documented Open Failure Cases (BUG-01 to BUG-05)",
        ["Bug ID", "Vertical", "Observed Failure Mode", "Root Cause", "Fix / Mitigation &amp; Status"],
        bug_rows,
        [0.09, 0.11, 0.25, 0.27, 0.28],
        compact=True,
    )

    add_h2("6.2 V1 Retrieval & Ranking Empirical Results (Muhammad Umar)")
    p(
        "Evaluated under strict submission-time leakage discipline across 2024 Selection (<code>n=345</code>, 7 skipped) and "
        "untouched 2025 Held-Out Test (<code>n=141</code>, 0 skipped), Hybrid RRF (<b>B5: B2+B3</b>) led numerically across both years "
        "(<b>20.6% Top-1</b>, <b>40.4% Top-5</b> on 2025), exceeding dense-only (18.4%) and graph-only (5.7%) baselines with overlapping "
        "bootstrap intervals against B1/B2 (Table 15, Figure 8). Coordinate-ascent weight fitting (<b>B6</b>) collapsed onto pure BM25 on "
        "2024 (<code>a_bm25=1.0</code>, <code>b_dense=0.0</code>) and trailed unweighted RRF on 2025 (19.1% vs 20.6%), confirming zero-parameter "
        "RRF avoids overfitting."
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
    add_fig("fig_v1_suite_b_2025.png", "V1 Suite B Resolution-Part Accuracy Across B0&ndash;B6 with 95% Bootstrap Intervals (n=141).", max_h=205.0)
    p(
        "<i>*B1 Snapshot Note:</i> The standalone B1 vs. B0/B2 rerun (<code>suite_b_test_2025_with_b2.json</code>) scored 19.9% Top-1 under "
        "separate run invocation, whereas the consolidated all-ranker bundle snapshot (<code>suite_b_test_2025_all_rankers.json</code>) recorded "
        "14.9%; both raw JSON artifacts remain committed verbatim under <code>docs/mid1/logs/</code>. "
        "<b>RQ3 &amp; Latency:</b> Correction demotion (lambda=0.3) nudged 2024 correcting-part promotion from 87.5% to 88.1% (n=160) and "
        "tied at 90.2% (11.0% Top-1) on 2025 (n=82). Serving latency on 141 test queries achieved p50 = <b>182.68 ms</b> and "
        "p95 = <b>276.17 ms</b> (Target &le; 500 ms). "
        "<b>Qualitative Error &amp; Abbreviation Audit (<code>3de7be2</code>):</b> Reading 30 held-out 2025 B2 Top-1 failures against original and "
        "correcting FAA narratives identified symptom-to-root-cause vocabulary shift as the dominant bottleneck (<b>56.7%, 17/30</b>; Table 16). "
        "Auditing 100 sampled 2025 narratives cataloged manual/structural codes as glossary-only while reserving a curated component/action subset "
        "(<code>XMTR</code>, <code>INOP</code>, <code>HYD</code>, <code>PWR</code>, <code>EMER</code>, <code>APU</code>, <code>CB</code>, <code>R&amp;R</code>) "
        "for FYP-II ablation on 2024; FYP-I production intentionally leaves <code>ABBREVIATIONS</code> empty."
    )
    v1_err_rows = [
        ["Symptom &rarr; root-cause shift", "17", "56.7%", "Cockpit alert/indicator text vs. repaired COMPENSATOR, TRANSMITTER, CONNECTOR, WIRE, BLEED VALVE"],
        ["Part taxonomy / synonymy", "6", "20.0%", "Lexical variants: SIGN/LIGHT, BUTTON/FLASHLIGHT ASSY, DOOR/THRESHOLD, TUBING/TUBE"],
        ["Blank original + multi-cause", "3", "10.0%", "Missing initial PartName with odor/vibration complaints (TRANSFER TUBE, CONTROL SERVO)"],
        ["Near-miss Top-5", "3", "10.0%", "True part ranked #2&ndash;#3 (OVEN, APU, RIB) behind high-frequency generics such as DOOR"],
        ["Early-year sparse history", "1", "3.3%", "3 Jan 2025 query with minimal prior local slice history"],
    ]
    add_tbl(
        "V1 Qualitative Error Analysis of 30 Held-Out 2025 B2 Top-1 Failures (docs/work/umar/)",
        ["Failure Category", "Count", "Share", "Observed FAA Maintenance Pattern"],
        v1_err_rows,
        [0.24, 0.08, 0.09, 0.59],
        right_cols={1, 2},
        compact=True,
    )

    add_h2("6.3 V2 Record Integrity Empirical Results (Shahmeer Atif)")
    p(
        "Under pre-registered M2 citation masking on untouched 2025 pairs (520 pairs/decisions), a zero-LLM deterministic text rule "
        "achieved <b>96.6% [93.5, 99.3]</b> precision, <b>91.7% [87.3, 95.7]</b> recall, and <b>1.4% [0.3, 2.6]</b> false-link rate "
        "&mdash; beating the deployed 3.8B <code>phi4-mini</code> classifier (62.9% precision, 80.9% recall, 20.7% false-link rate) "
        "without overlapping intervals (Figures 9&ndash;11, Table 17). Thirty analyzed errors traced misses to unannounced follow-ups lacking explicit "
        "contradiction phrasing (10/15) and false positives to left/right sibling location pairs (10/15)."
    )
    v2_rows = [
        ["Calibration Error (ECE, 2025 rank-1)", "<b>4.6% [3.8, 6.9]</b>", "33.5% [28.8, 39.2]"],
        ["Brier Score / Average Precision (2025)", "<b>0.032</b> / <b>96.7%</b>", "0.359 / 43.3%"],
        ["True-correction routing (n=157)", "<b>45.9%</b> auto (72) / <b>43.9%</b> review (69) / <b>10.2%</b> dismiss (16); all 520 pairs: 75 auto / 77 review / 368 dismiss (85.2% auto)", "55.4% auto / 26.1% review / 18.5% dismiss"],
        ["Wrong-link share in auto-accepted", "<b>4.0%</b> raw (3/75; bound 10.01% [12]; raw false-link 0.8%); <b>0/75</b> AI-audited", "<b>24.3% [16.7, 32.1]</b> auto-links wrong (false-link 7.7%)"],
    ]
    add_tbl("V2 Held-Out 2025 Integrity Calibration & Risk-Bounded Policy Results (Apples-to-Apples vs. handweighted_v0)", ["Metric (2025 Held-Out Split)", "L2 Fitted Policy (FYP-I Final)", "Legacy Hand-Weighted (as deployed)"], v2_rows, [0.34, 0.34, 0.32])
    add_fig("fig_v2_systems_2025.png", "V2 Held-Out 2025 M2 Detection Performance: Deterministic Rule vs. 3.8B Classifier.", max_h=235.0)
    add_fig("fig_v2_reliability_2025.png", "V2 Reliability Calibration Curve on 2025 Rank-1 Pairs (4.6% ECE vs. 33.5% Legacy).", max_h=260.0)
    add_fig("fig_v2_risk_coverage_2025.png", "V2 Selective Risk-Coverage Trade-Off at Primary Operating Point (alpha=0.03).", max_h=260.0)
    p(
        "<i>Transparent Boundary Disclosure:</i> Under raw benchmark labels, the 3/75 (4.0%) automatic error count yields a one-sided "
        "Clopper-Pearson [12] upper bound of <b>10.01%</b>, crossing the 10% protocol target marginally due to sample size. A secondary "
        "pre-registered blinded audit by two AI raters (<code>Claude Opus</code> and <code>Sonnet</code>; agreement 52/52, 2025 "
        "Cohen's kappa=1.00 [13]) classified all 3 flagged auto-links as genuine unannounced corrections (audited share 0/75, bound 3.9%); "
        "raw numbers remain primary pending human spot-checks (see Form 13, Appendix B)."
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
        "<b>Why the Rule Beats the Shipped Policy &mdash; and Why Both Remain Needed (Exploratory):</b> As shown in Table 18, "
        "the frozen text rule dominates on raw 2025 counts because 2024 label noise (unlabelled real corrections blocking "
        "alpha=0.02) forced <code>t_high=0.9584</code> to be conservative. However, a binary text rule cannot output a calibrated "
        "probability, expose a configurable risk dial (<code>alpha/beta</code>), or compute a finite-sample Clopper-Pearson upper "
        "bound. Crucially, all 981 announced pairs originate from a single operator (<code>AALA</code>) where 787/981 supplementals "
        "copy the original narrative verbatim and append the update; collecting multi-operator labels via <code>review_decisions</code> "
        "is therefore an explicit FYP-II priority."
    )
    retriage_rows = [
        ["Explicit links (Rule R1 citations)", "0", "<b>139</b>", "+139 deterministic supplemental links without LLM calls"],
        ["Auto-accepted (confidence &ge; t_high)", "356", "<b>35</b>", "Eliminates 321 overconfident legacy hand-weighted auto-links"],
        ["No action / dismissed (&lt; t_low)", "954", "<b>1,498</b>", "+544 low-risk pairs cleanly cleared"],
        ["Routed to human review (needs_review)", "446", "<b>84</b>", "<b>&minus;81.2% reduction</b> in supervisor review backlog"],
        ["Human-reviewed (immutable) / Skipped", "0 / &mdash;", "0 / 323", "304 unreadable stored outcomes + 19 supplemental-without-ID text"],
    ]
    add_tbl(
        "Live Staging Neo4j Aura Calibrated Re-Triage Dry-Run (2026-12-06, Read-Only, retriage_staging_20261206.txt)",
        ["Staging Queue Bucket", "Before (Legacy)", "After (Calibrated)", "Operational Impact (t_high=0.9584, t_low=0.6715)"],
        retriage_rows,
        [0.29, 0.13, 0.14, 0.44],
        right_cols={1, 2},
        compact=True,
    )
    p(
        "<b>Live Staging Re-Triage Dry-Run (Commit <code>3de7be2</code>, Table 19):</b> Executing the read-only calibrated policy "
        "against the live 2,079-record staging Neo4j Aura corpus (<code>2026-12-06 13:22&ndash;13:54 UTC</code>, <code>EXIT=0</code>) "
        "confirmed that activating <code>INTEGRITY_POLICY=calibrated</code> reduces the human review queue from 446 to <b>84 items</b> "
        "(&minus;81.2%) while resolving <b>139</b> explicit Rule R1 supplemental citations deterministically and curbing 321 legacy "
        "overconfident automatic links."
    )

    add_h2("6.4 V3 Investigation Sessions, EIG & Grounding Results (Muhammad Usman Al Haq)")
    p(
        "The frozen 2025 diagnostic policy test evaluated <b>157</b> correction pairs (140 originals, pre-access manifest hash "
        "verified) at Usman's pre-registered operating point (<code>tau_answer=0.80, g_min=0.50 bits</code>). Enabling calibrated "
        "abstention cut catastrophic Top-3 outcome misses across all cases from <b>74.52% to 1.27%</b> and raised accuracy among "
        "answered cases from <b>19.75% to 71.43% (5/7)</b> at 4.46% coverage (Table 20, Figure 12). Across fixed question budgets, "
        "EIG outperformed random questioning by <b>+8.92 pp</b> at budget 2 (21.02% vs 12.10%, 95% CI [3.07, 14.67]; Figure 13). Importantly, "
        "113/157 (71.97%) cases lacked the true outcome component in the top-10 candidate list (Figure 14)&mdash;identifying upstream retrieval "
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
    add_fig("fig_v3_frozen_2025_p1.png", "V3 Frozen 2025 Selective Accuracy vs. Coverage Trade-Off.", max_h=275.0)
    add_fig("fig_v3_frozen_2025_p2.png", "V3 Question Selection Budget Comparison: Expected Information Gain vs. Random.", max_h=275.0)
    add_fig("fig_v3_frozen_2025_p3.png", "V3 Retrieval Coverage Gap & Error Strata Breakdown (71.97% Top-10 Omission).", max_h=275.0)

    p(
        "<b>Blinded Grounding Calibration &amp; Real 600s Staging <code>phi4-mini</code> Comparison:</b> Scoring the 150-pair "
        "constructed FAA grounding packet with two independent blinded AI raters and a blinded adjudicator achieved 91.33% agreement "
        "(137/150, Cohen's [13] <b>kappa = 0.8610</b>), fitting experimental thresholds (<code>theta_lo=0.40, theta_hi=1.00</code>) with "
        "<b>88.24% (45/51)</b> disjoint validation accuracy (<code>supported</code> P=100%, R=94.12%). Applying this scorer to 30 real "
        "<code>phi4-mini</code> completions at 600s deadline (GitHub Actions run <code>47524371435</code>, zero timeouts, Table 21) "
        "demonstrated that supplying retrieved graph evidence yielded <b>64/66 (96.97%)</b> valid in-evidence citations versus <b>0/47 (0%)</b> "
        "when prompted without evidence (as expected when no context records are supplied), while still revealing 86.01% advisory/paraphrase "
        "weakness and slow CPU inference (mean 206.16 s evidence prose)&mdash;empirically justifying Halite's degraded deterministic fallback."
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
        "errors across two 7B candidates (Table 22). Compared against the 206.16 s CPU staging baseline (different hardware), both "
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
    p(
        "<b>Live Staging Aura Coded-Field Backfill (<code>WP-S5</code>, Commit <code>e02fb26</code>):</b> Following pre-run Neo4j Aura "
        "backup verification (<code>nodes_sha256: c2a5844b...</code>, <code>relationships_sha256: 2df7caf6...</code>), running "
        "<code>backfill_coded_fields.py</code> against the live 2,079-record staging corpus (<code>2026-12-06T15:16:16Z</code>, "
        "<code>docs/mid1/logs/wp_s5_coded_fields_backfill_receipt.json</code>) matched <b>2,079/2,079</b> records with <b>0 missing</b> "
        "and <b>0 conflicts</b>, writing <b>8,316 coded FAA fields</b> (<code>StageOfOperationCode</code>, <code>HowDiscoveredCode</code>, "
        "<code>NatureOfConditionA</code>, <code>PrecautionaryProcedureA</code>). An immediate second <code>--apply</code> rerun confirmed "
        "strict idempotency (<b>2,079 unchanged, 0 updated</b>) with post-run <code>/api/health</code> green (<code>neo4j</code>, "
        "<code>2,079</code> records); <code>SESSION_QUESTIONS_ENABLED</code> remains <code>false</code> pending controlled FYP-II cutover."
    )

    # -------------------------------------------------------------------------
    # CHAPTER 7: R&D CONTINUATION, FYP-2 PLAN, RISKS & LIMITATIONS
    # -------------------------------------------------------------------------
    add_chapter("Chapter 7: R&amp;D Continuation, FYP-II Plan, and Limitations", mode="body")

    add_h2("7.1 Structured FYP-II Engineering & Evaluation Plan")
    p(
        "To resolve the quantitative bottlenecks discovered in FYP-I Final, each vertical enters FYP-II with a pre-registered "
        "baseline, dated schedule (Table 23), and acceptance protocol (satisfying Form 5 Clause 6 [11]):"
    )
    bullets([
        "<b>V1 Retrieval Expansion (Umar):</b> Execute full 2,000-query multi-year Suite A/A-masked benchmark on staging VM corpus; "
        "mine causal <code>(SymptomPattern)-[:RESOLVED_BY]-&gt;(Part)</code> links from confirmed corrections to cut the 56.7% "
        "symptom-to-root-cause gap; ablate curated FAA abbreviations on 2024 tune; test cross-encoder top-candidate reranking.",
        "<b>V2 Integrity Hardening &amp; Reviewer Kappa (Shahmeer):</b> Enable <code>INTEGRITY_POLICY=calibrated</code> in production "
        "(validated by the Dec 6 staging dry-run cutting review load 446 &rarr; 84); expand candidate classification from top-1 to top-3 "
        "(~8% recall recovery); add left/right location-token guard against sibling findings; conduct a 60-item human supervisor agreement study (Cohen's kappa [13]).",
        "<b>V3 Grounding Sign-Off, Model Selection &amp; Academy Study (Usman):</b> Complete human spot-check of grounding labels before "
        "enabling <code>SESSION_GROUNDING_FILE</code>; record final interactive model choice from M4-verified 7B runs "
        "(<code>qwen2.5:7b-instruct</code> 16.30 s vs. <code>mistral:7b-instruct</code> 24.92 s, Table 22) and enable live EIG questions "
        "(now backed by 8,316 backfilled Aura coded fields); expand upstream retrieval coverage beyond the 71.97% top-10 "
        "omission rate; launch M07 Technician Academy (RQ5) using consented closed investigations with pre/post learner testing.",
        "<b>Formal Usability Evaluation (NFR-08):</b> Conduct moderated task-completion and System Usability Scale (SUS &ge; 75) "
        "evaluation with domain reviewers across Assets, Review Workbench, and Conversational Investigations.",
    ])
    fyp2_sched_rows = [
        ["Weeks 1&ndash;4", "V1 / V2 / V3", "Production cutover to INTEGRITY_POLICY=calibrated &amp; SESSION_QUESTIONS_ENABLED=true; V3 human grounding spot-check", "Staging /api/health confirms calibrated policy &amp; live EIG; grounding signed off"],
        ["Weeks 5&ndash;8 (FYP-II Mid)", "V1 / V2 / V3", "Suite A 2,000-query VM run + RESOLVED_BY causal mining; V2 top-3 + L/R guard; Neo4j graph tenancy; M07 Academy slice", "Suite A vs B5 beats Mid baseline; V2 kappa &ge; 0.80; Job Fair gate"],
        ["Weeks 9&ndash;12", "V2 / V3", "Multi-operator review_decisions collection; M07 Academy pre/post cohort trials (RQ5); M06 PDF/DOCX &amp; M08 export hardening", "Statistically tested RQ5 learning gain; PDF intake parser validated"],
        ["Weeks 13&ndash;15 (FYP-II Final)", "All", "Moderated technician usability evaluation (NFR-08); consolidated ablation suite &amp; final FYP-II report submission", "SUS &ge; 75 achieved; 100% open Form 10 actions closed with evidence"],
    ]
    add_tbl(
        "Structured FYP-II Milestone Schedule and Quantitative Acceptance Gates",
        ["FYP-II Window", "Verticals", "Planned Deliverables", "Acceptance Gate"],
        fyp2_sched_rows,
        [0.18, 0.12, 0.42, 0.28],
        compact=True,
    )

    story.append(CondPageBreak(155))
    add_h2("7.2 Consolidated Threats to Validity, Risks, and Limitations")
    p("Table 24 consolidates the principal threats to validity, empirical limitations, and engineering controls carried forward into FYP-II.")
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
        "Halite runs at <code>https://halite-mu.vercel.app</code> and connects to the hosted staging API at "
        "<code>https://dev1.corp.curatech.pk/halite-api</code>. After signing in at <code>/login</code> with organization "
        "credentials, users navigate across six role-appropriate workspaces:"
    )
    bullets([
        "<b>1. Executive Home Dashboard (<code>/app</code>):</b> Displays live telemetry cards (Neo4j 2,079-record status, model mode, "
        "review queue counts, active ranker mode), recent investigation summaries (loaded via 3.3 KB <code>?view=summary</code>), "
        "and quick navigation links.",
        "<b>2. Assets &amp; Knowledge Graph (<code>/app/assets</code>, <code>/app/graph</code>):</b> Filter 118 aircraft by tail (e.g., "
        "<code>813SK</code>), inspect chronological FAA records with validity banners, register new airframes, and explore interactive 3D "
        "subgraphs toggling <code>Part / System / AircraftModel</code> taxonomy overlays.",
        "<b>3. Evidence Search &amp; Evaluation Lab (<code>/app/search</code>, <code>/app/evaluation</code>):</b> Compare Lexical BM25, "
        "Dense, Heuristic, and Hybrid RRF rankings side-by-side; inspect superseded warnings linking to correcting reports; "
        "examine 2024/2025 Evaluation Lab charts and Case Replay.",
        "<b>4. Conversational Investigations (<code>/app/investigations</code>, <code>/app/investigations/experiments</code>):</b> Open an aircraft case, "
        "discuss symptoms in a clean turn-by-turn thread paired with animated live Relative Support bars, answer EIG clarifying "
        "questions, hover cited sentences to illuminate UTF-16 source spans, export an escaped A4 PDF report on close, or inspect "
        "frozen experimental results on <code>/app/investigations/experiments</code>.",
        "<b>5. Record Integrity, Intake &amp; Fleet Insights (<code>/app/integrity/review</code>, <code>/app/review-queue</code>, "
        "<code>/app/integrity</code>, <code>/app/integrity/cases</code>, <code>/app/maintenance-ingest</code>, "
        "<code>/app/integrity/insights</code>):</b> Upload FAA CSV or free-text/.txt records with field checks, accept/reject proposed links "
        "(mandatory rationale on rejection), monitor ECE &amp; Open Cases, and inspect descriptive fleet trends.",
        "<b>6. Team &amp; Workspace Administration (<code>/app/team</code>):</b> Admin-gated user governance interface to issue "
        "single-use role invitations (<code>Technician</code>, <code>Supervisor</code>, <code>Admin</code>), inspect active members, and "
        "deactivate compromised accounts with immediate JWT family revocation.",
    ])
    p(
        "Figures 15 and 16 illustrate Halite's delivered application shell in light mode (the How Halite Decides research view with "
        "full workspace navigation) and the Conversational Investigation Workspace from a local automated browser verification check "
        "on a synthetic seeded session under LLM-unavailable deterministic fallback (showing Relative Support bars, EIG clarification "
        "prompt, cited record links, and honesty badges)."
    )
    add_fig("fig_ui_experiments.png", "Delivered Application Shell (Light Mode): /app/investigations/experiments View with Full Workspace Navigation and Frozen 2025 Evaluation Controls.", max_h=285.0)
    add_fig("fig_ui_investigation.png", "Conversational Investigation Workspace (Local Automated Browser Check, Synthetic Seeded Session, LLM-Unavailable Deterministic Fallback): Relative Support Bars, EIG Clarification Prompt, and Cited Record Links.", max_h=285.0)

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
        "40.4% Top-5, p95 = 276.17 ms) led numerically across held-out 2025 pairs (with 95% confidence intervals overlapping B1/B2, n=141).",
        "<b>RQ3 &amp; Integrity Automation:</b> Under strict citation masking, deterministic text rules (96.6% P / 91.7% R) and "
        "calibrated L2 probabilities (4.6% ECE) enable ~85% automated candidate routing while surfacing genuine edge cases where "
        "3.8B classifiers struggle.",
        "<b>RQ4 &amp; Grounding Safety:</b> Calibrated abstention reduces wrongful top-3 suggestions across all 157 test cases from 74.52% "
        "to 1.27% by answering selectively at 4.46% coverage (7/157 answered; 71.43% [5/7] Top-1 accuracy, 95% CI [33.3, 100.0]), "
        "EIG questioning boosts budget-constrained diagnosis by +8.92 pp, and graph-constrained prompts lift in-evidence citation "
        "accuracy from 0% (no-evidence baseline arm) to 96.97% (evidence-grounded arm).",
    ])
    p(
        "<b>Recommendations for FYP-II:</b> Prioritize expanding upstream candidate recall (solving the 71.97% top-10 omission gap "
        "and 56.7% symptom-to-root-cause mismatch), completing human review sign-off over AI-rater audit samples, switching staging "
        "to calibrated integrity &amp; live EIG questions (now backed by verified Dec 6 re-triage and Aura backfill receipts), "
        "deploying M4-verified 7B local inference, and executing controlled technician trials for the M07 Academy and SUS usability benchmarks."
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
        "Submitted in compliance with FAST-NUCES BS FYP Handbook [11] (3rd Edition, Form 10, p. 45). Table 25 records proposal/Mid-I "
        "outcomes, formally logged methodological changes from Mid-I (CHG-001 to CHG-006), internal engineering remediation "
        "actions (INT-001 to INT-007), and carry-forward validation items (OPEN-001 to OPEN-003, with OPEN-002 completed Dec 6). "
        "The Panel status column is reserved for faculty panel sign-off at the defense."
    )
    f10_rows = [
        ["MID-001", "Proposal / Mid-I", "Proposal approved (Sep 14, 2026; 24.83/30, 0 panel changes); Mid-I clarification confirmed 0 written panel feedback issued", "All (logged Usman)", "Mid-I", "Done", "WORK_LOG.md L1140 (docs/work/usman/); Mid ch.3", "Carry fwd (panel confirm)"],
        ["CHG-001", "Proposal &sect;14", "Reorganize horizontal split into 3 end-to-end vertical sub-problems (V1/V2/V3) with isolated code &amp; tests", "All", "FYP-1 Final", "Done", "DEC-20261120; 323 non-merge commits (e02fb26)*", "Pending panel review"],
        ["CHG-002", "Proposal &sect;9.2", "Expand evaluation from 2,079 records to 3-year FAA temporal split (2023 fit / 2024 tune / 2025 test)", "Umar", "FYP-1 Final", "Done", "BENCHMARK_PROTOCOL.md; suite_b_*.json", "Pending panel review"],
        ["CHG-003", "Proposal &sect;11.9 / Mid", "Retire circular F1 0.762; adopt citation-masked M2 benchmark + L2 ECE 4.6%", "Shahmeer", "FYP-1 Final", "Done", "RECORD_INTEGRITY_EVIDENCE.md; PR #81/#84/#85", "Pending panel review"],
        ["CHG-004", "Proposal &sect;10.8", "Fix softmax+Other beliefs, Answer/Ask/Abstain gate (0.80/0.50), EIG questions", "Usman", "FYP-1 Final", "Done", "DECISION_LAYER_DESIGN.md; PR #48/#56", "Pending panel review"],
        ["CHG-005", "Mid-I Report", "Separate named-to-named part shifts &amp; enforce SubmissionDate temporal split", "Umar / Shahmeer", "FYP-1 Final", "Done", "test_held_out.py, test_investigation_temporal_evaluation.py; 981 pairs", "Pending panel review"],
        ["CHG-006", "Timeline PDF", "Prioritize calibrated policy, EIG, grounding (Must); slice intake &amp; insights", "All", "FYP-1 Final", "Done", "Frozen staging 94c204e &amp; main e02fb26 live", "Pending panel review"],
        ["INT-001", "WP-S0 Audit", "Split vertical extension ports (graph/repo, db/models) &amp; retire software fixtures", "Usman", "FYP-1 Final", "Done", "PRs #27,#42,#43,#48;<br/>refactor-equivalence.json", "Pending panel review"],
        ["INT-002", "WP-S1 Audit", "Separate JSON vs prose model modes; add allow_degraded &amp; 2,048-B prompt cap", "Usman", "FYP-1 Final", "Done", "prose.py; test_investigation_degraded.py", "Pending panel review"],
        ["INT-003", "WP-S2/#82/#83", "PostgreSQL session snapshots, RBAC, ChatGPT/Gemini UX, 3.3 KB summary payload", "Usman", "FYP-1 Final", "Done", "PRs #48, #56, #82, #83; site verify 47531335111", "Pending panel review"],
        ["INT-004", "WP-S6/#S8/#S10", "Source-word spans, 150-pair blinded audit (kappa 0.861), 600s staging ref &amp; M4 7B runs", "Usman / Shahmeer", "FYP-1 Final", "Partly", "PR #87, #92; human spot-check open (OPEN-003)", "Carry fwd"],
        ["INT-005", "V1 D1&ndash;D4 Audit", "Fix UUID tail exclusion, symptom weights, SUPERSEDES validity &amp; scan cap", "Umar / Usman", "FYP-1 Final", "Done", "d7982ba &amp; 8b962f6; test_diagnostic_retrieval.py, test_diagnostics_validity.py", "Pending panel review"],
        ["INT-006", "V2 D1&ndash;D10 Audit", "Wire Rule R1 links, atomic review graph updates &amp; INTEGRITY_POLICY toggle", "Shahmeer", "FYP-1 Final", "Done", "PRs #58, #84, #85; test_integrity_*.py", "Pending panel review"],
        ["INT-007", "WP-S11 CI Gate", "Enforce Ruff + >=80% pytest cov across all 9 modules (1,043 pass, 81.72%) + E2E", "Usman", "FYP-1 Final", "Done", "CI 47530756362 / 47666886425; 359 Vitest + E2E", "Pending panel review"],
        ["OPEN-001", "FYP-1 Audit", "Execute full 2,000-query multi-year Suite A/A-masked benchmark on staging VM corpus", "Umar", "FYP-2 Mid", "Open", "suite_a.py implemented; awaiting VM corpus run", "Carry fwd"],
        ["OPEN-002", "FYP-1 Audit", "Execute staging Aura coded-field backfill (WP-S5) &amp; V2 calibrated re-triage dry-run", "Umar / Shahmeer", "FYP-1 Final", "Done", "wp_s5_coded_fields_backfill_receipt.json (2,079/8,316, 0 conflicts); retriage_staging_20261206.txt (446&rarr;84 review, 0&rarr;139 R1)", "Pending panel review"],
        ["OPEN-003", "FYP-1 Audit", "Complete human spot-checks on V2 AI-audited pairs &amp; V3 150-pair grounding packet", "Shahmeer / Usman", "FYP-2 Wk 3", "Open", "label_audit_2025_M2.json; rater_a_blinded.csv", "Carry fwd"],
    ]
    add_tbl(
        "Official Form 10 &mdash; Panel Action Register (Exact Handbook Schema)",
        ["Action ID", "Raised at", "Required action / criticism", "Owner(s)", "Due by", "Status", "Evidence link / note", "Panel status"],
        f10_rows,
        [0.110, 0.092, 0.198, 0.102, 0.082, 0.080, 0.221, 0.115],
        compact=True,
    )
    f10_sig_rows = [[
        Paragraph("<b>Supervisor Sign-Off (Form 10):</b><br/>Syed Muhammad Saad Salman<br/>Date: December 6, 2026<br/><i>*Commit note: 69 Usman commits via i230585@isb.nu.edu.pk</i>", styles["Cell"]),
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
        "Submitted in compliance with FAST-NUCES BS FYP Handbook [11] (3rd Edition, Form 13, p. 46, and AI Log Countersignature Policy, "
        "p. 65). Table 26 declares contribution boundaries and validation controls for every external tool, model, AI rater, and API across "
        "all three project verticals. Companion disclosure files live under <code>docs/fyp1-final/</code> "
        "(<code>FORM13_TOOL_GENAI_DISCLOSURE.md</code>) and per-owner logs in <code>docs/work/*/AI_DISCLOSURE_DECEMBER.md</code>."
    )
    f13_rows = [
        ["Coding Agents (Claude Code, OpenAI Codex, Antigravity / Cursor)",
         "V1, V2, V3 backend modules, React views, tests, CI workflows, Knowledge Bank ADRs, chapter drafts",
         "Core-assist",
         "Students defined vertical boundaries, hypotheses (RQ1&ndash;RQ5), temporal split rules, thresholds (alpha=0.03; tau=0.80, g_min=0.50), defect audits, UX flows, and manual edits",
         "Automated Ruff lint, 1,043 pytest (81.72% cov), 359 Vitest, Docker/Playwright E2E, temporal no-leak assertions, and test_umar_report_numbers.py"],
        ["Blinded AI Raters (Claude Opus/Sonnet in V2; AI Rater A/B + Adjudicator C in V3)",
         "V2 2024 57-item (kappa 0.87) &amp; 2025 52-item (kappa 1.00) audits; V3 150-pair grounding packet (kappa 0.8610)",
         "Core-assist (audit only; not humans)",
         "Designed blinded sampling rubrics (LABEL_RUBRIC.md, grounding_packet.py), stripped arms, built deterministic eval scripts",
         "Disclosed explicitly with Cohen's kappa [13]; kept secondary/experimental (SESSION_GROUNDING_FILE off until human spot-check OPEN-003)"],
        ["Ollama local LLMs: phi4-mini (3.8B), qwen2.5:7b, mistral:7b",
         "V2 candidate classifier; V3 observation extractor, phrasing &amp; M4 interactive latency study (WP-S10)",
         "Support (measured system)",
         "Replaced SaaS LLM limits; isolated JSON vs prose modes, 2,048-B prompt cap, deterministic degraded fallback, calibrated rules beating LLM",
         "Graph citation checker verifies IDs (test_citation_validation.py); ranking &amp; Answer/Ask/Abstain decisions remain strictly non-LLM"],
        ["Groq Cloud API (Llama 3, retired post-Mid-I)",
         "Mid-I historical one-shot diagnostics &amp; conflict screen prototype (measure_groq_usage.py)",
         "Support (retired post-Mid-I)",
         "Migrated completely to local Ollama runtime to remove rate limits and external SaaS data egress",
         "Zero FYP-I Final runtime dependency; historical Mid-I reference only (Table 9)"],
        ["FastEmbed ONNX (BAAI / bge-small-en-v1.5, 384-d)",
         "V1 dense B3/hybrid B5 rankers; V3 optional semantic grounding port",
         "Core-assist (pretrained encoder)",
         "Built ONNX mmap cache, faa_text narrative cleaner, k=60 RRF fusion [16], live BM25 fallback [15]",
         "Verified on leakage-free 2024 tune (n=345) &amp; 2025 held-out (n=141) with 1,000 bootstrap draws"],
        ["Data, UI &amp; Infra (Neo4j, PostgreSQL, FastAPI, React, Vite, ReportLab, GitHub Actions, Vercel)",
         "Graph traversal, identity/session DB, REST API, SPA charts, CI/CD, PDF generation",
         "Support",
         "Dual-store schema, RBAC tenancy, ?view=summary 360x compression, Handbook A4 PDF compiler",
         "Verified via live Docker Compose smoke, staging health SHA checks, and Playwright site E2E"],
    ]
    add_tbl(
        "Official Form 13 &mdash; External Tool / API / GenAI Disclosure Sheet",
        ["Tool / API / model / template used", "Used in which part?", "Support / core category", "Student contribution beyond tool", "Validation / risk control"],
        f13_rows,
        [0.18, 0.19, 0.135, 0.265, 0.23],
        compact=True,
    )
    decl_p = Paragraph(
        _fmt(
            "<b>Student Declaration (Handbook p. 46):</b> We confirm that the above disclosure is accurate to the best of our knowledge. "
            "Hiding core tool, API, or GenAI use may lead to mark deduction, re-defense, re-scoping, or academic integrity action."
        ),
        styles["Body"],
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
        [Paragraph("<b>Supervisor AI Log Countersignature (p. 65):</b><br/>Syed Muhammad Saad Salman<br/><i>(Companion logs: AI_DISCLOSURE_DECEMBER.md in docs/work/*/)</i>", styles["Cell"]),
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
    story.append(KeepTogether([decl_p, Spacer(1, 4), f13_sig]))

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
