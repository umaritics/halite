# Halite FYP-1 Final Report — Cross-Agent Finalization & Handoff Status (F26-131)

**Purpose:** Shared source of truth for **Muhammad Usman Al Haq**, **Muhammad Umar**, **Shahmeer Atif**, and all three teammates' coding agents so everyone always knows what is already inside the unified report versus what remains open from each owner.  
**Canonical Report Deliverable:** `docs/fyp1-final/FYP1-FinalReport-F26-131-Halite.pdf`  
**Build Commands (from repo root, requires Python + Pillow + Matplotlib + PyMuPDF + ReportLab):**
```powershell
python docs/fyp1-final/report/prepare_assets.py
python docs/fyp1-final/report/build_final_report.py
```
**Strict Rule Across All 3 Agents:** *Do NOT add `TODO`, `TBD`, `INSERT`, `XXX`, or placeholder text into the PDF generator.* Only insert verified facts/numbers after checking the artifact, then recompile `FYP1-FinalReport-F26-131-Halite.pdf` and verify visually.

---

## 1. What Is Already Finalized Inside `FYP1-FinalReport-F26-131-Halite.pdf`

- **Exact FAST-NUCES 2026 Handbook Format:** A4 page size, `2.0"` left / `1.0"` right / `1.5"` top / `1.0"` bottom margins, Times New Roman `11 pt` (`1.5x` line spacing), Arial `16/14/13` headings, Roman frontmatter (`i, ii...`), Arabic chapter pagination top-right (suppressed on each chapter's first page), odd/even running headers, converged TOC / List of Figures / List of Tables.
- **Title Page & Declarations:** Project ID `F26-131`, all three students + roll numbers (`Shahmeer Atif 23I-0711`, `Muhammad Umar 23I-0782`, `Muhammad Usman Al Haq 23I-0585`), faculty supervisor (`Syed Muhammad Saad Salman`), **supervisor signature cleanly embedded** on the Anti-Plagiarism Declaration, Appendix A (Form 10), and Appendix B (Form 13).
- **Complete Unified Chapters (1–9) & References:** Updated Objectives (13/13) and Modules (`M01–M09`, ≥75% scope met), full `FR-01`–`FR-35` and `NFR-01`–`NFR-10` traceability matrix, Vertical Architecture diagram, Neo4j Aura & PostgreSQL schemas, reproducible environment flags, CI/CD & per-author git commit audit (`Usman 152, Shahmeer 106, Umar 52`), all file-backed V1/V2/V3 2024 & held-out 2025 benchmark tables and figures, FYP-II roadmap, Risks & Threats to Validity, and User Manual.
- **Official Appendices:** Exact 8-column Form 10 (`PANEL_ACTION_REGISTER.md`) and exact 5-column unified Form 13 (`FORM13_TOOL_GENAI_DISCLOSURE.md`), both signed by the supervisor.
- **Updated Demo Runbook:** `docs/DEMO_SCRIPT.md` rewritten for live Three-Act FYP-1 Final defense against staging `94c204e`.
- **Poster Confirmation:** Per FAST-NUCES Handbook (pp. 7, 11, 13, 17, 39), the FYP Poster (`22.5" × 34.5"` Portrait) is evaluated separately under **Form 4 (10 pts)** and is **not** required inside the Final Report PDF.

---

## 2. Open Items Not Yet Provided / Still Remaining (By Owner & Agent)

| Owner | Open Item | Current State in Repo / Report | Action Needed Before Final Submission |
| --- | --- | --- | --- |
| **All 3 Students** | Physical / digital **student signatures** (`Shahmeer Atif`, `Muhammad Umar`, `Muhammad Usman Al Haq`) | Clean formal ink signature lines (`_________`) rendered on Students' Submission, Anti-Plagiarism Declaration, and Appendix B (Form 13) — never fabricated | Each teammate either signs the exported PDF/printed sheets personally or supplies a clean cropped signature PNG for `build_final_report.py` |
| **All 3 Students** | **Standalone AI chat disclosure** & personal prose review | Form 13 (`FORM13_TOOL_GENAI_DISCLOSURE.md`) declares git-tracked coding agents, AI raters, FastEmbed, and `phi4-mini` | Each student checks off any external chat/UI prompts used personally and reviews their vertical chapter wording |
| **All 3 Students** | **Form 4 Presentation Slides** & 15-min Team Rehearsal | User confirmed slides are handled separately from this report pass; updated `docs/DEMO_SCRIPT.md` is ready | Team assembles Form 4 slide deck + rehearses 3-Act walkthrough & Sample Question Bank (Handbook p. 46) |
| **Muhammad Umar (V1)** | **Staging VM Aura coded-field backfill (`WP-S5`)** | Ready-to-run runbook & verify script in `docs/work/usman/STAGING_BACKFILL_RUNBOOK.md`; not yet executed against VM SSH | Umar's agent/VM run executes `backfill_coded_fields.py` & verifies staging Aura counts |
| **Muhammad Umar (V1)** | **Multi-year VM `Suite A` (`2,000` ATA queries)** | `backend/evaluation/suite_a.py` implemented; full 2023–2025 corpus lives on staging VM | Run `evaluation.suite_a` on VM, commit result JSON under `docs/mid1/logs/`, add exact Suite A table to Chapter 6.2 of `build_final_report.py`, recompile PDF *(currently honestly scoped to FYP-II)* |
| **Muhammad Umar (V1)** | **V1 Personal Verification & Legacy PR Cleanup** | 30 error-analysis notes & 100 narrative abbreviations (`docs/work/umar/`) are agent-classified drafts; Oct 2026 PRs `#14` and `#18` still open | Umar spot-checks error sheet against FAA text and closes stale PRs `#14`/`#18` |
| **Shahmeer Atif (V2)** | **Staging integrity re-triage dry-run** | `INTEGRITY_POLICY=calibrated` coded & off by default (`PR #84/#85`); `docs/work/shahmeer/RETRIAGE_FOR_UMAR.md` awaiting VM run | Run staging dry-run with Umar, then update Chapter 6.3 / Form 10 if enabled on staging |
| **Shahmeer Atif (V2)** | **V2 Human Spot-Checks** | `label_audit_2024_M2.json`/`2025` & 30 error notes are disclosed as Claude AI-rater / agent drafts | Shahmeer reviews sample against FAA texts and notes verification in Form 13 |
| **Shahmeer & Usman** | **Optional MacBook Air M4 7B–8B model speed comparison (`WP-S10`)** | 600s CPU staging `phi4-mini` reference (`run 47524371435`: 30/30 ok, `mean 206.16 s`) is complete and included; M4 hardware run is not yet recorded | If presenting on Shahmeer's M4, run `halite-model-comparison-v1.zip`, commit JSON artifact, and add hardware table to Chapter 6.4 *(not fabricated)* |
| **Muhammad Usman Al Haq (V3)** | **Ground-Truth Sample Review of 150-Pair Blinded Audit** | Blinded dual AI rater + adjudicator baseline (`kappa=0.8610`, `88.24%` val acc) committed as `status: "experimental"`, `SESSION_GROUNDING_FILE=""` | Usman reviews sample of `grounding_calibration_v1/rater_a_blinded.csv` before any runtime activation |

---

## 3. How Any Teammate's Agent Updates the Report Cleanly

1. Pull latest `main`.
2. Verify any new empirical result JSON is committed and covered by tests (never add unverified numbers).
3. Update the relevant chapter table/paragraph inside `docs/fyp1-final/report/build_final_report.py` and the corresponding row above in `REPORT_FINALIZATION_STATUS.md`.
4. Run:
   ```powershell
   python docs/fyp1-final/report/prepare_assets.py
   python docs/fyp1-final/report/build_final_report.py
   ```
5. Inspect rendered PDF pages, confirm zero placeholders, and open a PR to `main`.
