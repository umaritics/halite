# Staging Coded-Field Backfill & Live Questions Activation Runbook (`WP-S5`)

**Owner:** Muhammad Usman Al Haq (execution requires Staging Aura VM SSH / `.env` credentials held by the VM operator).  
**Script:** `backend/scripts/backfill_coded_fields.py` (strictly exact-ID match, preserves conflicting non-empty values, zero LLM calls, idempotent).  
**Related Decision:** `knowledge/decisions/DEC-20261121-question-conditioned-selection.md`

---

## Why this exists

In `WP-S5`, Halite stores the four coded FAA fields (`stage_of_operation`, `how_discovered`, `nature_of_condition`, `precautionary_procedure`) on `ServiceRecord` nodes during new ingest and provides `backfill_coded_fields.py` to populate those fields on the 2,079 historical staging records. Until those fields exist on staging Aura **and** `SESSION_QUESTIONS_ENABLED=true` is enabled in the staging API environment, `config.py` safely keeps live EIG questioning disabled (`SESSION_QUESTIONS_ENABLED = False`).

---

## Exact VM Commands (Safe, Backed Up, Idempotent)

Run on the staging VM inside the deployed `main` backend directory (`~5 minutes`):

1. **Verify latest Neo4j Aura backup exists** (or take a fresh snapshot receipt following `docs/mid1/logs/KEEP_wp_u5_neo4j_aura_README.txt`):

   ```bash
   ls -lh ~/backups/
   ```

2. **Locate the raw staging SDR CSV** (`2,079` records loaded on staging Aura):

   ```bash
   ls -lh ~/halite/backend/data/
   ```

3. **Dry-run first (reads Aura, writes nothing, reports matched / missing / conflict counts):**

   ```bash
   docker compose -f docker-compose.vm.yml exec -T backend \
     python scripts/backfill_coded_fields.py --source /app/data/<STAGING_SDR_FILE>.csv
   ```

4. **Apply idempotently once dry-run counts look clean (`missing` & `conflicts` expected ≈ 0):**

   ```bash
   docker compose -f docker-compose.vm.yml exec -T backend \
     python scripts/backfill_coded_fields.py --source /app/data/<STAGING_SDR_FILE>.csv --apply \
     | tee coded_fields_backfill_$(date -u +%Y%m%d).json
   ```

5. *(Optional — to turn on EIG clarifying questions on live staging)* Add to staging `.env` and recreate `halite-api`:

   ```dotenv
   SESSION_QUESTIONS_ENABLED=true
   ```

   ```bash
   docker compose -f docker-compose.vm.yml up -d backend
   ```

6. **Verify live API health and smoke test:**

   ```bash
   curl -s https://dev1.corp.curatech.pk/halite-api/api/health | python3 -m json.tool
   ```

---

## Rollback / Safety Guarantee

- Rerunning without `--apply` changes nothing.
- Rerunning with `--apply` is idempotent and skips already-populated non-conflicting fields.
- Setting `SESSION_QUESTIONS_ENABLED=false` immediately reverts live sessions to answer/abstain mode without altering stored graph properties.
