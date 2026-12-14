# FYP-II Early: Shahmeer Atif (V2 Record Integrity, tenancy, analytics, design system)

| Version | Date | Author | Status |
| --- | --- | --- | --- |
| 1.0 | 14 Dec 2026 | Team Halite (drafted with agent assistance) | Proposed |

You are the coding agent for Shahmeer Atif. Shahmeer owns V2 Record Integrity (`backend/integrity/`, the conflict
engine, review, ingest and asset routes and pages), the application shell and design system, and in FYP-II tenancy
(M01), reliability analytics (M08), intake (M06) and governance pages (M09). Read the files listed in
`docs/fyp2/README.md` first, and `docs/fyp2/FRONTEND_STANDARDS.md` for any UI work. FYP-I background:
`docs/plan/AGENT_GUIDE_SHAHMEER.md`, `docs/work/shahmeer/HANDOFF.md`, `docs/work/shahmeer/RECORD_INTEGRITY_EVIDENCE.md`.

Starting facts (verify): rule R1 at 96.6% precision and 91.7% recall on masked 2025, `phi4-mini` at 62.9% and
80.9%; fitted confidence ECE 4.6% against 33.5%; staging dry-run review queue 446 to 84
(`docs/work/umar/retriage_staging_20261206.txt`); `INTEGRITY_POLICY=handweighted` on staging; only the top candidate
is classified. PostgreSQL has `organizations` and `users.organization_id`; the graph has no tenant field.

**Long jobs go to Umar's VM queue** through a job card (`docs/fyp2/COMPUTE_RUNBOOK.md`), not to the M4 overnight.

| ID | Package | Tier | When |
| --- | --- | --- | --- |
| `SH-E1` | Design system v2 | Must, first | Break |
| `SH-E2` | Tenancy: operator workspaces (FR-02, FR-04, NFR-05) | Must | Break to Week 2 |
| `SH-E3` | Calibrated policy live, and the V2 half of `OPEN-003` | Must | Weeks 1 to 3 |
| `SH-E4` | Top-3 candidates and the location guard, pre-registered | Must | Weeks 1 to 3 |
| `SH-E5` | Reliability analytics v1 (M08, FR-32 to FR-35) | Must | Break to Week 3 |
| `SH-E6` | Asset page completion (M02) | Should | Week 4 |
| `SH-E7` | Panel action `FIN-002`: RBAC and ABAC, one policy layer | Must | Weeks 1 to 4, with `SH-E2` |

---

## SH-E1 Design system v2

**Spec.** Give Halite one look that an airline engineer would trust, before teammates build FYP-II pages.
1. Decide the direction in `FRONTEND_STANDARDS.md` section 3: build the home page and the review workbench in the
   current look and in the proposed "flight-deck clarity" look, screenshot both at 1280 px in both themes, and choose.
2. Implement the tokens (section 4), type (section 5, fonts self-hosted with licence files), density setting for
   hangar mode (section 13) and semantic status colours.
3. Add the kit components listed in section 7, each with a gallery entry at `/app/_kit`, keyboard support, and tests.
4. Migrate the shell and your own pages. Write a short migration guide in `frontend/src/components/ui/README.md` so
   teammates can move their pages.
5. Set up the visual baseline: reference screenshots of the gallery and main pages at 390, 768, 1280 and 1440 px in
   both themes.

**Tests.** Component tests for every new kit component (roles, keyboard, states); the existing 359+ frontend tests
stay green; axe on the gallery; a test that fails when a component file contains a raw hex colour.

**Satisfied when.**
- [ ] Direction chosen and recorded in a decision file with the comparison screenshots.
- [ ] Every new kit component in the gallery, tested, keyboard-operable, correct in both themes.
- [ ] Contrast table for every token pair committed, all at AA.
- [ ] Zero serious or critical axe violations on the gallery.
- [ ] Shell and Shahmeer's pages migrated; main bundle within 10% of its size before the change.
- [ ] Migration guide published; teammates told in the Monday meeting.

**Evidence.** Decision file, gallery screenshots, contrast table, CI run. **Compute.** M4.
**Stop and ask.** The direction; any new dependency (fonts, axe).

## SH-E2 Tenancy: operator workspaces (FR-02, FR-04, NFR-05)

**Spec.** Implement `CONTRACTS_FYP2.md` section 3 end to end.
1. **Plumbing (flag off):** `org_memberships`, `OrgContext` and `current_org()`, `X-Halite-Org` validation, platform
   admin flag, `GraphRepository.for_org()`, `TenancyError` when enforced, audit events on every organisation switch.
2. **Migration:** `backend/graph/migrations/002_tenancy_org_scope.py` sets `org_id` on `Asset`, `ServiceRecord` and
   `FaultCase` from the operator-code mapping file, idempotent, with `--dry-run` counts per operator. Umar runs it.
