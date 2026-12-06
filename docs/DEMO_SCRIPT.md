# Halite FYP-1 Final — Live Demo Script & Contingency Plan (F26-131)

**Updated:** 2026-12-06 (Aligned to live staging, Form 4 Demo Rubric, PR #92 M4 model comparison, and all three verticals)
**Target Environment:**  
- **Frontend (Production / Vercel):** Deployed SPA connected to shared staging backend  
- **Backend API (Staging VM):** `https://dev1.corp.curatech.pk/halite-api`  
- **Pre-Demo Health Verification:**
  ```bash
  curl -s https://dev1.corp.curatech.pk/halite-api/api/health
  ```
  Confirm: `"status": "ok"`, `"graph_mode": "neo4j"`, `"llm_mode": "live"`, `"model": "phi4-mini"`, `"auth_enabled": true`, `"auth_db_mode": "postgresql"`, `"maintenance_corpus_loaded": true`, `"maintenance_record_count": 2079`.

---

## Key Demo Assets (Real FAA Histories in Live Neo4j Aura)

| Tail Number | Record Count | Why Shown in Demo |
| --- | ---: | --- |
| **813SK** | 153 | Rich multi-incident hydraulic, structural, and supplemental correction chains |
| **508AE** | 118 | Secondary comparison asset & evidence-inspection trace |
| **860NW** | 113 | Fleet history & open-case verification |

---

## 15-Minute Three-Act Defense Flow (Form 4 Aligned)

### Pre-Flight (30 seconds before panel starts)
1. Sign in cleanly on the live app (`/login`), landing on the **Home Executive Dashboard** (`/app`).
2. Highlight three immediate facts on screen: **2,079** FAA records in live **Neo4j**, **PostgreSQL** identity + persistent session storage, and live **`phi4-mini`** runtime status telemetry.

### Act 1 — V1: Retrieval, Knowledge Graph & Evaluation (Muhammad Umar, ~4 min)
1. **Assets & Chronology (`/app/assets`):** Open **`813SK`** (`153` dated reports), show chronological `PRECEDED_BY` ordering and inline correction badges.
2. **Knowledge Graph (`/app/graph`):** Inspect `813SK`'s single-aircraft subgraph, toggle the **Part / System / Model taxonomy overlay** (`300 Part`, `159 System`, `13 AircraftModel` nodes), and highlight ingest (`ABOUT`, `PRECEDED_BY`) vs computed (`SUPERSEDES`) edge provenance.
3. **Evidence Search (`/app/search`):** Run a hydraulic symptom query comparing Lexical (`B2` BM25) vs Hybrid RRF (`B5`) rankers, inspect per-hypothesis breakdown chips, and show superseded-record warnings linking to the correcting report.
4. **Evaluation Lab (`/app/evaluation`):** Show locked 2024 tune (`n=345`) vs 2025 held-out (`n=141`) accuracy with 95% bootstrap CIs (`B5` leading at `20.6%` Top-1 / `40.4%` Top-5; `p95=276.17 ms <= 500 ms` NFR-02) and demonstrate **Case Replay**.

### Act 2 — V2: Authentication, Intake & Record Integrity (Shahmeer Atif, ~4 min)
1. **Security & RBAC Edge Case:** Show role-aware access (`TeamAccess` / cross-user isolation `403`/`404`).
2. **Free-Text & `.txt` Intake (`/app/maintenance-ingest`, `/app/maintenance-ingest/extract`):** Submit a sample record check showing per-field validation and duplicate/ambiguity safety (never overwrites original FAA text; PDF upload is intentionally disabled following `pypdf` removal).
3. **Review Workbench (`/app/integrity/review`, `/app/review-queue`):** Inspect a routed proposal side-by-side (`Rule R1` citation vs candidate prior record). Demonstrate **Reject without rationale** blocked by validation, then show audited **Accept / Reject** creating/removing immutable `SUPERSEDES` / `NOT_SUPERSEDES` links with actor + timestamp provenance.
4. **Integrity Dashboard & Insights (`/app/integrity`, `/app/integrity/insights`, `/app/integrity/cases`):** Present M2 citation-masked 2025 results (`Rule: 96.6% P / 91.7% R` beating `phi4-mini: 62.9% P / 80.9% R`; Logistic calibration `ECE 4.6%` vs legacy `33.5%`; `85.2%` automated coverage), **Open Cases**, and **Fleet Insights** ("Descriptive statistics, not predictive forecasts").

### Act 3 — V3: Conversational Investigations, EIG, Grounding & Resilience (Muhammad Usman Al Haq, ~4 min)
1. **Conversational Investigation Studio (`/app/investigations`):** Open or start an investigation on **`813SK`** (`Post-mid demo — taxi hydraulic pressure drop`). Show ChatGPT/Gemini-style conversation thread synchronized with the live **Relative Support** ranking panel (temperature-scaled softmax beliefs + explicit `Other` bucket).
2. **Clarifying Question (EIG):** Answer an active coded-attribute question from `QuestionCard` (`tau_answer = 0.80`, `g_min = 0.50` bits) and watch the animated belief bars shift dynamically as posterior entropy drops.
3. **Sentence Grounding & Source-Word Highlighting:** Hover/focus a cited sentence in the explanation to highlight the exact matched UTF-16 word span in the source FAA record (`grounding.py::source_matches`); point out how invalid/unverified citations are strictly flagged (`0/47` uncited in no-evidence baseline vs `64/66 = 96.97%` in-evidence citations on `phi4-mini`).
4. **Graceful Degradation ("Unplug Test"):** Point out or trigger an explicit degraded fallback (`allow_degraded=True`) — ranking, beliefs, evidence IDs, and deterministic explanation remain intact cleanly marked as fallback prose without hallucination.
5. **Printable A4 Report & Research Page (`/app/investigations/experiments`):** Export the 1-click escaped A4 PDF report for a closed session and show the frozen 2025 selective-classification results (`71.43%` Top-1 among answered vs `19.75%` abstention-off baseline).

---

## Performance & Contingency Protocols (Honest Operational Guardrails)

1. **CPU Staging `phi4-mini` Latency (~45 s facts / ~206 s evidence prose on 2 vCPU / 4 GiB VM) vs. Apple M4 Interactive Inference:**
   - **Primary Live Interactive Mode (MacBook Air M4):** Verified in `backend/investigation/experiments/results/m4_comparison_v1/` (60/60 attempts, 0 provider errors across 20 prompts + 10 no-evidence pairs): `qwen2.5:7b-instruct` runs in `16.30 s` mean prose (`4.75 s` facts, `96.30%` valid in-evidence citations) and `mistral:7b-instruct` runs in `24.92 s` mean prose (`5.79 s` facts, `94.23%` citations, `77.11%` unsupported+uncited rate). Pre-verify local Ollama responsiveness (`http://127.0.0.1:11434`) and set `INTEGRITY_POLICY=calibrated` when demonstrating calibrated integrity decisions locally on the M4.
   - **Shared Staging Contingency:** Keep the existing pre-computed **2-turn saved investigation on `813SK`** ready so panel Q&A on belief trajectories, EIG shifts, source-word spans, and PDF export executes instantaneously (`< 300 ms`), while fresh turns cleanly fall back to deterministic degraded prose (`allow_degraded=True`) if the CPU staging timeout budget is exceeded.
2. **Staging Database & Rate-Limit Protection:**
   - Never run `DELETE /api/graph/reset` or destructive bulk scripts during demo week; all 2,079 FAA records are live in Neo4j Aura (`maintenance_corpus_loaded: true`) and read-only checks (`Assets`, `Graph`, `Search`, `Eval`, `Research`) require zero LLM calls.
3. **Live Logs Without SSH (if debugging during rehearsal):**
   - Query `GET /api/ops/logs` with `X-Ops-Token` or run the GitHub Actions workflow **Fetch staging backend logs**.
