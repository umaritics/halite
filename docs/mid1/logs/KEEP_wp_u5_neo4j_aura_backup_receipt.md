<!--
KEEP — WP-U5 Neo4j Aura backup receipt (Umar / retrieval agent).
Do NOT delete: intentional pre-migration evidence. Parallel WP-U6 UI work is unrelated.
-->

# WP-U5 Neo4j Aura backup receipt

- **When (UTC):** 2026-12-02T13:37:09Z
- **Where (VM):** `/home/umar/halite/backups/wp_u5_neo4j/neo4j-aura-pre-wp-u5/`
- **Also in container volume:** `/app/data/backups/neo4j-aura-pre-wp-u5/`
- **Target:** Aura `neo4j+s://b0333cca.databases.neo4j.io` (not a local Neo4j docker volume)
- **Method:** Bolt logical export (`nodes.jsonl` + `relationships.jsonl`) via `halite-api` env — Aura Free cannot `neo4j-admin dump`
- **Counts:** 2228 nodes (2079 ServiceRecord, 118 Asset, …), 4477 relationships
- **SHA-256:**
  - `nodes.jsonl` `70b99b88219c113c23c8b68158271546a403542f2517a29c01f629b1b28e197f`
  - `relationships.jsonl` `2b7b5a831097ac9576f9e4febec44c72d95cd30f2fded248f17296ed1e76c259`
  - `MANIFEST.json` `31c7d846ba35493ae210581cc8d5c4bf23642f7c9f7b78619d9b14bc04763c9f`
- **Git branch:** left on `main`; no checkout performed (WP-U6 agent undisturbed)
- **Next:** apply WP-U5 graph migration on staging Aura when ready
