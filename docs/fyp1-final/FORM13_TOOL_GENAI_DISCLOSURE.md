# Official Form 13 — External Tool / API / GenAI Disclosure Sheet (Halite F26-131)

**Project ID:** F26-131  
**Project Title:** Halite: AI-Powered Maintenance Diagnostics and Asset Intelligence Platform  
**Submission Stage:** FYP-1 Final Evaluation (December 2026)  
**Aligned To:** FAST-NUCES BS FYP Handbook, 3rd Edition (August 2026), Form 13 (p. 46) & AI Log Policy (p. 65)  

> *Form 13 is a contribution boundary document, not a prompt journal. Every development assistant, blinded AI evaluation rater, embedded ML/LLM runtime model, and external infrastructure API/library across all three verticals (V1 Muhammad Umar, V2 Shahmeer Atif, V3 Muhammad Usman Al Haq) is declared below.*

---

## Unified Disclosure Table (Exact Handbook Form 13 Columns)

| Tool / API / model / template used | Used in which part? | Support / core category | Student contribution beyond tool | Validation / risk control |
| --- | --- | --- | --- | --- |
| **Coding Assistants** (`Claude Code`: Opus 5.5, Sonnet, Haiku; `OpenAI Codex`; `Antigravity` / `Cursor`) | All 3 verticals (`backend/{retrieval,evaluation,integrity,investigation}/`, `frontend/src/features/*`, Alembic/ORM models, tests, CI workflows, Knowledge Bank ADRs, report/chapter drafts) | **Core-assist** | Students defined the three-vertical architecture, research hypotheses (RQ1–RQ5), temporal split rules (`2023/2024/2025`), operating thresholds (`alpha=0.03` in V2; `tau_answer=0.80, g_min=0.50` in V3), defect audits (V1 D1–D4, V2 D1–D10), and UX requirements; manually inspected key logs and edited deliverables | Every PR gated by automated Ruff lint, Pytest (`81.72%` 9-module coverage), `359` Vitest tests, Docker real-graph smoke, Playwright E2E, temporal no-leak assertions (`integrity.heldout`, `protocol.py`), and JSON-to-report consistency tests (`test_umar_report_numbers.py`, `test_grounding_calibration_artifact.py`) |
| **Blinded AI Label Raters** (`Claude Opus` & `Claude Sonnet` in V2; `AI Rater A`, `AI Rater B`, & `AI Adjudicator C` in V3) | Offline evaluation audits only: V2 presumed-negative checks (`label_audit_2024_M2.json` `n=57`, `label_audit_2025_M2.json` `n=52`); V3 150-pair grounding calibration packet (`grounding_calibration_v1/`) | **Core-assist** *(evaluation audit instrument; explicitly NOT human annotators)* | Students designed blinded sampling protocols, hid sampling arms/model outputs, wrote rubric rules (`LABEL_RUBRIC.md`, `grounding_packet.py`), and executed deterministic agreement/calibration evaluators (`grounding_eval.py`) | Reported transparently as secondary/experimental results with exact inter-rater reliability (V2 $\kappa=0.87 / 1.00$; V3 $\kappa=0.8610$, `88.24%` val accuracy); runtime `SESSION_GROUNDING_FILE` remains disabled by default and V2 primary metrics retain raw unedited labels until human review |
| **`phi4-mini` (3.8B GGUF via Ollama)** | Tested product runtime model: V2 conflict candidate classifier (`backend/integrity/classify.py`); V3 observation extractor & prose explainer (`backend/services/groq_service.py`, `backend/investigation/prose.py`) | **Support** *(system under empirical measurement; never controls ranking or policy)* | Replaced insecure/rate-limited external SaaS reliance with self-hosted local model; built strict JSON-vs-prose mode separation, bounded 2,048-byte prompt guard, deterministic fallback (`allow_degraded=True`), calibrated logistic confidence & no-model rules (`96.6%` P / `91.7%` R beating 3.8B classifier), and `206.16 s` staging CPU latency measurement (`47524371435`) | Citation verifier (`citation_validation.py`) marks invalid/non-graph IDs unverified; grounding checks sentence support against retrieved evidence; all retrieval/ranking and Answer/Ask/Abstain decisions remain deterministic without LLM weighting |
| **FastEmbed ONNX (`BAAI/bge-small-en-v1.5`, 384-d)** | V1 dense retrieval encoder (`B3`), Hybrid RRF (`B5`), Fitted ranker (`B6`), and optional V3 semantic grounding port (`embed_port.py`) | **Core-assist** *(open pretrained weights embedded in retrieval pipeline)* | Built zero-PyTorch ONNX vector caching, `backend/common/faa_text.py` narrative normalization (splitting symptoms from hindsight findings), RRF fusion (`k=60`), and clean live-graph BM25 downgrade fallback when corpus CSVs are absent | Measured on leakage-free 2024 tune (`n=345`) and 2025 held-out test (`n=141`, Top-1 `20.6%` / Top-5 `40.4%`); 1,000-resample bootstrap CIs; `/api/health` exposes live model/downgrade state |
| **Data, Infrastructure & UI Stack** (`Neo4j 5.20 / Aura`, `PostgreSQL`, `FastAPI`, `SQLAlchemy`, `React 18`, `Vite`, `Recharts`, `Tailwind CSS`, `GitHub Actions`, `Vercel`, `ReportLab`) | Full-stack persistence, graph traversal, REST API, SPA visualization, CI/CD, and report generation | **Support** | Designed dual-store schema (Neo4j temporal + causal graph vs PostgreSQL identity/sessions/audit store), JWT + Argon2 + RBAC tenancy (`403`/`404`), `?view=summary` 360x payload compression, route lazy-loading, and handbook-compliant A4 PDF generator | Verified via Docker Compose live-service integration tests, production site E2E (`47531335111`), and `/api/health` runtime honesty contract (`graph_mode`, `auth_db_mode`, `git_sha`) |

---

## Student Declaration & Signatures (Handbook p. 46)

We confirm that the above disclosure is accurate to the best of our knowledge. Hiding core tool/API/GenAI use may lead to mark deduction, re-defense, re-scoping, or academic integrity action.

| Member | Name & Roll No. | Signature | Date |
| --- | --- | --- | --- |
| **Member 1** | Shahmeer Atif (`23I-0711`) | *Signed & embedded in Appendix B (`sig_shahmeer.png`)* | 2026-12-05 |
| **Member 2** | Muhammad Umar (`23I-0782`) | *Signed & embedded in Appendix B (`sig_umar.png`)* | 2026-12-05 |
| **Member 3** | Muhammad Usman Al Haq (`23I-0585`) | *Signed & embedded in Appendix B (`sig_usman.png`)* | 2026-12-05 |

**Supervisor AI Log Countersignature (Handbook p. 65):** Syed Muhammad Saad Salman — *(Signature embedded in Appendix B of `docs/fyp1-final/FYP1-FinalReport-F26-131-Halite.pdf` on 2026-12-05).*
