# Official Form 13 — External Tool / API / GenAI Disclosure Sheet (Halite F26-131)

**Project ID:** F26-131  
**Project Title:** Halite: AI-Powered Maintenance Diagnostics and Asset Intelligence Platform  
**Submission Stage:** FYP-1 Final Evaluation (December 6, 2026)  
**Aligned To:** FAST-NUCES BS FYP Handbook, 3rd Edition (August 2026), Form 13 (p. 46), AI Log Policy (p. 65), and Appendix B Table 26 of `docs/fyp1-final/FYP1-FinalReport-F26-131-Halite.pdf`  

> *Form 13 is a contribution boundary document, not a prompt journal. Companion per-owner logs live under `docs/work/{umar,shahmeer,usman}/AI_DISCLOSURE_DECEMBER.md`.*

---

## Unified Disclosure Table (Exact Handbook Form 13 Columns)

| Tool / API / model / template used | Used in which part? | Support / core category | Student contribution beyond tool | Validation / risk control |
| --- | --- | --- | --- | --- |
| **Coding Agents** (`Claude Code`: Opus 5.5, Sonnet, Fable 5.2, Haiku; `OpenAI Codex`; `Antigravity` / `Cursor`) | V1, V2, V3 backend modules, React views, tests, CI workflows, Knowledge Bank ADRs, chapter drafts | **Core-assist** | Students defined vertical boundaries, hypotheses (RQ1–RQ5), temporal split rules (`2023/2024/2025`), thresholds (`alpha=0.03`; `tau=0.80, g_min=0.50`), defect audits, UX flows, and manual edits | Automated Ruff lint, `1,043` pytest (`81.72%` 9-module cov), `359` Vitest, Docker/Playwright E2E, temporal no-leak assertions, and `test_umar_report_numbers.py` |
| **Blinded AI Raters** (`Claude Opus` & `Sonnet` in V2; `AI Rater A/B + Adjudicator C` in V3) | V2 2024 57-item ($\kappa=0.87$) & 2025 52-item ($\kappa=1.00$) audits; V3 150-pair grounding packet ($\kappa=0.8610$) | **Core-assist** *(audit only; not humans)* | Designed blinded sampling rubrics (`LABEL_RUBRIC.md`, `grounding_packet.py`), stripped arms, built deterministic eval scripts | Disclosed explicitly with Cohen's kappa; kept secondary/experimental (`SESSION_GROUNDING_FILE` off until human spot-check `OPEN-003`) |
| **Ollama local LLMs:** `phi4-mini` (3.8B), `qwen2.5:7b-instruct` (7.6B), `mistral:7b-instruct` (7.2B) | V2 candidate classifier; V3 observation extractor, phrasing & Apple M4 interactive latency study (`WP-S10`, PR #92) | **Support** *(measured system)* | Replaced SaaS LLM limits; isolated JSON vs prose modes, `2,048`-B prompt cap, deterministic degraded fallback, calibrated rules beating LLM | Graph citation checker verifies IDs (`test_citation_validation.py`); ranking & Answer/Ask/Abstain decisions remain strictly non-LLM |
| **Groq Cloud API** (`Llama 3`, retired post-Mid-I) | Mid-I historical one-shot diagnostics & conflict screen prototype (`measure_groq_usage.py`) | **Support** *(retired post-Mid-I)* | Migrated completely to local Ollama runtime to remove rate limits and external SaaS data egress | Zero FYP-I Final runtime dependency; historical Mid-I reference only (Table 9) |
| **FastEmbed ONNX (`BAAI/bge-small-en-v1.5`, 384-d)** | V1 dense B3/hybrid B5 rankers; V3 optional semantic grounding port | **Core-assist** *(pretrained encoder)* | Built ONNX mmap cache, `faa_text` narrative cleaner, `k=60` RRF fusion, live BM25 fallback | Verified on leakage-free 2024 tune (`n=345`) & 2025 held-out (`n=141`) with 1,000 bootstrap draws |
| **Data, UI & Infra** (`Neo4j Aura`, `PostgreSQL`, `FastAPI`, `React`, `Vite`, `ReportLab`, `GitHub Actions`, `Vercel`) | Graph traversal, identity/session DB, REST API, SPA charts, CI/CD, PDF generation | **Support** | Dual-store schema, RBAC tenancy, `?view=summary` 360x compression, Handbook A4 PDF compiler | Verified via live Docker Compose smoke, staging health SHA checks (`e02fb26`), and Playwright site E2E |

---

## Student Declaration & Signatures (Handbook p. 46)

We confirm that the above disclosure is accurate to the best of our knowledge. Hiding core tool, API, or GenAI use may lead to mark deduction, re-defense, re-scoping, or academic integrity action.

| Member | Name & Roll No. | Signature | Date |
| --- | --- | --- | --- |
| **Member 1** | Shahmeer Atif (`23I-0711`) | *Signed & embedded in Appendix B (`sig_shahmeer.png`)* | 2026-12-06 |
| **Member 2** | Muhammad Umar (`23I-0782`) | *Signed & embedded in Appendix B (`sig_umar.png`)* | 2026-12-06 |
| **Member 3** | Muhammad Usman Al Haq (`23I-0585`) | *Signed & embedded in Appendix B (`sig_usman.png`)* | 2026-12-06 |

**Supervisor AI Log Countersignature (Handbook p. 65):** Syed Muhammad Saad Salman — *(Signature embedded in Appendix B of `docs/fyp1-final/FYP1-FinalReport-F26-131-Halite.pdf` on 2026-12-06; companion logs in `docs/work/*/AI_DISCLOSURE_DECEMBER.md`).*
