"""Prepare high-resolution figures and cleaned supervisor signature for the unified FYP-1 Final Report."""
from __future__ import annotations

import json
import os
from pathlib import Path

import fitz  # pymupdf
import matplotlib
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

matplotlib.use("Agg")

REPO_ROOT = Path(__file__).resolve().parents[3]
ASSETS_DIR = Path(__file__).resolve().parent / "assets"
SIG_SOURCE = Path(os.environ["HALITE_SUPERVISOR_SIG"]) if os.environ.get("HALITE_SUPERVISOR_SIG") else None


def prepare_supervisor_signature() -> Path:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    out = ASSETS_DIR / "supervisor_signature.png"
    if SIG_SOURCE is None or not SIG_SOURCE.exists():
        if out.exists():
            return out
        raise FileNotFoundError(
            f"Supervisor signature asset not found at {out}; pass HALITE_SUPERVISOR_SIG to regenerate."
        )

    img = Image.open(SIG_SOURCE).convert("RGBA")
    arr = np.array(img)
    # Identify ink pixels (non-white / dark ink strokes)
    gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    is_ink = (gray < 228) | (
        (np.max(arr[:, :, :3], axis=2) - np.min(arr[:, :, :3], axis=2)) > 22
    )
    ys, xs = np.where(is_ink)
    if len(xs) == 0 or len(ys) == 0:
        raise ValueError("No signature strokes detected in signature image")

    pad = 14
    x0 = max(0, int(xs.min()) - pad)
    x1 = min(arr.shape[1], int(xs.max()) + pad + 1)
    y0 = max(0, int(ys.min()) - pad)
    y1 = min(arr.shape[0], int(ys.max()) + pad + 1)
    cropped = arr[y0:y1, x0:x1].copy()

    # Smooth alpha falloff on near-white background for crisp PDF embedding
    c_gray = 0.299 * cropped[:, :, 0] + 0.587 * cropped[:, :, 1] + 0.114 * cropped[:, :, 2]
    chroma = np.max(cropped[:, :, :3], axis=2) - np.min(cropped[:, :, :3], axis=2)
    alpha = np.clip((242.0 - c_gray) * 6.0, 0, 255)
    alpha = np.where(chroma > 28, 255, alpha).astype(np.uint8)
    cropped[:, :, 3] = alpha

    Image.fromarray(cropped, mode="RGBA").save(out)
    return out


def rasterize_vector(src: Path, out_prefix: str, dpi: int = 300) -> list[Path]:
    doc = fitz.open(src)
    scale = dpi / 72.0
    mat = fitz.Matrix(scale, scale)
    outputs: list[Path] = []
    for idx, page in enumerate(doc):
        pix = page.get_pixmap(matrix=mat, alpha=False)
        suffix = "" if len(doc) == 1 else f"_p{idx + 1}"
        out = ASSETS_DIR / f"{out_prefix}{suffix}.png"
        pix.save(str(out))
        outputs.append(out)
    return outputs