3. **Your verticals' queries:** integrity, intake, assets, analytics scoped through `for_org()`.
4. **The isolation suite:** `tests/security/test_tenant_isolation.py` (owned by Usman's CI, written with you) walks
   every route; the allowlist holds only public routes with reasons.
5. **UI:** an organisation switcher in the shell for multi-organisation users and platform admins; Team Access shows
   members per organisation; the "public FAA data, no affiliation" note on workspace names.
6. **Cutover:** when every vertical's contract tests pass with the flag on, flip `TENANCY_ENFORCED=true` by deploy.

**Tests.** Membership and header validation; 404 on cross-tenant reads for every route; switch events in the audit
log; migration idempotence (running twice changes nothing); Cypher and memory-store branches.

**Satisfied when.**
- [ ] The isolation suite covers every registered route (count shown) and reports zero cross-tenant reads.
- [ ] Migration receipts from Umar show per-operator counts summing to the total.
- [ ] `TENANCY_ENFORCED=true` on staging, shown in `/api/ops/status`; rollback rehearsed once.
- [ ] A user in Operator A cannot see, search, export or modify anything of Operator B through the UI or the API.
- [ ] FR-02, FR-04 and NFR-05 marked Met in the scorecard with the evidence.

**Evidence.** Decision file, CI run, migration receipts, screenshots of the switch. **Compute.** Laptop; migration on
staging by Umar. **Stop and ask.** Display names for operators; before the flag flips; any change to `users`.

## SH-E3 Calibrated policy live, and the V2 half of OPEN-003

**Spec.** Turn on what FYP-I measured. Ask Umar to repeat the staging re-triage dry run on the current code; compare
with the December run. Then switch staging to `INTEGRITY_POLICY=calibrated` by deploy, and have Umar run the real
re-triage (`J07`, backup first). The integrity dashboard shows the live queue against the 446 baseline and the live
operating point on the risk-coverage curve. Rehearse the rollback by switching back on a scratch copy. Separately,
spot-check 50 AI-audited pairs from `label_audit_2025_M2.json` by hand (`HUMAN_STUDIES.md` section 5.2) and report
agreement and any label changes.

**Tests.** Policy routing tests for both settings; dashboard tests that live and benchmark numbers never mix; a
test that human decisions are never overwritten by the re-triage.

**Satisfied when.**
- [ ] Dry-run and real-run receipts with queue counts before and after.
- [ ] Staging shows the calibrated policy in status; the dashboard shows live numbers with their source.
- [ ] Rollback rehearsed and its steps written in the decision file.
- [ ] Spot-check results committed; Form 10 `OPEN-003` (V2 part) closed.

**Evidence.** Receipts, decision file, dashboard screenshot. **Compute.** VM through Umar.
**Stop and ask.** Before the real re-triage; if the dry run differs from December by more than a few percent.

## SH-E4 Top-3 candidates and the location guard, pre-registered

**Spec.** Two improvements named in the FYP-I report (chapter 9). **Top-3:** classify the top three candidate priors,
not only the first, and pick by calibrated probability. **Location guard:** when two reports name opposite sides or
positions (left and right, LH and RH, number 1 and number 2), do not propose supersession between them, because they
describe sibling findings. Select thresholds on masked 2024 (`J06`), pre-register, then one masked 2025 run.

**Tests.** Unit tests for the guard on real-shaped phrases, including tricky ones ("L/H AND R/H", "BOTH SIDES");
candidate-stage tests; a fixture benchmark run in CI.

**Satisfied when.**
- [ ] 2024 results and the frozen configuration committed in a decision file before the 2025 run.
- [ ] 2025 recall, precision and false-link rate with intervals, beside the FYP-I numbers.
- [ ] The engine uses the new behaviour only if it keeps the false-link rate within the stated bound; otherwise the
      result is reported and the engine is unchanged.

**Evidence.** Receipts, decision file, evidence log update. **Compute.** VM (`J06`).
**Stop and ask.** The false-link bound; before the 2025 run; before changing what staging decides.

## SH-E5 Reliability analytics v1 (M08, FR-32 to FR-35)

**Spec.** A reliability view an airline reliability engineer would recognise, built on descriptive statistics only.
Backend package `backend/analytics/`, routes under `/api/analytics/`, page `features/reliability/`.
1. **Repeat defects:** for each tail, reports with the same 4-digit system code (or the same ATA chapter and canonical
   part) within a window. Defaults: a **repeat** is 2 or more within 10 days; **chronic** is 3 or more within 30 days.
   Both are settings (`ANALYTICS_REPEAT_DAYS`, `ANALYTICS_CHRONIC_DAYS`), shown on the page, because airlines define
   them differently.
2. **ATA chapter trends:** monthly report counts per chapter for the operator's fleet, normalised per aircraft-month.
3. **Alert lines:** for each chapter, an upper line at the trailing 12-month mean plus two standard deviations of
   the monthly rate; a month above it is flagged. The page states that SDR data has no flight hours, so this is a
   descriptive alert, not a regulatory reliability rate.
4. **Corrections by system:** how often reports in each chapter were later corrected.
5. **Filters and export (FR-32, FR-34):** by aircraft, model, chapter and date range; export CSV of every table, and a
   print layout for the monthly review.
6. **Labelling (FR-35):** every chart says "Descriptive, not a forecast".

**Tests.** Aggregation tests on a hand-built fixture with known repeats, chronic cases and an alert month; window
boundary tests (day 10 against day 11); empty fleet; tenancy scoping; export content equals the table; frontend
states and chart captions.

**Satisfied when.**
- [ ] Every number on the page equals the fixture's hand-computed value in tests and traces to the live graph.
- [ ] Export opens in a spreadsheet with headers, units and the filters used.
- [ ] FR-32 to FR-35 marked Met with evidence.
- [ ] Frontend definition of done met.

**Evidence.** Tests, screenshots, an exported file. **Compute.** Laptop.
**Stop and ask.** The default windows; the alert rule if a chapter has fewer than 12 months of data.

## SH-E6 Asset page completion (M02)

**Spec.** The proposal's asset page lists recurring symptoms and the aircraft's diagnostic sessions. Add a
"Recurring on this aircraft" panel (from `SH-E5`) and an "Investigations on this aircraft" panel reading Usman's
sessions API (read-only, scoped), with links to each session.

**Tests.** Panel states; scoping; links resolve.

**Satisfied when.**
- [ ] Both panels live on staging for a real aircraft; empty and error states tested.

**Evidence.** Screenshots, tests. **Compute.** Laptop. **Stop and ask.** None beyond the standards.

## SH-E7 Panel action FIN-002: RBAC and ABAC, one policy layer

**The panel asked** why Halite uses role-based access control (RBAC) instead of attribute-based access control
(ABAC). Answer it with a comparison, then make the policy layer explicit so the answer matches the code.

**Spec.**
1. **Write the comparison.** One page from NIST SP 800-162 (ABAC) and the RBAC standard: what each model decides,
   what it costs to administer, where each fails. Cite the sources. Map Halite's decisions onto it: who may diagnose,
   who may accept a correction link, who may invite users, who may see which organisation's records, who may instruct
   Academy learners, who may view the guest workspace.
2. **State what Halite does today.** Roles (`technician`, `supervisor`, `instructor`, `admin`, and `viewer` once
   guest exists) decide capabilities. Attributes decide the rest: organisation membership (`org_id`), ownership of a
   session or attempt, and record state (a technician cannot accept a review even if they can see the queue). That
   combination is already a hybrid; the panel's question is answered by naming it honestly and writing it down.
3. **One policy layer.** Introduce a small module (for example `backend/tenancy/policy.py` or
   `backend/auth/policy.py`) that is the only place routes ask "may this actor do this action on this resource?".
   Inputs are the actor's roles, organisation memberships, resource organisation and ownership, and the action.
   Routes and the frontend never re-implement the same check. The module stays pure and unit-tested.
4. **Why not full ABAC.** Airline operations have a small, stable set of job roles; ABAC's strength is large,
   changing attribute sets and external policy engines. We do not have those. What we do need (and build in `SH-E2`)
   is organisation isolation and ownership, which attributes cover without a separate ABAC engine. If an airline
   later needs policies such as "line technician on station X may only see tails based at X", that is an extension
   that plugs into the same policy module by adding attributes, not by rewriting routes.
5. **Document it.** Decision record, a table of action against required role and attributes, and a 30-second and
   3-minute spoken answer for the job-fair bank. Build this with `SH-E2` so tenancy and the policy layer land
   together.

**Tests.** Every existing authorisation test still passes through the new module; a matrix test covers every
(role, action, same-org / other-org, owned / not-owned) cell that the table claims; the isolation suite still
reports zero cross-tenant reads.

**Satisfied when.**
- [ ] Decision record `DEC-...-rbac-abac-hybrid` with the cited comparison and the action table.
- [ ] Policy module live; every write and sensitive read route uses it; matrix tests green.
- [ ] Shahmeer can give the answer in 30 seconds and in 3 minutes (added to the job-fair question bank).
- [ ] Form 10 `FIN-002` marked Done with the evidence link.

**Evidence.** Decision file, tests, report paragraph. **Compute.** Laptop.
**Stop and ask.** The action table before coding it; any new role or attribute.
