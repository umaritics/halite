# Form 10, Panel Action Register: FYP-II (Halite F26-131)

| Version | Date | Author | Status |
| --- | --- | --- | --- |
| 0.1 | 14 Dec 2026 | Team Halite (drafted with agent assistance); maintained by Muhammad Usman Al Haq | Open. Updated before every evaluation |

**Project:** Halite: AI-Powered Maintenance Diagnostics and Asset Intelligence Platform
**Team:** Shahmeer Atif (23I-0711), Muhammad Umar (23I-0782), Muhammad Usman Al Haq (23I-0585)
**Supervisor:** Syed Muhammad Saad Salman
**Format:** FAST BS FYP Handbook 2026, Form 10 (Appendix B). The FYP-I register is `docs/fyp1-final/PANEL_ACTION_REGISTER.md`.

The panel checks status and evidence links, not long explanations. Rows are added when the comment is received, never
reconstructed later. FYP-I Final comments go in as `FIN-*` rows (`TM-E0`); FYP-II Mid comments as `MID2-*` rows
(`TM-F1`). `FIN-001` to `FIN-003` are the panel's verbal comments at the FYP-I Final; any further comments in the
result email are added as `FIN-004` onwards when it arrives.

| Action ID | Raised at | Required action / criticism | Owner(s) | Due by | Status | Evidence link / note | Panel status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **FIN-001** | FYP-I Final (verbal, panel) | Research and justify why a graph database (Neo4j) was used instead of another NoSQL database | Umar | FYP-II Week 4 | Open | Plan: `UM-E9` in `docs/fyp2/01-early/UMAR.md` (decision record plus a measured comparison against a document-store model) | Carry forward |
| **FIN-002** | FYP-I Final (verbal, panel) | Justify role-based access control (RBAC) over attribute-based access control (ABAC) | Shahmeer | FYP-II Week 4 | Open | Plan: `SH-E7` in `docs/fyp2/01-early/SHAHMEER.md` (comparison, then one policy layer: roles for capabilities, attributes for organisation, ownership and record state) | Carry forward |
| **FIN-003** | FYP-I Final (verbal, panel) | Justify training on earlier years and testing on a later year instead of merging the datasets | Umar (lead), Shahmeer, Usman | FYP-II Week 4 | Open | Plan: `UM-E10` in `docs/fyp2/01-early/UMAR.md` (pooled random split against temporal split on 2023 to 2024, 2025 untouched); one paragraph per vertical in report v3.0 | Carry forward |
| **OPEN-001** | FYP-I audit | Run the full 2,000-query Suite A and masked Suite A benchmark on the VM corpus | Umar | FYP-II Mid | Open | Plan: `UM-E2` in `docs/fyp2/01-early/UMAR.md` | Carry forward |
| **OPEN-003** | FYP-I audit | Human spot-checks of the AI-rater audits: V2 label audit and V3 150-pair grounding packet | Shahmeer, Usman | FYP-II Week 3 | Open | Plan: `SH-E3`, `US-E2`; protocol `docs/fyp2/HUMAN_STUDIES.md` section 5.2 | Carry forward |
| **INT-004** | FYP-I (WP-S6, S8, S10) | Grounding calibration completed with human sign-off before activation | Usman, Shahmeer | FYP-II Week 3 | Partly | Closes with `OPEN-003` | Carry forward |
| **CHG-007** | FYP-II planning | Participants for UAT (NFR-08) and the RQ5 learner study become declared domain experts and proxies; outreach to airlines logged; RQ5 claim narrowed to novice learners on held-out FAA cases | Usman (all) | FYP-II Week 1 (supervisor decision) | Proposed | `docs/fyp2/MASTER_PLAN.md` section 12; `knowledge/decisions/DEC-20261214-fyp2-master-plan.md` | Pending supervisor |
| **CHG-008** | FYP-II planning | Record airline-grade extensions beyond the proposal (operator workspaces, repeat-defect monitor and ATA alert lines, time machine, deployment profiles, hangar layout, supervisor-learning loop) as extensions, not absorbed scope | All | FYP-II Week 1 | Proposed | `docs/fyp2/MASTER_PLAN.md` section 8 | Pending supervisor |
