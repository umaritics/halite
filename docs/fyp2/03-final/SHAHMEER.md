# FYP-II Final: Shahmeer Atif (final integrity results, report v4.0, job-fair visuals, UI sign-off)

| Version | Date | Author | Status |
| --- | --- | --- | --- |
| 1.0 | 14 Dec 2026 | Team Halite (drafted with agent assistance) | Proposed |

Read `docs/fyp2/README.md`'s file list and the Mid file first. No new scope in this stage.

| ID | Package | Tier | When |
| --- | --- | --- | --- |
| `SH-F1` | Final integrity results and the V2 chapters | Must | Weeks 10 to 13 |
| `SH-F2` | Report v4.0 collation, design artefacts and Form 13 | Must | Weeks 12 to 17 |
| `SH-F3` | Job-fair visuals: poster print, handout, booth screens | Must | Weeks 10 to 12 |
| `SH-F4` | Final UI sign-off and accessibility statement | Must | Week 14 |

---

## SH-F1 Final integrity results and the V2 chapters

**Spec.** Freeze V2's final numbers through `UM-F1`: announced-correction linking, the masked benchmark with top-3 and
the location guard, calibration, the live operating point and queue on staging, reviewer agreement, and the learning
loop if built. Write the V2 chapters of report v4.0 (integrity design with rationale, protocol, results with
intervals, error analysis, tenancy design and its security evidence, reliability analytics with its descriptive
boundary) and the reflective account by hand.

**Satisfied when.**
- [ ] V2 tables frozen and reproduced; chapters merged; reflective account written by Shahmeer.
- [ ] The integrity dashboard and the report show the same numbers.

**Evidence.** Results files, chapters. **Compute.** VM through Umar for any rerun.

## SH-F2 Report v4.0 collation, design artefacts and Form 13

**Spec.** Collate report v4.0 on the FAST LaTeX template (`03-final/README.md` section 5). Redraw the architecture,
data (both stores, with tenancy), class, sequence (investigation, review, Academy) and use-case diagrams from the
running code, each with the reason for the design. Collate Form 13 from all three members. Get the supervisor's
signature and run the plagiarism check before submission.

**Tests.** The report compiles with zero undefined references and zero placeholder strings (a script checks for
`TODO`, `TBD`, `XXX`, `INSERT`); a member who did not write a chapter checks it against the running system.

**Satisfied when.**
- [ ] The PDF compiles from source and matches the delivered system; every diagram matches the code.
- [ ] Form 13 complete and signed by all three; the supervisor has signed the report.

**Evidence.** The PDF and its source. **Compute.** Laptop.

## SH-F3 Job-fair visuals: poster print, handout, booth screens

**Spec.** Print the approved poster (22.5 x 34.5 inch portrait). A one-page handout for airline visitors and recruiters:
the one-sentence story, three screens, the numbers with n and year, the sovereign deployment, the team and contacts,
the QR code if `UM-F3` is ready. A silent two-to-three-minute screen loop for the booth display, showing the
signature moments with captions. Screens and photos for the graduate directory.

**Satisfied when.**
- [ ] Poster printed; handout printed and as PDF; screen loop plays offline from the laptop.
- [ ] Every number on them matches the frozen results files.

**Evidence.** Files under `docs/fyp2/03-final/jobfair/`. **Compute.** Laptop.

## SH-F4 Final UI sign-off and accessibility statement

**Spec.** Repeat the `SH-M4` sweep on the final release, close every remaining UI defect or record it in the punch
list, and write a short accessibility statement for the report: the standard targeted, how it was checked, and known
gaps.

**Satisfied when.**
- [ ] Final screenshot set and axe results committed; zero serious or critical violations.
- [ ] Accessibility statement in the report.

**Evidence.** Screenshot set, axe results, statement. **Compute.** M4 and a tablet.
