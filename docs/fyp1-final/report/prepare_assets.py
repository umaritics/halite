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
    fig, ax = plt.subplots(figsize=(10.5, 4.4), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 44)
    ax.axis("off")

    ax.text(50, 41.8, "Halite Automated CI/CD Pipeline & Verified Contribution Evidence",
            ha="center", va="center", fontsize=10.8, fontweight="bold", color="#0F172A")

    def stage(x, y, w, h, title, items, fc, ec):
        r = mpatches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=1.0",
                                    facecolor=fc, edgecolor=ec, lw=1.4)
        ax.add_patch(r)
        ax.text(x + w / 2, y + h - 2.3, title, ha="center", va="center",
                fontsize=8.3, fontweight="bold", color=ec)
        ax.plot([x + 0.8, x + w - 0.8], [y + h - 4.3, y + h - 4.3], color=ec, lw=0.8, alpha=0.5)
        yy = y + h - 6.0
        for line in items:
            ax.text(x + 1.0, yy, line, ha="left", va="top", fontsize=7.2, color="#1E293B")
            yy -= 2.85

    stage(2, 13, 19, 25, "1. GitHub PR / Push", [
        "310 non-merge commits",
        "on main (SHA 94c204e):",
        "• Usman: 152 commits",
        "• Shahmeer: 106 commits",
        "• Umar: 52 commits",
        "Vertical ownership rules",
        "enforced per PR review.",
    ], "#F8FAFC", "#334155")

    stage(25.5, 13, 25, 25, "2. Parallel CI Gates", [
        "Backend (Python 3.11):",
        "• Ruff static lint check",
        "• Pytest across 9 modules:",
        "  81.72% cov (gate >=80%)",
        "Frontend (Node 20):",
        "• 359 Vitest specs pass",
        "• Production Vite bundle",
    ], "#EFF6FF", "#1D4ED8")

    stage(55, 13, 21, 25, "3. Full-Stack Smoke", [
        "Docker Compose Stack:",
        "• Live Neo4j + Postgres",
        "• verify_mid1_runtime.py",
        "• verify_sessions_runtime",
        "• Held-out replay lock",
        "Playwright Chromium E2E:",
        "• Research & Question UI",
    ], "#ECFDF5", "#047857")

    stage(80.5, 13, 17.5, 25, "4. Continuous Deploy", [
        "On merge to main:",
        "• deploy-staging.yml",
        "  updates dev1 VM",
        "• Vercel auto-builds SPA",
        "• verify-production-site",
        "  confirms /api/health",
        "  SHA + 2,079 records",
    ], "#FFF7ED", "#C2410C")

    for (x1, x2) in [(21.2, 25.3), (50.7, 54.8), (76.2, 80.3)]:
        ax.annotate("", xy=(x2, 25.5), xytext=(x1, 25.5),
                    arrowprops=dict(arrowstyle="-|>", color="#475569", lw=1.6, mutation_scale=12))

    # Bottom verification bar
    banner = mpatches.FancyBboxPatch((2, 2.2), 96, 7.2, boxstyle="round,pad=0.2,rounding_size=0.8",
                                     facecolor="#F1F5F9", edgecolor="#64748B", lw=1.0)
    ax.add_patch(banner)
    ax.text(50, 6.9, "Latest Main Run Verification (Commit 94c204e | CI Run 47530756362 | Deploy Run 47531100193 | Site Verify 47531335111)",
            ha="center", va="center", fontsize=8.0, fontweight="bold", color="#0F172A")
    ax.text(50, 4.1, "Live Staging /api/health: status=ok | graph_mode=neo4j | llm_mode=live (phi4-mini) | auth_db_mode=postgresql | maintenance_record_count=2079",
            ha="center", va="center", fontsize=7.5, color="#334155")

    fig.tight_layout(pad=0.3)
    fig.savefig(out, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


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
    print("Rasterized:", [o.name for o in outs])

    print("Generated:", build_system_architecture_fig().name)
    print("Generated:", build_v1_suite_b_fig().name)
    print("Generated:", build_cicd_pipeline_fig().name)


if __name__ == "__main__":
    main()
