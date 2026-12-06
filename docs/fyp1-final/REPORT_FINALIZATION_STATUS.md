# Halite FYP-1 Final Report — Cross-Agent Finalization & Handoff Status (F26-131)

**Purpose:** Shared source of truth for **Muhammad Usman Al Haq**, **Muhammad Umar**, **Shahmeer Atif**, and all three teammates' coding agents tracking what is finalized in `FYP1-FinalReport-F26-131-Halite.pdf` versus the narrow remaining pre-defense / FYP-II items.  
**Canonical Report Deliverable:** `docs/fyp1-final/FYP1-FinalReport-F26-131-Halite.pdf`  
**Build Command (from repo root — Official FAST-NUCES LaTeX Source):**
```powershell
tectonic -X compile docs/fyp1-final/latex/main.tex
Copy-Item docs/fyp1-final/latex/main.pdf docs/fyp1-final/FYP1-FinalReport-F26-131-Halite.pdf -Force
```
*(Or compile `docs/fyp1-final/latex/main.tex` with `xelatex` + `bibtex` or Overleaf; all 16 figures and 4 cleaned navy signatures are shared directly from `docs/fyp1-final/report/assets/` alongside the official FAST seal `docs/fyp1-final/latex/ThesisFigs/FASTLogo.jpg`.)*

**Strict Rule Across All 3 Agents:** *Do NOT introduce `TODO`, `TBD`, `INSERT`, `XXX`, or placeholder text into `docs/fyp1-final/latex/`.* Only insert verified artifact-backed numbers, then recompile and visually inspect.

---

## 1. What Is Finalized Inside `FYP1-FinalReport-F26-131-Halite.pdf` (Official FAST LaTeX, Synced to `e02fb26`)

- **Official FAST-NUCES LaTeX Template + Exact Handbook 2026 Margins & Typography:** **69 A4 pages** (`1` cover with official `FASTLogo.jpg` seal + Roman frontmatter `i–xiii` + Arabic body `1–55` across 10 template chapters, BibTeX IEEEtran References, and Appendices A–C), exact FAST Handbook p. 22 margins (**Top `1.5"`**, **Bottom `1.0"`**, **Left `2.0"`**, **Right `1.0"`**), native **Times New Roman `11 pt`** (`1.5x` line spacing, `6 pt` paragraph spacing), **Title `26 pt` / Subtitle `20 pt` bold**, **Arial `16/14/13` headings**, embedded **Consolas** monospace code, Arabic top-right body pagination suppressed on chapter first pages, odd-page Report Title / even-page Chapter Title headers, `17` figures (incl. vector TikZ M05 state machine), `24` tables, UN SDG 9 alignment, `0` undefined refs/citations, `0` overfull hboxes `> 1.6 pt`, `0` sparse trailing pages, `0` placeholders.
- **Title Page & Signed Declarations:** Project ID `F26-131`, all 3 students + supervisor (`Syed Muhammad Saad Salman`), **all 4 cleaned, ballpoint-navy color-matched signatures** (`sig_shahmeer.png`, `sig_umar.png`, `sig_usman.png`, `supervisor_signature.png`) embedded cleanly on Students' Submission, Anti-Plagiarism Declaration, Appendix A (Form 10), and Appendix B (Form 13).
- **All Three Verticals Fully Integrated (Including Dec 6 Releases):**
  - **V1 (Umar):** Suite B 2024/2025 (`B0–B6`, `B5` RRF `20.6%` Top-1 / `40.4%` Top-5, `p95=276.17 ms`), RQ3 demotion, **finalized `3de7be2` 30-case error breakdown table** (`56.7%` symptom→root-cause shift, `20.0%` taxonomy, `10.0%` blank, `10.0%` near-miss, `3.3%` early-year) and **100-narrative abbreviation decision** (`ABBREVIATIONS` empty in FYP-I; curated FYP-II ablation list).
  - **V2 (Shahmeer):** Citation-masked `M2` 2025 held-out results (`Rule 96.6% P / 91.7% R` vs `phi4-mini 62.9% P / 80.9% R`), L2 calibration (`ECE 4.6% / Brier 0.032`), Rule-vs-Policy head-to-head table, **Dec 6 live staging Aura re-triage dry-run table** (`docs/work/umar/retriage_staging_20261206.txt`: `needs_review` cut `446 → 84` [-81.2%], `explicit_links` `0 → 139`, `auto_accepted` `356 → 35`).
  - **V3 (Usman + Shahmeer M4 + Umar Backfill):** Frozen 2025 abstention & EIG results (`71.43%` Top-1 answered, `1.27%` vs `74.52%` misses, `+8.92 pp` EIG at budget 2), 150-pair blinded dual-AI grounding calibration ($\kappa=0.8610$, `88.24%` val accuracy), 600s staging `phi4-mini` 30-call reference (`64/66 = 96.97%` valid citations), **Apple M4 7B comparison (`PR #92`, `60/60` ok: `qwen2.5:7b` `16.30 s` vs `mistral:7b` `24.92 s`)**, and **Dec 6 live staging Aura `WP-S5` coded-field backfill** (`docs/mid1/logs/wp_s5_coded_fields_backfill_receipt.json`: `2,079/2,079` matched, `8,316` fields applied, `0` conflicts, proven idempotent).
