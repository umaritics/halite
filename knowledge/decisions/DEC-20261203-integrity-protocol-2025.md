---
id: DEC-20261203-integrity-protocol-2025
title: The 2025 held-out test is pre-registered; reserved choices fixed from 2023 and 2024 only
status: accepted
owners: [Shahmeer]
updated: 2026-12-03
---

# DEC-20261203: protocol for the 2025 held-out test

## Context

The guide reserves several choices for Shahmeer: masking, `alpha` and `beta`, the prompt, the confidence variant and
the protocol note. On 3 December 2026 Shahmeer handed them to the coding agent, asking that the comparison be correct
and the test genuine. A test is genuine only if every choice is fixed before the test year is seen, and the order can
be shown.

## Decision

1. **Write the protocol first and make the code enforce it.**
   - The note is `docs/work/shahmeer/PROTOCOL_2025.md`, with its machine-readable copy
     `backend/integrity/bench/protocol_2025.json`.
   - `python -m integrity.heldout` refuses to run unless the protocol file is committed, unchanged and on `origin/main`,
     and unless the model file hash, masking, prompt and the 2025 source hash match it.
   - Every opening is logged in `test_split_log.jsonl`.
2. **The frozen choices, all from 2023 and 2024:**

   | Choice | Frozen value | Reason |
   | --- | --- | --- |
   | Masking | M2 | Stricter; M1 is a 2024 sensitivity check only |
   | Prompt | `v1` | The staging prompt; the confidence was fitted on `v1` answers. `v2-unannounced` is a secondary analysis |
   | Confidence | logistic `integrity-logreg-v1` (features plus model label, no `candidate_rank`) | Lower log loss than isotonic on 2024; label and rank choices as in DEC-20261202 |
   | Primary point | `alpha` 0.03, `beta` 0.05 (`t_high` 0.958, `t_low` 0.672) | The strictest limit 2024 supports with its labels as built; 0.02 has no qualifying threshold |
   | Secondary point | `alpha` 0.05 | Leaves under 1% for review on 2024, so not the headline |
   | Rule baseline | `same_date_containment_0.95_new_longer`, top candidate | Best no-model rule on 2023 and 2024 |

3. **Label audit, applied the same way to every operating point.**
   - On 2024, two blind raters checked 57 presumed negatives (`results/label_audit_2024_M2.json`, kappa 0.87):
     - 1 of 50 random pairs was a real correction (2%);
     - 7 of the 7 high-score "wrong links" were.
   - Headline numbers keep the labels as built. Relabelling only model-flagged pairs would bias the result, so the
     relabelled figures are a sensitivity check only.
   - 2025 repeats the audit by protocol: every auto-accepted presumed negative, plus a seeded random 50.
   - **The raters are AI models.** Every place that reports these numbers says so.

## Not taken

- **`alpha` 0.02.** Unreachable on 2024 with the labels as built. Relaxing it only after relabelling would be tuning on
  model-flagged pairs.
- **Prompt `v2-unannounced` as primary.** It has better 2024 recall, but no confidence was fitted on its answers, and a
  fit on 2024 would leave no select year.
- **Choosing the threshold by the Clopper-Pearson bound.** On 2024 no threshold qualifies at 0.03 or 0.05. The bound is
  reported on 2025 instead.

## Consequences

- **What 2025 reports:** H1, the systems; H2, calibration; H3, the policy at the primary point. Anything else is
  labelled exploratory.
- **Staging is unchanged.** Switching the engine to the policy remains a separate change.

## Related

- [DEC-20261124-integrity-masked-benchmark](DEC-20261124-integrity-masked-benchmark.md)
- [DEC-20261202-integrity-calibration](DEC-20261202-integrity-calibration.md)
- Evidence log sections 6.4 and 6.5