def build_system_architecture_fig() -> Path:
    out = ASSETS_DIR / "fig_system_architecture.png"
    fig, ax = plt.subplots(figsize=(10.5, 5.8), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 60)
    ax.axis("off")

    def box(x, y, w, h, title, lines, fc="#F8FAFC", ec="#1E3A5F", title_fc="#1E3A5F", title_tc="white"):
        rect = mpatches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.3,rounding_size=1.2",
            facecolor=fc, edgecolor=ec, linewidth=1.4,
        )
        ax.add_patch(rect)
        header_h = 4.2
        header = mpatches.FancyBboxPatch(
            (x, y + h - header_h), w, header_h,
            boxstyle="round,pad=0.2,rounding_size=0.8",
            facecolor=title_fc, edgecolor=ec, linewidth=1.0,
        )
        ax.add_patch(header)
        ax.text(x + w / 2, y + h - header_h / 2, title, ha="center", va="center",
                fontsize=8.8, fontweight="bold", color=title_tc, family="sans-serif")
        body_y = y + h - header_h - 1.6
        for line in lines:
            ax.text(x + 1.2, body_y, line, ha="left", va="top", fontsize=7.6, color="#1E293B", family="sans-serif")
            body_y -= 2.7

    def arrow(x1, y1, x2, y2, label=""):
        ax.annotate(
            "", xy=(x2, y2), xytext=(x1, y1),
            arrowprops=dict(arrowstyle="-|>", color="#475569", lw=1.3, mutation_scale=11),
        )
        if label:
            ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.9, label, ha="center", va="bottom",
                    fontsize=7.2, color="#334155", fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="none", alpha=0.88))

    # Top title banner inside figure
    ax.text(50, 58.2, "Halite Three-Vertical Production & Research Architecture (FYP-1 Final)",
            ha="center", va="center", fontsize=11.0, fontweight="bold", color="#0F172A")

    # Left: Frontend SPA
    box(
        1, 18, 21.5, 34,
        "React 18 SPA (Vercel)",
        [
            "V2 App Shell & Auth / RBAC",
            "• Assets, Review, Integrity, Ingest",
            "• Fleet Insights & Open Cases",
            "V1 Search & Eval Views",
            "• Evidence Search (B1/B2/B3/B5)",
            "• 3D Graph + Eval Lab (Replay)",
            "V3 Investigations & Home",
            "• Home Telemetry & SWR Cache",
            "• Chat Thread + Animated Beliefs",
            "• EIG Question + Word Highlight",
        ],
        fc="#F8FAFC", ec="#0F4C81", title_fc="#0F4C81"
    )

    # Middle: FastAPI Backend Gateway
    box(
        33, 11, 32.5, 42,
        "FastAPI Application & Vertical Ports",
        [
            "Security & Auth: JWT + Argon2 + RBAC + Rate Limit",
            "V1 Retrieval Port (backend/retrieval/ & evaluation/)",
            "  • ranker_port, BM25 (B2), FastEmbed (B3), RRF (B5)",
            "  • Evaluation Lab metrics + Case Replay API",
            "V2 Integrity Port (backend/integrity/ & conflict_engine)",
            "  • Rule R1 citations, M2 masked features, logistic cal.",
            "  • INTEGRITY_POLICY (auto-accept / dismiss / review)",
            "  • Reviewed SUPERSEDES / NOT_SUPERSEDES decisions",
            "V3 Investigation Port (backend/investigation/)",
            "  • Temperature softmax beliefs + 'other' bucket",
            "  • Answer / Ask (EIG bits) / Abstain stopping gate",
            "  • Grounding span matcher + Degraded fallback + PDF",
        ],
        fc="#F1F5F9", ec="#1D4ED8", title_fc="#1D4ED8"
    )

    # Right column: Data & ML Stores
    box(
        74, 41, 25, 13,
        "Neo4j Aura Graph DB",
        [
            "• 2,079 FAA SDR ServiceRecords",
            "• 118 Aircraft | 300 Parts | 159 Systems",
            "• ABOUT, PRECEDED_BY, SUPERSEDES",
        ],
        fc="#ECFDF5", ec="#047857", title_fc="#047857"
    )

    box(
        74, 25.5, 25, 13,
        "PostgreSQL Identity & Sessions",
        [
            "• users, organisations, audit_events",
            "• diagnostic_sessions, turns, snapshots",
            "• review_decisions, evaluation_runs",
        ],
        fc="#EFF6FF", ec="#1E40AF", title_fc="#1E40AF"
    )

    box(
        74, 10, 25, 13,
        "Local Models (Zero External Leak)",
        [
            "• FastEmbed: bge-small-en-v1.5 (384-d)",
            "• Ollama: phi4-mini 3.8B (prose/classifier)",
            "• Model never decides ranking/policy",
        ],
        fc="#FFF7ED", ec="#C2410C", title_fc="#C2410C"
    )

    # Arrows
    arrow(22.8, 35, 32.7, 35, "HTTPS REST\nJSON / ?view")
    arrow(65.8, 46, 73.7, 47.5, "Cypher R/W")
    arrow(65.8, 32, 73.7, 32, "SQLAlchemy")
    arrow(65.8, 18, 73.7, 16.5, "ONNX / HTTP")

    ax.text(
        50, 3.8,
        "Ownership Boundary: Cross-vertical calls stay strictly behind ranker_port, integrity.validity, and auth_service contracts.",
        ha="center", va="center", fontsize=8.0, style="italic", color="#475569"
    )

    fig.tight_layout(pad=0.3)
    fig.savefig(out, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def build_v1_suite_b_fig() -> Path:
    out = ASSETS_DIR / "fig_v1_suite_b_2025.png"
    tune_data = json.loads((REPO_ROOT / "docs/mid1/logs/suite_b_tune_2024_all.json").read_text(encoding="utf-8"))
    test_all = json.loads((REPO_ROOT / "docs/mid1/logs/suite_b_test_2025_all_rankers.json").read_text(encoding="utf-8"))
    test_b4 = json.loads((REPO_ROOT / "docs/mid1/logs/suite_b_test_2025_b4.json").read_text(encoding="utf-8"))
    test_b5_triple = json.loads((REPO_ROOT / "docs/mid1/logs/suite_b_test_2025_b5_triple.json").read_text(encoding="utf-8"))
    test_b6 = json.loads((REPO_ROOT / "docs/mid1/logs/suite_b_test_2025_b6.json").read_text(encoding="utf-8"))

    t24 = {r["ranker"]: r for r in tune_data["runs"]}
    t25 = {r["ranker"]: r for r in test_all["runs"]}
    t25["b4"] = test_b4["runs"][0]
    t25["b5_triple"] = test_b5_triple["runs"][0]
    t25["b6"] = test_b6["runs"][0]

    keys = ["b0", "b1", "b2", "b3", "b4", "b5", "b6"]
    labels = [
        "B0\nMid Frozen",
        "B1\nMid Fixed",
        "B2\nBM25",
        "B3\nDense BGE",
        "B4\nGraph Only",
        "B5\nHybrid RRF",
        "B6\nFitted Lin.",
    ]

    top1_24 = [t24[k]["top1_accuracy"] * 100 for k in keys]
    top1_25 = [t25[k]["top1_accuracy"] * 100 for k in keys]
    top5_25 = [t25[k]["top5_accuracy"] * 100 for k in keys]
    ci_low_25 = [t25[k]["top1_accuracy"] * 100 - t25[k]["top1_ci_95"][0] * 100 for k in keys]
    ci_high_25 = [t25[k]["top1_ci_95"][1] * 100 - t25[k]["top1_accuracy"] * 100 for k in keys]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.3), dpi=300, sharey=True)
    x = np.arange(len(keys))
    w = 0.36

    ax1.bar(x - w / 2, top1_24, width=w, color="#94A3B8", label="2024 Tune Top-1 (n=345)")
    b25 = ax1.bar(
        x + w / 2, top1_25, width=w, color="#1D4ED8",
        yerr=[ci_low_25, ci_high_25], capsize=3, error_kw=dict(ecolor="#0F172A", lw=1.0),
        label="2025 Held-Out Top-1 (n=141, 95% CI)"
    )
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=7.8)
    ax1.set_ylabel("Resolution-Part Accuracy (%)", fontsize=9.0, fontweight="bold")
    ax1.set_title("Top-1 Accuracy (2024 Tune vs 2025 Held-Out)", fontsize=9.5, fontweight="bold")
    ax1.set_ylim(0, 52)
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.legend(fontsize=7.3, loc="upper left")
    for idx_b, bar in enumerate(b25):
        h = bar.get_height()
        label_y = h + ci_high_25[idx_b] + 1.0
        ax1.text(bar.get_x() + bar.get_width() / 2, label_y, f"{h:.1f}%", ha="center", va="bottom",
                 fontsize=6.9, color="#0F172A", fontweight="bold")

    # Right: 2025 Held-out Top-1 vs Top-5 + Triple ablation note cleanly placed above bars
    ax2.bar(x - w / 2, top1_25, width=w, color="#1D4ED8", label="2025 Top-1 (n=141)")
    b25_top5 = ax2.bar(x + w / 2, top5_25, width=w, color="#059669", label="2025 Top-5 (n=141)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=7.8)
    ax2.set_title("2025 Held-Out Top-1 vs Top-5 (B5 RRF Leads)", fontsize=9.5, fontweight="bold")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.legend(fontsize=7.3, loc="upper left")
    for bar in b25_top5:
        h = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width() / 2, h + 0.9, f"{h:.1f}%", ha="center", va="bottom",
                 fontsize=6.9, color="#065F46", fontweight="bold")

    triple_txt = f"Triple RRF (B2+B3+B4): {t25['b5_triple']['top1_accuracy']*100:.1f}% Top-1 / {t25['b5_triple']['top5_accuracy']*100:.1f}% Top-5"
    ax2.text(0.98, 0.95, triple_txt, transform=ax2.transAxes, ha="right", va="top",
             fontsize=7.0, color="#334155",
             bbox=dict(boxstyle="round,pad=0.25", facecolor="#F8FAFC", edgecolor="#CBD5E1"))

    fig.tight_layout(pad=0.7)
    fig.savefig(out, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def build_cicd_pipeline_fig() -> Path:
    out = ASSETS_DIR / "fig_cicd_pipeline.png"
    fig, ax = plt.subplots(figsize=(10.5, 4.6), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 46)
    ax.axis("off")

    ax.text(50, 43.6, "Halite Automated CI/CD Pipeline & Verified Contribution Evidence",
            ha="center", va="center", fontsize=11.4, fontweight="bold", color="#0F172A")

    def stage(x, y, w, h, title, items, fc, ec):
        r = mpatches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=1.0",
                                    facecolor=fc, edgecolor=ec, lw=1.4)
        ax.add_patch(r)
        ax.text(x + w / 2, y + h - 2.4, title, ha="center", va="center",
                fontsize=9.0, fontweight="bold", color=ec)
        ax.plot([x + 0.8, x + w - 0.8], [y + h - 4.6, y + h - 4.6], color=ec, lw=0.8, alpha=0.5)
        yy = y + h - 6.4
        for line in items:
            ax.text(x + 0.9, yy, line, ha="left", va="top", fontsize=7.9, color="#1E293B")
            yy -= 3.05

    stage(1.5, 13.5, 20.5, 26.5, "1. GitHub PR / Push", [
        "317 non-merge commits",
        "on main (SHA 100291d):",
        "• Usman: 155 commits*",
        "• Shahmeer: 110 commits",
        "• Umar: 52 commits",
        "Vertical ownership rules",
        "enforced per PR review.",
    ], "#F8FAFC", "#334155")

    stage(25.0, 13.5, 25.0, 26.5, "2. Parallel CI Gates", [
        "Backend (Python 3.11):",
        "• Ruff static lint pass",
        "• 1,043 Pytest pass",
        "  (81.72% cov >= 80%)",
        "Frontend (Node 20):",
        "• 359 Vitest specs pass",
        "• Production Vite build",
    ], "#EFF6FF", "#1D4ED8")

    stage(53.0, 13.5, 22.5, 26.5, "3. Full-Stack Smoke", [
        "Docker Compose Stack:",
        "• Live Neo4j + Postgres",
        "• verify_mid1_runtime.py",
        "• verify_sessions_runtime",
        "• Held-out replay lock",
        "Playwright Chromium E2E:",
        "• Research & Question UI",
    ], "#ECFDF5", "#047857")

    stage(78.5, 13.5, 20.0, 26.5, "4. Continuous Deploy", [
        "On merge to main:",
        "• deploy-staging.yml",
        "  updates dev1 VM",
        "• Vercel builds SPA",
        "• verify-production-site",
        "  checks /api/health SHA",
        "  & 2,079 live records",
    ], "#FFF7ED", "#C2410C")

    for (x1, x2) in [(22.2, 24.8), (50.2, 52.8), (75.7, 78.3)]:
        ax.annotate("", xy=(x2, 26.5), xytext=(x1, 26.5),
                    arrowprops=dict(arrowstyle="-|>", color="#475569", lw=1.6, mutation_scale=12))

    banner = mpatches.FancyBboxPatch((1.5, 2.0), 97.0, 8.6, boxstyle="round,pad=0.2,rounding_size=0.8",
                                     facecolor="#F1F5F9", edgecolor="#64748B", lw=1.0)
    ax.add_patch(banner)
    ax.text(50, 8.0, "CI/CD Proof: Staging Freeze 94c204e (CI 47530756362 | Deploy 47531100193 | Site Verify 47531335111) & Main 100291d (CI 47646309032)",
            ha="center", va="center", fontsize=8.3, fontweight="bold", color="#0F172A")
    ax.text(50, 5.2, "Live /api/health: status=ok | graph_mode=neo4j | llm_mode=live (phi4-mini) | auth_db_mode=postgresql | maintenance_record_count=2079",
            ha="center", va="center", fontsize=7.8, color="#334155")
    ax.text(50, 2.9, "*Includes 69 Usman commits authored via local git identity 'Your Name <i230585@isb.nu.edu.pk>' (roll 23I-0585); github.com/umaritics/halite",
            ha="center", va="center", fontsize=7.2, style="italic", color="#475569")

    fig.tight_layout(pad=0.3)
    fig.savefig(out, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def build_data_schema_fig() -> Path:
    out = ASSETS_DIR / "fig_data_schema.png"
    fig, ax = plt.subplots(figsize=(10.5, 5.4), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 56)
    ax.axis("off")

    ax.text(50, 54.0, "Halite Dual-Store Data Schema (Neo4j Aura Graph + PostgreSQL Relational Store)",
            ha="center", va="center", fontsize=10.8, fontweight="bold", color="#0F172A")

    # Left outer panel: Neo4j Aura Graph Schema
    left_bg = mpatches.FancyBboxPatch((1.5, 2.0), 47.0, 49.0, boxstyle="round,pad=0.3,rounding_size=1.2",
                                      facecolor="#F0FDF4", edgecolor="#047857", lw=1.4)
    ax.add_patch(left_bg)
    ax.text(25.0, 48.8, "Neo4j Aura Knowledge Graph (Immutable Provenance)",
            ha="center", va="center", fontsize=9.2, fontweight="bold", color="#065F46")

    def node_box(x, y, w, h, title, sub, fc="white", ec="#047857"):
        r = mpatches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=0.9",
                                    facecolor=fc, edgecolor=ec, lw=1.3)
        ax.add_patch(r)
        ax.text(x + w / 2, y + h * 0.63, title, ha="center", va="center",
                fontsize=8.3, fontweight="bold", color="#0F172A")
        ax.text(x + w / 2, y + h * 0.28, sub, ha="center", va="center",
                fontsize=7.2, color="#334155")

    node_box(3.5, 34.0, 17.0, 9.0, ":Asset (n=118)", "asset_key, make_model")
    node_box(29.8, 34.0, 17.5, 9.0, ":AircraftModel (n=13)", "make | model hub")
    node_box(13.0, 18.5, 24.0, 9.5, ":ServiceRecord (n=2,079)", "record_id, symptom, jasc, status")
    node_box(4.0, 4.5, 18.0, 8.5, ":Part (n=300)", "normalized part_name")
    node_box(28.0, 4.5, 18.5, 8.5, ":System (n=159)", "ATA / JASC subsystem")

    def edge_arrow(x1, y1, x2, y2, label, color="#047857", rad=0.0):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>", color=color, lw=1.3,
                                    connectionstyle=f"arc3,rad={rad}", mutation_scale=10))
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        if rad > 0.15:
            mx -= 4.5
        elif rad < -0.15:
            mx += 4.5
        ax.text(mx, my, label, ha="center", va="center", fontsize=6.9, fontweight="bold",
                color=color, bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="none", alpha=0.9))

    edge_arrow(20.7, 38.5, 29.6, 38.5, "OF_MODEL\n(118)")
    edge_arrow(19.0, 28.2, 13.0, 33.8, "ABOUT (2,079)")
    edge_arrow(17.5, 18.3, 13.0, 13.2, "INVOLVES\n(2,054)")
    edge_arrow(31.5, 18.3, 36.5, 13.2, "CONCERNS\n(2,079)")

    # Self-loop annotations on ServiceRecord for temporal & validity edges
    ax.text(38.5, 25.0, "Self-Edges:", ha="left", va="center", fontsize=7.0, fontweight="bold", color="#0F172A")
    ax.text(38.5, 22.5, "• PRECEDED_BY", ha="left", va="center", fontsize=6.9, color="#047857")
    ax.text(38.5, 20.2, "• SUPERSEDES", ha="left", va="center", fontsize=6.9, color="#B91C1C", fontweight="bold")
    ax.text(38.5, 17.9, "• NOT_SUPERSEDES", ha="left", va="center", fontsize=6.9, color="#475569")

    # Right outer panel: PostgreSQL Relational Store
    right_bg = mpatches.FancyBboxPatch((51.5, 2.0), 47.0, 49.0, boxstyle="round,pad=0.3,rounding_size=1.2",
                                       facecolor="#EFF6FF", edgecolor="#1D4ED8", lw=1.4)
    ax.add_patch(right_bg)
    ax.text(75.0, 48.8, "PostgreSQL Relational & Audit Store",
            ha="center", va="center", fontsize=9.2, fontweight="bold", color="#1E40AF")

    def tbl_box(x, y, w, h, title, cols, ec="#1D4ED8"):
        r = mpatches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2,rounding_size=0.7",
                                    facecolor="white", edgecolor=ec, lw=1.2, zorder=3)
        ax.add_patch(r)
        ax.text(x + 1.0, y + h - 1.8, title, ha="left", va="top", fontsize=7.9, fontweight="bold", color=ec, zorder=4)
        ax.plot([x + 0.6, x + w - 0.6], [y + h - 3.6, y + h - 3.6], color="#CBD5E1", lw=0.8, zorder=4)
        ax.text(x + 1.0, y + h - 4.4, cols, ha="left", va="top", fontsize=7.0, color="#1E293B", zorder=4)

    tbl_box(55.0, 36.5, 19.5, 9.8, "Identity & RBAC (M01)",
            "• users (id, org_id, role)\n• organisations, invites\n• audit_events (actor, ts)", ec="#1E40AF")
    tbl_box(76.5, 36.5, 20.5, 9.8, "V1 Evaluation Store",
            "• evaluation_runs\n• suite B/A JSON runs\n• 95% bootstrap metadata", ec="#0F766E")

    tbl_box(55.0, 20.5, 42.0, 13.5, "V2 Record Integrity Audit Store (Shahmeer)",
            "• review_decisions (new_id, prior_id, action, reason, reviewer, decided_at)\n"
            "• calibration_models (version, M2 coefficients, ECE, t_low, t_high)\n"
            "• Ensures re-runs never overwrite human Accept / Reject decisions", ec="#B45309")

    tbl_box(55.0, 4.2, 42.0, 13.8, "V3 Durable Investigation Snapshots (Usman)",
            "• diagnostic_sessions (id, user_id, org_id, asset_key, status, closed_outcome)\n"
            "• session_turns (turn_idx, symptom, action, question_key, reply, refs)\n"
            "• session_snapshots (frozen beliefs, b_other, entropy, evidence_ids, word_spans)", ec="#1D4ED8")

    # Clean gutter FK rail on left of Postgres boxes (no crossing over box text)
    ax.plot([55.0, 53.0, 53.0], [40.5, 40.5, 11.0], color="#64748B", lw=1.1, ls="--", zorder=2)
    ax.annotate("", xy=(54.8, 27.2), xytext=(53.0, 27.2),
                arrowprops=dict(arrowstyle="-|>", color="#64748B", lw=1.1, mutation_scale=9), zorder=2)
    ax.annotate("", xy=(54.8, 11.0), xytext=(53.0, 11.0),
                arrowprops=dict(arrowstyle="-|>", color="#64748B", lw=1.1, mutation_scale=9), zorder=2)
    ax.text(53.4, 34.8, "FK: user_id", ha="left", va="center", fontsize=6.4, color="#475569",
            bbox=dict(boxstyle="round,pad=0.1", facecolor="#EFF6FF", edgecolor="none"))

    fig.tight_layout(pad=0.3)
    fig.savefig(out, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def build_investigation_sequence_fig() -> Path:
    out = ASSETS_DIR / "fig_investigation_sequence.png"
    fig, ax = plt.subplots(figsize=(10.5, 5.5), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 58)
    ax.axis("off")

    ax.text(50, 56.0, "Multi-Turn Investigation Sequence Diagram (Deterministic Decision Core + Grounded Prose)",
            ha="center", va="center", fontsize=10.5, fontweight="bold", color="#0F172A")

    actors = [
        (7.5, "Technician /\nReact SPA"),
        (26.5, "FastAPI\n/api/sessions"),
        (46.0, "V1 Ranker +\nNeo4j Aura"),
        (65.5, "V3 Beliefs &\nEIG Gate"),
        (86.0, "phi4-mini +\nGrounding/DB"),
    ]
    top_y = 48.0
    bot_y = 4.0
    for x, label in actors:
        r = mpatches.FancyBboxPatch((x - 7.5, top_y), 15.0, 5.2, boxstyle="round,pad=0.2,rounding_size=0.6",
                                    facecolor="#1E3A5F", edgecolor="#0F172A", lw=1.0)
        ax.add_patch(r)
        ax.text(x, top_y + 2.6, label, ha="center", va="center", fontsize=7.6, fontweight="bold", color="white")
        ax.plot([x, x], [top_y, bot_y], color="#94A3B8", lw=1.1, ls="--", zorder=1)

    def seq(step_y, x1, x2, text, color="#1D4ED8", dashed=False):
        ls = "--" if dashed else "-"
        ax.annotate("", xy=(x2, step_y), xytext=(x1, step_y),
                    arrowprops=dict(arrowstyle="-|>", color=color, lw=1.4, linestyle=ls, mutation_scale=11), zorder=3)
        mx = (x1 + x2) / 2
        ax.text(mx, step_y + 0.85, text, ha="center", va="bottom", fontsize=7.3, fontweight="bold", color=color,
                bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="none", alpha=0.92), zorder=4)

    seq(43.5, 7.5, 26.5, "1. POST symptom + org JWT", "#0F172A")
    seq(39.0, 26.5, 46.0, "2. Tail history + B5/B1 rank + SUPERSEDES", "#047857")
    seq(34.5, 46.0, 26.5, "3. Top-10 ranked parts & active evidence IDs", "#047857", dashed=True)
    seq(29.8, 26.5, 65.5, "4. Compute softmax beliefs + b_other mass", "#1D4ED8")
    seq(25.0, 65.5, 65.5, "")  # self-note below
    ax.text(66.5, 25.4, "5. Stopping Gate: Answer (>=0.80, >=2 refs)\n    | Ask EIG (>=0.50 bits, <=3 q) | Abstain",
            ha="left", va="center", fontsize=7.0, color="#1E40AF",
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#EFF6FF", edgecolor="#93C5FD"))
    seq(19.5, 26.5, 86.0, "6. Compact <=2,048B prompt (prose mode) -> phi4-mini", "#C2410C")
    seq(14.8, 86.0, 86.0, "")
    ax.text(85.0, 14.8, "7. Timeout? -> allow_degraded fallback\n   Check graph IDs + UTF-16 word spans\n   Save immutable Postgres snapshot",
            ha="right", va="center", fontsize=6.9, color="#7C2D12",
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#FFF7ED", edgecolor="#FDBA74"))
    seq(9.0, 26.5, 7.5, "8. Animated belief bars + EIG QuestionCard + spans", "#0F172A", dashed=True)

    fig.tight_layout(pad=0.3)
    fig.savefig(out, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def build_use_case_diagram_fig() -> Path:
    out = ASSETS_DIR / "fig_use_case_diagram.png"
    fig, ax = plt.subplots(figsize=(10.5, 5.4), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 54)
    ax.axis("off")

    ax.text(50, 51.5, "Halite System Use-Case Boundary & Role-Based Governance (UC-01 to UC-12)",
            ha="center", va="center", fontsize=11.4, fontweight="bold", color="#0F172A")

    sys_box = mpatches.FancyBboxPatch((21, 3.2), 58, 45.2, boxstyle="round,pad=0.3,rounding_size=1.2",
                                      facecolor="#F8FAFC", edgecolor="#1E3A8A", lw=1.6)
    ax.add_patch(sys_box)
    ax.text(50, 46.3, "Halite Maintenance Diagnostics & Integrity Platform",
            ha="center", va="center", fontsize=9.8, fontweight="bold", color="#1E3A8A")

    def actor(x, y, label, col="#0F172A"):
        ax.add_patch(mpatches.Circle((x, y + 3.2), 1.4, facecolor="white", edgecolor=col, lw=1.5))
        ax.plot([x, x], [y + 1.8, y - 0.8], color=col, lw=1.5)
        ax.plot([x - 1.6, x + 1.6], [y + 1.0, y + 1.0], color=col, lw=1.5)
        ax.plot([x, x - 1.2], [y - 0.8, y - 2.6], color=col, lw=1.5)
        ax.plot([x, x + 1.2], [y - 0.8, y - 2.6], color=col, lw=1.5)
        ax.text(x, y - 4.4, label, ha="center", va="center", fontsize=9.2, fontweight="bold", color=col)

    actor(8.5, 35, "Technician", "#047857")
    actor(8.5, 13, "Supervisor / QA", "#7C2D12")
    actor(91.5, 24, "Workspace Admin", "#1D4ED8")

    def usecase(cx, cy, label, fc, ec, dashed=False):
        ls = "--" if dashed else "-"
        ov = mpatches.Ellipse((cx, cy), 25.0, 5.8, facecolor=fc, edgecolor=ec, lw=1.35, linestyle=ls, zorder=3)
        ax.add_patch(ov)
        ax.text(cx, cy, label, ha="center", va="center", fontsize=8.2, fontweight="bold", color="#0F172A", zorder=4)
        return (cx - 12.5, cy), (cx + 12.5, cy)

    ucs = [
        (35.5, 40.5, "UC-01 Authenticate & RBAC\n(/login, JWT + Argon2)", "#EFF6FF", "#1D4ED8", False),
        (35.5, 33.2, "UC-03/04 Assets & 3D Graph\n(/app/assets, /app/graph)", "#ECFDF5", "#047857", False),
        (35.5, 25.9, "UC-05 Evidence Search & Eval\n(/app/search, /app/evaluation)", "#ECFDF5", "#047857", False),
        (35.5, 18.6, "UC-06 Multi-Turn Investigation\n(EIG, Grounding, PDF)", "#EFF6FF", "#1D4ED8", False),
        (35.5, 10.8, "UC-10 Technician Academy\n[Deferred FYP-II]", "#F1F5F9", "#64748B", True),
        (64.5, 40.5, "UC-12 Workspace & Team Admin\n(/app/team Invites & Roles)", "#EFF6FF", "#1D4ED8", False),
        (64.5, 32.8, "UC-02 Register Aircraft Assets\n(/api/maintenance/assets)", "#FFF7ED", "#C2410C", False),
        (64.5, 25.1, "UC-07/09 Intake & CSV Upload\n(/app/maintenance-ingest)", "#FFF7ED", "#C2410C", False),
        (64.5, 17.4, "UC-08 Conflict Review Queue\n(/app/integrity/review, 422 Note)", "#FFF7ED", "#C2410C", False),
        (64.5, 9.7, "UC-11 Descriptive Fleet Insights\n(/app/integrity/insights)", "#FFF7ED", "#C2410C", False),
    ]
    anchors = []
    for cx, cy, lbl, fc, ec, d in ucs:
        anchors.append(usecase(cx, cy, lbl, fc, ec, d))

    for idx in [0, 1, 2, 3, 4]:
        ax.plot([11.8, anchors[idx][0][0]], [35, anchors[idx][0][1]], color="#047857", lw=1.1, alpha=0.75)
    for idx in [0, 7, 8, 9]:
        ax.plot([11.8, anchors[idx][0][0]], [13, anchors[idx][0][1]], color="#C2410C", lw=1.1, alpha=0.75)
    for idx in [5, 6, 7, 8]:
        ax.plot([88.2, anchors[idx][1][0]], [24, anchors[idx][1][1]], color="#1D4ED8", lw=1.1, alpha=0.75)

    ax.text(50, 1.1, "Solid ovals: Delivered FYP-I Final (Full or Slice)   |   Dashed oval: Deferred to FYP-II (M07)",
            ha="center", va="center", fontsize=8.3, style="italic", color="#475569")

    fig.tight_layout(pad=0.3)
    fig.savefig(out, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def build_deployment_diagram_fig() -> Path:
    out = ASSETS_DIR / "fig_deployment_diagram.png"
    fig, ax = plt.subplots(figsize=(10.5, 4.7), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 46)
    ax.axis("off")

    ax.text(50, 43.8, "Halite Production Staging, Demo Hardware & CI/CD Deployment Topology",
            ha="center", va="center", fontsize=11.4, fontweight="bold", color="#0F172A")

    def node(x, y, w, h, title, body, fc, ec):
        box = mpatches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=0.9",
                                      facecolor=fc, edgecolor=ec, lw=1.5)
        ax.add_patch(box)
        ax.text(x + w / 2, y + h - 2.4, title, ha="center", va="center", fontsize=8.8, fontweight="bold", color=ec)
        ax.plot([x + 0.8, x + w - 0.8], [y + h - 4.5, y + h - 4.5], color=ec, lw=0.7, alpha=0.5)
        ax.text(x + w / 2, y + (h - 4.5) / 2, body, ha="center", va="center", fontsize=8.1, color="#1E293B")

    node(1.5, 22.5, 18.5, 17.0, "<<client>>\nUser Browser", "Desktop & Mobile SPA\nhalite-mu.vercel.app\nJWT Bearer Session", "#F8FAFC", "#334155")
    node(23.5, 22.5, 21.5, 17.0, "<<CDN / Edge>>\nVercel Frontend", "React 19 + Vite Bundle\n(~954 KB Lazy Split)\nHTTPS Edge Delivery", "#EFF6FF", "#1D4ED8")
    node(48.5, 17.5, 25.5, 23.0, "<<Staging VM>>\ndev1.corp.curatech.pk", "Reverse Proxy -> FastAPI :8000\nPython 3.11 + FastEmbed ONNX\nOllama phi4-mini 3.8B (CPU VM)\n/api/health + Docker Compose", "#FFF7ED", "#C2410C")
    node(77.5, 28.5, 21.0, 12.0, "<<Managed Graph>>\nNeo4j Aura Cloud", "2,079 ServiceRecords\n118 Assets | 300 Parts\nSUPERSEDES Edges", "#ECFDF5", "#047857")
    node(77.5, 14.0, 21.0, 12.2, "<<Relational Store>>\nPostgreSQL 16", "Users, RBAC, Audit Log\nReview Decisions, Models\nInvestigation Snapshots", "#EEF2FF", "#4338CA")
    node(1.5, 2.0, 43.5, 11.4, "<<GitHub Actions CI/CD>> github.com/umaritics/halite",
         "Ruff + 1,043 Pytest (81.72% cov >= 80%) + 359 Vitest\nDocker/Playwright Smoke + Vercel & dev1 Auto-Deploy", "#F1F5F9", "#475569")
    node(48.5, 2.0, 50.0, 10.4, "<<Local Demo Accelerator (WP-S10)>>\nApple Silicon M4 (16 GiB RAM)",
         "Ollama 0.31.1: qwen2.5:7b-instruct (16.30s prose)\n& mistral:7b-instruct (24.92s prose, 60/60 ok)", "#FDF4FF", "#86198F")

    def link(x1, y1, x2, y2, lbl="", lx=None, ly=None):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="<->", color="#334155", lw=1.4, mutation_scale=10))
        if lbl:
            ax.text(lx or (x1 + x2) / 2, ly or (y1 + y2) / 2 + 1.1, lbl,
                    ha="center", va="center", fontsize=7.3, fontweight="bold", color="#334155",
                    bbox=dict(boxstyle="round,pad=0.1", facecolor="white", edgecolor="none"))

    link(20.2, 31.0, 23.3, 31.0, "HTTPS", 21.75, 32.9)
    link(45.2, 31.0, 48.3, 31.0, "REST", 46.75, 32.9)
    link(74.2, 34.5, 77.3, 34.5, "Bolt", 75.75, 36.3)
    link(74.2, 22.5, 77.3, 20.3, "SQL", 75.75, 22.9)
    ax.annotate("", xy=(58.0, 17.3), xytext=(45.2, 12.0),
                arrowprops=dict(arrowstyle="-|>", color="#475569", lw=1.4, linestyle="--", mutation_scale=10))
    ax.text(50.2, 15.1, "Auto-Deploy", ha="center", va="center", fontsize=7.2, color="#475569",
            bbox=dict(boxstyle="round,pad=0.1", facecolor="white", edgecolor="none"))

    fig.tight_layout(pad=0.3)
    fig.savefig(out, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def build_domain_class_diagram_fig() -> Path:
    out = ASSETS_DIR / "fig_domain_class_diagram.png"
    fig, ax = plt.subplots(figsize=(10.5, 5.6), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 56)
    ax.axis("off")

    ax.text(50, 53.6, "Halite Domain Class Model & Vertical Service Interfaces (UML Structure Design)",
            ha="center", va="center", fontsize=11.0, fontweight="bold", color="#0F172A")

    def cls_box(x, y, w, h, name, attrs, methods, hdr_fc, body_fc):
        rect = mpatches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2,rounding_size=0.7",
                                       facecolor=body_fc, edgecolor=hdr_fc, lw=1.4, zorder=2)
        ax.add_patch(rect)
        hdr = mpatches.FancyBboxPatch((x, y + h - 3.5), w, 3.5, boxstyle="round,pad=0.2,rounding_size=0.7",
                                      facecolor=hdr_fc, edgecolor=hdr_fc, lw=1.0, zorder=3)
        ax.add_patch(hdr)
        ax.text(x + w / 2, y + h - 1.75, name, ha="center", va="center",
                fontsize=8.3, fontweight="bold", color="white", zorder=4)
        ay = y + h - 4.4
        for a in attrs:
            ax.text(x + 0.9, ay, a, ha="left", va="top", fontsize=7.2, color="#1E293B", zorder=4)
            ay -= 2.15
        sep_y = ay + 0.35
        ax.plot([x + 0.5, x + w - 0.5], [sep_y, sep_y], color=hdr_fc, lw=0.7, alpha=0.5, zorder=3)
        my = sep_y - 0.85
        for m in methods:
            ax.text(x + 0.9, my, m, ha="left", va="top", fontsize=7.0, style="italic", color="#334155", zorder=4)
            my -= 2.05

    cls_box(1.5, 30.0, 26.0, 20.5, "Asset (Neo4j Hub)", [
        "+ tail_number: str",
        "+ make: str",
        "+ model: str",
        "+ total_records: int",
    ], [
        "+ get_history_chronological()",
        "+ register_asset(role>=sup)",
    ], "#047857", "#ECFDF5")

    cls_box(35.5, 29.5, 29.0, 21.0, "ServiceRecord (Neo4j)", [
        "+ record_id: str",
        "+ submitted_ts: datetime",
        "+ difficulty_date: date",
        "+ part_name: str",
        "+ narrative: text",
        "+ status: active | superseded",
    ], [
        "+ split_symptom_and_finding()",
        "+ precedes() / supersedes()",
    ], "#047857", "#ECFDF5")

    cls_box(72.5, 30.0, 26.0, 20.5, "ReviewDecision (PG)", [
        "+ decision_id: uuid",
        "+ target_id / prior_id: str",
        "+ action: accept | reject",
        "+ rationale: str (req reject)",
        "+ policy_prob: float",
    ], [
        "+ route_by_alpha(0.03)",
        "+ apply_atomic_graph_edge()",
    ], "#C2410C", "#FFF7ED")

    cls_box(1.5, 6.5, 26.0, 18.5, "UserAccount & Org (PG)", [
        "+ user_id / org_id: uuid",
        "+ role: tech | sup | admin",
        "+ argon2_hash: str",
    ], [
        "+ issue_jwt() / revoke_family()",
        "+ check_org_scope()",
    ], "#334155", "#F8FAFC")

    cls_box(35.5, 6.5, 29.0, 18.5, "DiagnosticSession (PG)", [
        "+ session_id: uuid",
        "+ org_id / owner_id: uuid",
        "+ status: open | closed",
    ], [
        "+ start_or_turn() [atomic]",
        "+ export_a4_pdf()",
    ], "#1D4ED8", "#EFF6FF")

    cls_box(72.5, 6.5, 26.0, 18.5, "SessionSnapshot (PG)", [
        "+ turn_index: int",
        "+ beliefs_softmax: float[]",
        "+ entropy_bits: float",
        "+ evidence_ids / spans",
    ], [
        "+ select_eig_question(g>=0.5)",
        "+ check_graph_citations()",
    ], "#1D4ED8", "#EFF6FF")

    def rel(x1, y1, x2, y2, mult1, mult2, lbl=""):
        ax.plot([x1, x2], [y1, y2], color="#475569", lw=1.3, zorder=1)
        mx = (x1 + x2) / 2
        if lbl:
            ax.text(mx, y1 + 1.35, lbl, ha="center", va="center", fontsize=7.0, fontweight="bold",
                    color="#0F172A", bbox=dict(boxstyle="round,pad=0.1", facecolor="white", edgecolor="none"))
        ax.text(x1 + 1.1, y1 - 1.3, mult1, ha="center", va="center", fontsize=6.9, color="#334155")
        ax.text(x2 - 1.3, y2 - 1.3, mult2, ha="center", va="center", fontsize=6.9, color="#334155")

    rel(27.7, 39.5, 35.3, 39.5, "1", "1..*", "ABOUT")
    rel(64.7, 39.5, 72.3, 39.5, "1", "0..*", "AUDITS")
    rel(27.7, 15.5, 35.3, 15.5, "1", "0..*", "OWNS")
    rel(64.7, 15.5, 72.3, 15.5, "1", "1..*", "SAVES")
    ax.annotate("", xy=(50.0, 29.3), xytext=(50.0, 25.2),
                arrowprops=dict(arrowstyle="-|>", color="#475569", lw=1.2, mutation_scale=10))
    ax.text(51.2, 27.2, "cites active IDs", ha="left", va="center", fontsize=7.0, color="#475569",
            bbox=dict(boxstyle="round,pad=0.08", facecolor="white", edgecolor="none"))

    ftr = mpatches.FancyBboxPatch((1.5, 0.8), 97.0, 4.0, boxstyle="round,pad=0.15,rounding_size=0.6",
                                  facecolor="#F1F5F9", edgecolor="#64748B", lw=0.9)
    ax.add_patch(ftr)
    ax.text(50, 2.8, "Ports: V1 RetrievalService (BM25+bge-small RRF)  |  V2 IntegrityPolicy (Rule R1+M2+L2)  |  V3 InvestigationEngine (Softmax+Other, EIG, Grounding)",
            ha="center", va="center", fontsize=6.5, fontweight="bold", color="#0F172A")

    fig.tight_layout(pad=0.3)
    fig.savefig(out, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def build_ui_screenshots_figs() -> tuple[Path, Path]:
    from PIL import ImageDraw, ImageFont

    # 1. Combined 2-panel Graph + Integrity Review figure
    out_gr = ASSETS_DIR / "fig_ui_graph_review.png"
    p_graph = REPO_ROOT / "docs/mid1/screenshots/18_graph_800NN_amber_corrections.jpg"
    p_rev = REPO_ROOT / "docs/mid1/screenshots/16_review_queue_800NN.jpg"
    im_g = Image.open(p_graph).convert("RGB")
    im_r = Image.open(p_rev).convert("RGB")
    target_w = 820
    im_g = im_g.resize((target_w, int(target_w * im_g.height / im_g.width)), Image.Resampling.LANCZOS)
    im_r = im_r.resize((target_w, int(target_w * im_r.height / im_r.width)), Image.Resampling.LANCZOS)
    panel_h = max(im_g.height, im_r.height)
    pad = 26
    hdr_h = 44
    canvas = Image.new("RGB", (target_w * 2 + pad * 3, panel_h + hdr_h + pad * 2), "white")
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    draw.text((pad, 14), "(a) 3D Knowledge Graph — Tail 800NN & SUPERSEDES Edges", fill="#1B365D", font=font)
    draw.text((pad * 2 + target_w, 14), "(b) Record Integrity Review Queue — Rationale-Enforced Action", fill="#1B365D", font=font)
    canvas.paste(im_g, (pad, hdr_h + 6))
    draw.rectangle([pad - 2, hdr_h + 4, pad + target_w + 2, hdr_h + 6 + im_g.height + 2], outline="#94A3B8", width=2)
    canvas.paste(im_r, (pad * 2 + target_w, hdr_h + 6))
    draw.rectangle([pad * 2 + target_w - 2, hdr_h + 4, pad * 2 + target_w * 2 + 2, hdr_h + 6 + im_r.height + 2], outline="#94A3B8", width=2)
    canvas.save(out_gr, dpi=(300, 300))

    # 2. Framed Investigation Workspace UI figure
    out_inv = ASSETS_DIR / "fig_ui_investigation.png"
    p_inv = REPO_ROOT / "docs/work/usman/evidence/phase3-workspace-light.png"
    im_i = Image.open(p_inv).convert("RGB")
    tw = 1320
    im_i = im_i.resize((tw, int(tw * im_i.height / im_i.width)), Image.Resampling.LANCZOS)
    c2 = Image.new("RGB", (tw + 24, im_i.height + 24), "white")
    d2 = ImageDraw.Draw(c2)
    c2.paste(im_i, (12, 12))
    d2.rectangle([10, 10, tw + 14, im_i.height + 14], outline="#64748B", width=3)
    c2.save(out_inv, dpi=(300, 300))
    return out_gr, out_inv


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    sig = prepare_supervisor_signature()
    print("Signature ready:", sig)

    for svg_rel, prefix in [
        ("docs/work/shahmeer/figures/systems_2025.svg", "fig_v2_systems_2025"),
        ("docs/work/shahmeer/figures/reliability_2025.svg", "fig_v2_reliability_2025"),
        ("docs/work/shahmeer/figures/risk_coverage_2025.svg", "fig_v2_risk_coverage_2025"),
    ]:
        outs = rasterize_vector(REPO_ROOT / svg_rel, prefix, dpi=300)
        print("Rasterized:", [o.name for o in outs])

    outs = rasterize_vector(REPO_ROOT / "docs/fyp1-final/figures/frozen-2025-results.pdf", "fig_v3_frozen_2025", dpi=300)
    # Crop bottom "Saved results SHA-256 ... 1/3, 2/3, 3/3" footer (below y=0.905)
    for out in outs:
        with Image.open(out) as im:
            im.crop((0, 0, im.width, int(im.height * 0.905))).save(out)
    print("Rasterized & footer-cropped:", [o.name for o in outs])

    print("Generated:", build_system_architecture_fig().name)
    print("Generated:", build_data_schema_fig().name)
    print("Generated:", build_investigation_sequence_fig().name)
    print("Generated:", build_v1_suite_b_fig().name)
    print("Generated:", build_cicd_pipeline_fig().name)
    print("Generated:", build_use_case_diagram_fig().name)
    print("Generated:", build_deployment_diagram_fig().name)
    print("Generated:", build_domain_class_diagram_fig().name)
    gr_path, inv_path = build_ui_screenshots_figs()
    print("Generated UI screenshots:", gr_path.name, inv_path.name)


if __name__ == "__main__":
    main()