- **Complete Form 5 Engineering Artefacts:** Seoul Accord 9-item CCP mapping, Use Case diagram, Architecture diagram, Dual-Store Schema diagram, Domain Class diagram, Investigation Sequence diagram, Deployment diagram, CI/CD diagram (`323` non-merge commits @ `e02fb26`: Usman `155`, Shahmeer `114`, Umar `54`; `1,043` pytest at `81.72%` coverage + `359` Vitest), API surface table, `TC-01`–`TC-10`, `BUG-01`–`BUG-05`, live UI screenshots, 16 verified references, Form 10 (`OPEN-002` **Done**), Form 13, and updated `docs/DEMO_SCRIPT.md`.
- **Poster & Final Presentation Deck Complete:** Official poster (`docs/FYPPoster-F26-131-Halite.pdf`, rendered at `docs/fyp1-final/report/assets/fig_fyp_poster.png`) and **12-slide 16:9 FYP-1 Final Presentation (`docs/fyp1-final/FYP1-FinalPresentation-F26-131-Halite.pptx`)**, built reproducibly by `docs/fyp1-final/report/build_presentation.py`, covering all 6 GCR announcement items (Poster, Mid-I Feedback & Actions, Iteration Plan, Current Iteration V1–V3 & CI/CD, Forms 10 & 13, 3-Act Live Demo) plus Form 4 & Form 5 criteria and timed speaker notes (~6:30 min).

---

## 2. Only Remaining Items (Human Checkoffs, Slides & FYP-II Carry-Forwards)

| Owner | Item | Current Status | When Needed |
| --- | --- | --- | --- |
| **All 3 Students** | **Personal voice read-through & standalone AI chat checkoff** | All 4 signatures embedded; git-tracked agents, AI raters, Ollama models, Groq (retired), and FastEmbed declared in Form 13 | Quick check before university portal upload |
| **All 3 Students** | **15-Minute Team Rehearsal & Backup Demo Video** | `docs/fyp1-final/FYP1-FinalPresentation-F26-131-Halite.pptx` (12 slides, timed speaker notes) & `docs/DEMO_SCRIPT.md` ready; record a 3–4 min offline backup video per GCR notice | Prior to defense panel |
| **Muhammad Umar (V1)** | **`OPEN-001` — Multi-year VM `Suite A` (`2,000` ATA queries)** | `backend/evaluation/suite_a.py` implemented; tracked as FYP-II carry-forward in Form 10 | FYP-II Mid (or optional pre-defense bonus) |
| **Shahmeer & Usman** | **`OPEN-003` — Human spot-checks on V2/V3 AI-rater audit samples** | Disclosed transparently as secondary/experimental (`SESSION_GROUNDING_FILE=""`; `INTEGRITY_POLICY="handweighted"` default) | FYP-II Weeks 1–3 |
| **Shahmeer Atif** | **Close historical Oct 2026 Mid-1 PRs `#14` and `#18`** | Pre-vertical-ownership Mid-1 PRs superseded by `main` | Optional repo housekeeping |
