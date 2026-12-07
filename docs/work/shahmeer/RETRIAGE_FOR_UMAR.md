# Staging re-triage: what Umar runs on the VM

Shahmeer asked for this on 4 December 2026 ([DEC-20261204-integrity-december-decisions](../../../knowledge/decisions/DEC-20261204-integrity-december-decisions.md)).
The plan's Record Integrity result "the review queue before and after, starting at 494" needs the staging graph. Only
the VM has its credentials.

## What it does

- It reads every analysed record on the staging graph.
- It counts each record's outcome as stored today, and the outcome the calibrated policy would give:
  - rule R1 first;
  - then the protocol's model and `alpha_0.03` thresholds;
  - the same scorer the engine uses under `INTEGRITY_POLICY=calibrated`.
- **It writes nothing.** There is no write mode. Reviewed records are counted and never re-decided.
- It makes no model call. It reuses the label each record already has stored.

## Steps (on the VM, about 5 minutes)

1. Use the backend checkout that staging deploys from, at `main` with this change merged. Do not change the running
   service.
2. From `backend/`, with the same environment the API uses (so the settings point at the staging Neo4j):

   ```bash
   python -m integrity.retriage --dry-run --protocol --allow-neo4j | tee retriage_staging_$(date -u +%Y%m%d).txt
   ```

3. Send the text file to Shahmeer. It holds counts only, no report text.

`--allow-neo4j` is required on purpose: without it the command refuses to open a real graph.

## What comes back

The first line names the policy: `integrity-logreg-v1@protocol-2025-v1/alpha_0.03` and its two thresholds. Then a
table like this:

```text
                  before   after
explicit_links       ...     ...
auto_accepted        ...     ...
no_action            ...     ...
needs_review         ...     ...
unchanged (reviewed by a person): ...
skipped, <reason>: ...
```

`needs_review` before is today's queue; the plan's starting figure is 494. "After" is what the queue would be if
staging switched to the calibrated policy. Skipped records cannot be placed on both sides, and their reasons are listed.
They are left out of both columns.

## Completed dry run (7 December 2026)

Umar ran the command on the staging VM on 7 December 2026 and committed the raw output at `backend/integrity/bench/results/retriage_staging_20261207.txt` (recorded in `docs/work/shahmeer/RECORD_INTEGRITY_EVIDENCE.md` section 6.8):
- Paired records (`1,756` before/after): `explicit_links` `0 → 139`, `auto_accepted` `356 → 35`, `no_action` `954 → 1,498`, `needs_review` `446 → 84` (`-81.2%` queue reduction).
- Excluded / unchanged (`323` records, bringing the full corpus to `2,079`): `0` human-reviewed, `304` `stored_outcome_unreadable`, and `19` `text_names_a_supplemental_report_without_an_id`.

Switching staging itself remains a separate step: set `INTEGRITY_POLICY=calibrated` in staging's environment (Shahmeer's call).
