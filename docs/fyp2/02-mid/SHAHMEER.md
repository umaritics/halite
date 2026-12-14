# FYP-II Mid: Shahmeer Atif (agreement and learning, governance, intake, UI quality, poster)

| Version | Date | Author | Status |
| --- | --- | --- | --- |
| 1.0 | 14 Dec 2026 | Team Halite (drafted with agent assistance) | Proposed |

Read `docs/fyp2/README.md`'s file list and `01-early/SHAHMEER.md` first. This stage closes the remaining integrity
research commitment (human agreement), makes Halite governable by an airline's quality and IT staff, finishes intake,
and brings every page to the standard a job-fair visitor will judge.

| ID | Package | Tier | When |
| --- | --- | --- | --- |
| `SH-M1` | Reviewer agreement study and the supervisor-learning loop | Must (study), Should (loop) | Weeks 5 to 6 |
| `SH-M2` | Governance pages (M09): audit log, organisation settings, data export | Must | Weeks 6 to 7 |
| `SH-M3` | PDF and DOCX intake with an extraction evaluation (FR-09, FR-10) | Must | Weeks 5 to 6 |
| `SH-M4` | UI quality sweep across every page | Must | Week 7 |
| `SH-M5` | Supervisor morning brief | Should | Week 7, only if the Must tier is merged |

---

## SH-M1 Reviewer agreement study and the supervisor-learning loop

**Spec.**
1. **Study (Must):** run the 60-item reviewer agreement study in `HUMAN_STUDIES.md` section 5.1 with Umar as the
   blind second rater. Report Cohen's kappa with a bootstrap interval, the confusion table, and a reading of every
   disagreement. The adjudicated labels become the first human ground truth for unannounced corrections.
2. **Learning loop (Should):** refit the integrity calibrator with human review decisions and announced citations,
   never with the engine's own automatic decisions (that would let it learn its own mistakes). Evaluate the refit on a
   held-out slice of human labels, and show on the integrity dashboard how the calibration curve and the queue
   forecast change. Simulations of refit schedules run on the VM (`J11`).

**Tests.** The sampling script is deterministic with its seed; kappa on known tables; the refit excludes automatic
decisions (a test fails if one is included); the dashboard reads only committed or live values.

**Satisfied when.**
- [ ] Kappa, interval, confusion table and the disagreement reading committed; the labels are Shahmeer's and Umar's.
- [ ] The integrity dashboard shows the agreement result.
- [ ] If the loop is built: before and after calibration on held-out human labels, with the feedback-loop guard tested.

**Evidence.** `docs/work/shahmeer/fyp2/AGREEMENT.md`, results files, dashboard screenshot. **Compute.** Laptop; refit
simulations on the VM. **Stop and ask.** The sample strata; any change to what staging decides after a refit.

## SH-M2 Governance pages (M09): audit log, organisation settings, data export

**Spec.** Give an airline's quality and IT staff what they would ask for first.
1. **Audit log viewer:** filter `audit_events` by actor, action, record and date; export CSV; admins of the
   organisation only (platform admins across organisations, with each view itself audited).
2. **Organisation settings:** name, display preferences, the analytics windows (`SH-E5`), member roles per
   organisation.
3. **Data export:** an admin exports their organisation's records, links and review decisions as CSV, scoped by the
   tenancy layer, with a manifest of counts.

**Tests.** Filters and pagination; export contents equal the scoped query; role checks; the isolation suite covers the
new routes automatically; frontend states.

**Satisfied when.**
- [ ] The three pages live on staging; exports open in a spreadsheet with headers and the manifest.
- [ ] Isolation suite green over the new routes; non-admins refused.
- [ ] M09 features in the proposal (5.10.1) mapped to what exists, in the report's traceability table.

**Evidence.** Screenshots, exported samples (from public demo data), tests. **Compute.** Laptop.
**Stop and ask.** Which fields an export includes.

## SH-M3 PDF and DOCX intake with an extraction evaluation (FR-09, FR-10)

**Spec.** Accept typed PDF and DOCX reports in the intake flow, extract text, propose fields (tail, report ID, date,
symptom, part, location, system code, finding, action) with a status per field (found, ambiguous, missing), keep the
original text unchanged (FR-11), require confirmation before writing, and run the correction check at once.
Evaluate extraction on 50 hand-labelled reports (built from public FAA text rendered into PDF and DOCX, and any
real-format samples the team can lawfully use): field-level precision and recall, rule-based against model-assisted.
Scanned and photographed documents (OCR) are either measured the same way or stated plainly as unsupported.

**Tests.** Parsing of real-shaped files including malformed and oversized ones; content-type checks by content, not by
extension; a prompt-injection line inside a document is treated as data; per-field statuses; confirm-before-write.

**Satisfied when.**
- [ ] FR-09 and FR-10 Met, with the extraction table (precision and recall per field) committed.
- [ ] Uploads are size-limited and type-checked; the security suite includes the injection case.
- [ ] Frontend definition of done met.

**Evidence.** Results file, tests, screenshots. **Compute.** Model-assisted extraction runs on the VM (`J10`).
**Stop and ask.** The `pypdf` and `python-docx` dependencies (Usman approves); the labelled set is Shahmeer's.

## SH-M4 UI quality sweep across every page

**Spec.** Before the panel and the job fair, every page meets `FRONTEND_STANDARDS.md`. Make sure every page is on
design system v2 (owners migrate their pages; Shahmeer reviews), run the visual baseline across all pages at four
widths in both themes and at 1280 x 720, run axe on every page, walk every page by keyboard, check hangar mode on the
investigation, asset history and Academy pages on a real tablet, and check that every chart caption, label and notice
follows the standard. Open a defect for every failure, assigned to the page owner.

**Tests.** Visual baseline updated and committed; axe results recorded per page.

**Satisfied when.**
- [ ] Every page migrated; screenshot set committed under `docs/fyp2/02-mid/ui/`.
- [ ] Zero serious or critical axe violations on any page.
- [ ] Every UI defect from the sweep fixed or carried with a disposition in the system test report.
- [ ] Poster v2 (`TM-M5`) uses screenshots from this set.

**Evidence.** Screenshot set, axe results, defect list. **Compute.** M4 and a tablet.
**Stop and ask.** Any page that cannot meet the standard before the freeze.

## SH-M5 Supervisor morning brief (Should)

**Spec.** One page a maintenance-control supervisor opens at the start of a shift: new corrections since their last
visit, the review queue by priority, open fault cases waiting for a follow-up report, chronic repeats from the
reliability view, and investigations closed overnight; printable. Built only from existing endpoints.

**Tests.** "Since last visit" logic around midnight and time zones; each panel's states; print layout.

**Satisfied when.**
- [ ] Live on staging for a supervisor; every panel links to its source page.

**Evidence.** Screenshots, tests. **Compute.** Laptop. **Stop and ask.** None beyond the standards.
