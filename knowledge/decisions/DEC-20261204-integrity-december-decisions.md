---
id: DEC-20261204-integrity-december-decisions
title: The calibrated policy runs in the engine behind INTEGRITY_POLICY; the tested model is kept; staging re-triage by Umar
status: accepted
owners: [Shahmeer]
updated: 2026-12-04
---

# DEC-20261204: December decisions on the live engine

## Context

The 2025 held-out test ([DEC-20261203-integrity-protocol-2025](DEC-20261203-integrity-protocol-2025.md)) measured the
fitted confidence and the policy offline. The guide reserved four choices for Shahmeer: whether the engine uses the
policy, whether the model's label stays after the ablation, how staging is re-triaged and whether the reviewer study
runs. He made them on 4 December 2026.

## Decision

1. **The engine runs the policy behind a setting, off by default.**
   - `INTEGRITY_POLICY=handweighted` (default) keeps the engine as it was.
   - `INTEGRITY_POLICY=calibrated` scores the top candidate with the protocol's model `integrity-logreg-v1` and routes
     it at the primary operating point (`alpha_0.03`: `t_high` 0.958, `t_low` 0.672). The model file must match the
     protocol's sha256, or the engine refuses to run (`integrity/live_policy.py`).
   - An unknown value fails before anything is written. Staging changes only when the setting is flipped there.
2. **Keep the model as tested.** The ablation says the model's label adds nothing measurable on top of the text
   features. The 2025 test was run with the label, so December ships that model and says so plainly. Dropping the label
   is FYP-II work.
3. **Two engine rules stay in front of the policy, and one draft rule was dropped.** The evidence is
   `backend/integrity/bench/results/live_check_2024_M2.json`, from the 2024 select year (2025 was not opened again).
   - Kept: a pair that fails the cascade screen is no action without a score, as staging does today. The fitted model
     never saw a screen's label.
   - Kept: a pair whose model votes split goes to a person (staging's existing rule).
   - With both kept, the top-candidate outcomes on 2024 match the tested policy except for 3 negatives, and no true
     correction moves.
   - Dropped: a draft rule refused to link when the model's label was not a supersession. On 2024 it moved 29 true
     corrections from automatic links to review and blocked no wrong link. The engine therefore links what the policy
     accepts, and the model's label sets only full or partial scope.
4. **The staging re-triage is run by Umar on the VM.** This machine has no staging graph credentials.
   `python -m integrity.retriage --dry-run --protocol --allow-neo4j` reads the staging graph and writes nothing. The
   steps are in `docs/work/shahmeer/RETRIAGE_FOR_UMAR.md`.
5. **No human reviewer study in December.** The 60-item blind study is not run. The label checks that exist were done
   by two AI raters, and the report says so wherever it uses them.

## Consequences

- Demo Act 2 can show a calibrated decision on a live record once the setting is on where the demo runs.
- The re-triage table measures exactly what switching would do, because it calls the same scorer as the engine.
- The live engine differs from the tested policy only by the two kept rules, and their cost is measured.
