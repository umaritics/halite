---
id: mod-conflict
title: Conflict engine module
status: active
owners: [Usman, Umar]
updated: 2026-11-25
---

# Module: Conflict engine

## Purpose

Detect whether a new/updated `ServiceRecord` conflicts with or supersedes prior records on the same asset; route to auto-apply or human review.

## Primary files

| File | Owner |
| --- | --- |
| `backend/services/conflict_engine.py` | Usman |
| `backend/api/routes/maintenance.py` (process/review) | Usman |
| `backend/tests/test_conflict_engine.py` | Usman |
| `backend/integrity/` (`apply.py`, `citations.py`, `timeutil.py`, `validity.py`, `proposal.py`, `backfill.py`, `candidates.py`, `prompts.py`, `classify.py`) | Shahmeer |
| `backend/integrity/bench/` (citation-masked benchmark; see its [README](../../../backend/integrity/bench/README.md)) | Shahmeer |

## Pipeline

0. **Guards and rule R1** — a reviewed record is returned untouched (`skipped="reviewed"`) unless `force` is set. If the text cites a report ID (`integrity/citations.py`), `apply_explicit_citations` links to each cited report that exists, is on the same aircraft and is not known to be later (same submission time or earlier; without submission times, same occurrence date or earlier). Linked: status `auto_accepted`, confidence 1.0, method `explicit_citation`, model `rule-R1`, no model call. Cited report not in the corpus: `no_action`, label `cited_prior_missing`. Cited report present but ineligible: the normal path runs and the result carries `citation_ineligible` with reasons.
1. **Candidate pairing** — same-asset history, positive heuristic score, cap (`MAINT_MAX_CANDIDATES`, often 25). Score-zero records are not candidates. A prior is eligible only if it was submitted before the target (`integrity/timeutil.py`, timezone-aware; occurrence date decides only when a submission time is missing). Pairs a reviewer rejected are skipped.
2. **Classify** — LLM JSON label (`supersedes`, `partial_supersedes`, `contradicts`, `no_conflict`, `scope_disjoint`) with cache.
3. **Adjudicate + confidence** — evidence signals (citation language, recency, authority, part/JASC agreement).
4. **Route** — with `INTEGRITY_POLICY=handweighted` (the default): high-risk labels → `needs_review`; else confidence vs
   `MAINT_CONFIDENCE_THRESHOLD`. With `INTEGRITY_POLICY=calibrated`: see "The calibrated policy in the engine" below.

## Candidates, prompt and votes live in `integrity/`

The engine no longer holds its own candidate ranking, prompt text or vote logic. It calls:

- `backend/integrity/candidates.py` — `PAIR_WEIGHTS`, `pair_score` and `rank_candidates`. These are pure functions over plain
  record dicts. The engine still reads the asset history from the graph (`list_asset_history`, limit 200, so the oldest 200
  reports of an aircraft) and hands it to `rank_candidates`. Three orderings exist: `legacy` (score, date, id; legacy mode),
  `containment` (text overlap first; cascade mode, which staging runs) and `submission_gap` (benchmark only).
- `backend/integrity/prompts.py` — the system prompts. `v1` is the staging prompt, byte for byte, and is pinned by a SHA-256
  test (`test_prompt_v1_is_pinned_to_the_staging_bytes`). `v2-unannounced` is a draft for the benchmark only. Staging does not use it. On 2024 it raises recall as deployed (86.4% against 75.8%) with no measurable change in false links (evidence log section 6.3); switching staging is Shahmeer's decision.
  Changing the staging prompt needs Shahmeer's decision.
- `backend/integrity/classify.py` — `parse_classification`, the user prompt and `classify_pair`, the majority vote, without the
  engine's file cache.

`confidence_signals` (in the engine) builds the evidence `score_confidence` adds up. It is a function of its own so the
benchmark's hand-weighted baseline uses the exact signals staging computes.

This was a refactor with no behaviour change. The point is that the benchmark calls the same code staging runs.
`conflict_engine.py` imports these names, so existing callers still work.

## Integrity writes and links

All `SUPERSEDES` / `NOT_SUPERSEDES` links, status changes and review fields are written by
`backend/integrity/apply.py`; the engine and the review routes call it. It takes an `audit(action, record_id, metadata)`
callable from the route and emits `integrity.link.created`, `integrity.link.removed` and `integrity.status.changed`.
A human-decided record (`analysis_state=reviewed` or status `accepted`/`rejected`) is not overwritten.

A `SUPERSEDES` link is one edge per ordered pair with `scope`, `confidence`, `rationale`, `created_at`, `method`
(`explicit_citation`, `model` or `human`), `model_version`, `decided_by`, `decided_at`. Validity is read from these links
by `integrity/validity.py`; the `superseded` status string is still written for older readers. When a re-run no longer
proposes a prior, the earlier `model` link to it is removed; citation and human links stay.

The engine stores `proposed_prior_id`, `integrity_p` (equal to the confidence) and `integrity_model_version`
(`handweighted-v0` on the model path, `rule-R1` on the rule path) on the record. The confidence is still hand-weighted;
WP-A3 replaces it.

## Review decisions

- **Accept** confirms existing links in place (adds `decided_by`, `decided_at`) and creates a `human` link to the proposed
  prior when the label is `supersedes` or `partial_supersedes`.
- **Reject** removes the record's links and writes a `NOT_SUPERSEDES` edge to each, so the pair is not proposed again.
- Both set `analysis_state=reviewed`, add reviewer fields, add a `review_decisions` row and one
  `maintenance.review.accepted|rejected` audit event.
- `GET /maintenance/review-queue/{id}/proposal` returns the stored proposal and calls no model. A record with
  `proposed_prior_id` absent gets its prior recomputed from candidates; the mode it was scored in is inferred from
  `analysis_method` and `analysis_passes`. `python -m integrity.backfill [--dry-run]` stores the missing priors.

## The calibrated policy in the engine (INTEGRITY_POLICY)

`integrity/live_policy.py`, decided in
[DEC-20261204-integrity-december-decisions](../../decisions/DEC-20261204-integrity-december-decisions.md).
- **Off by default.** `INTEGRITY_POLICY=handweighted` keeps `score_confidence` and the 0.50 threshold, and the stored
  fields stay exactly as before. An unknown value raises `PolicyConfigError` before anything is written.
- **`INTEGRITY_POLICY=calibrated`:**
  - loads the model named in `bench/protocol_2025.json` and refuses it unless its sha256 matches;
  - takes the primary operating point (`alpha_0.03`);
  - reads features with masking `M1`, as the re-triage does, and routes with `policy.decide`.
- **Screen and vote split:** a pair the cascade screen keeps from the model is `no_action` with `integrity_p` null. A
  vote split still goes to review.
- **Linking:** an accepted pair is linked, with partial scope when the model said `partial_supersedes`.
- **Unscored pairs:** a pair that cannot be scored (a missing time, or a supplemental phrase without an ID) goes to
  review with `integrity_p` null and `integrity_unscored_reason`.
- **Stored version:** `integrity_model_version` is `integrity-logreg-v1@protocol-2025-v1/alpha_0.03`, so the queue and
  `review_decisions` can tell calibrated scores apart.
- **What the rules cost:** `python -m integrity.bench.live_check` measures the kept rules against the tested policy on
  a select year (`results/live_check_2024_M2.json`).
- **Re-triage:** `python -m integrity.retriage --dry-run --protocol` calls the same scorer, so its table shows what
  switching would do. Umar's 7 Dec 2026 staging VM dry run (`backend/integrity/bench/results/retriage_staging_20261207.txt`,
  2,079 total records: 1,756 paired, 0 human-reviewed, 304 `stored_outcome_unreadable`, 19
  `text_names_a_supplemental_report_without_an_id`) measured `explicit_links` `0 -> 139`, `auto_accepted` `356 -> 35`,
  `no_action` `954 -> 1498`, and `needs_review` `446 -> 84` (`-81.2%`; dry run only, nothing written; staging stays on
  default `handweighted` until switched).

## Fitted confidence and policy (WP-A3)

The engine uses these only under `INTEGRITY_POLICY=calibrated` (above); the default is unchanged
([DEC-20261202-integrity-calibration](../../decisions/DEC-20261202-integrity-calibration.md)).

- `integrity/features.py`: one row of floats per (new, prior) pair, from masked text only (guide 4.5).
  `candidate_rank` is left out of the primary fit, as a proposal, because the benchmark builds hard negatives below
  rank 1.
- `integrity/calibrate.py`: logistic regression fitted offline in pure Python, chosen on 2024 by log loss.
  Metrics are reported against the hand-weighted score on the same pairs. Writes `calibration_*`, `ablation_*` and
  the model JSON. The `calibration_models` table holds the model.
- `integrity/policy.py`: `t_high` and `t_low` from `alpha` and `beta` (proposals 0.02 and 0.05), a Clopper-Pearson
  bound, and the risk-coverage curve.
- `integrity/retriage.py`: `--dry-run` only. It applies R1 then the policy (`--protocol` for the engine's own, or
  `--model` with `--policy`), reads only, and opens the in-memory graph unless `--allow-neo4j` is passed.

## Integrity endpoints and pages (WP-A4)

- `backend/integrity/dashboard.py` holds the read logic; `api/routes/integrity.py` stays thin.
- `GET /api/integrity/summary` (contract 4.6) returns four live counts from the graph:
  - Awaiting review;
  - Linked by citation;
  - Linked automatically;
  - Decided by reviewers.

  A hint appears only when a policy result file gives one.
- **Awaiting review** means all three of:
  - `analysis_state == needs_review`;
  - `status` in (`needs_review`, `auto_accepted`), the statuses the accept and reject routes act on;
  - not decided by a human.

  A queued prior that another accept has superseded is therefore left out, because the routes would refuse it.
- `GET /api/integrity/calibration` reads the result to show, in this order:
  1. the committed pre-registered held-out file `heldout_2025_M2.json`, when its meta says `split: test`. It is
     labelled "Held-out test result (pre-registered, run once)". Its policy block is the protocol's primary operating
     point (alpha 0.03, decided, not a proposal), with the curve, `t_low` and a note on the one-sided 95% upper bound.
     The ablation shown with it is 2024's, marked `ablation_year`.
  2. else the newest `calibration_models` row;
  3. else the committed `calibration_*`, `policy_*` and `ablation_*` files, preferring 2024 and M2.
- It returns `{available: false}` when nothing exists, and carries the rank-1 block `as_staging_scores_them`.
- The summary's review hint uses the same held-out primary point when it is committed.
- `GET /api/integrity/queue` returns the records awaiting review in a fixed order: closest to p = 0.5 first, then
  newest, then by id.
  - The cursor holds the sort key of the last item shown. Records decided between pages therefore never make the
    next page skip any.
  - Each item carries its stored prior and the changed fields. It makes no model call, and it never searches again
    for a prior.
- `POST /api/maintenance/assets` lets supervisors and admins register an aircraft. It returns 409 when the tail
  number exists, comparing trimmed and upper-cased values.
- Pages (`frontend/src/features/integrity/`):
  - `IntegrityDashboard` at `/app/integrity`: counters, method mix, reliability diagram against the hand-weighted
    score, and the risk-coverage curve with a threshold slider.
  - `ReviewWorkbench` at `/app/integrity/review`: paginated, priority-ordered, the two reports side by side, and
    decisions applied only after the server confirms. Shortcuts are j/k and the arrow keys; accept and reject use
    Alt+A and Alt+R.
  - `features/assets/RegisterAircraft`.

## Design constraints

- Do not raise threshold only to beautify demos.
- Preserve original records on accept/reject; do not claim adjudicated *diagnosis*.
- Conflict metrics ≠ diagnostic accuracy.

## Analysis state and operations

Ingest writes `unscored` with null confidence. The additive state machine is
`unscored` → `scored|needs_review` → `reviewed`. `no_candidates` is a real
`scored` result with zero comparisons, score 0, and no model call. A superseded
older record is presented through its incoming `SUPERSEDES` edge rather than a
confidence number.

The legacy migration is dry-run by default and preserves `legacy_confidence`.
Before migration, API reads identify an untouched `confidence=1.0` record with
no analysis metadata as `legacy_placeholder`, return null confidence and
`analysis_state=unscored`, and leave the stored graph value unchanged.
Backfill `--resume` and `POST /maintenance/analysis/run` select explicit
`analysis_state=unscored`; both require a **live LLM** (`groq_service.is_live`,
Groq or `LLM_PROVIDER=openai_compatible` on staging), use `allow_stub=False`, and
bound 429 retries when on Groq. The API batch is ops-token protected and capped
at 25. Coverage is returned by `GET /maintenance/analysis/status`.

### Staging inference (2026-11-16)

Shared staging runs **Docker-internal Ollama** (`phi4-mini`) via `GroqService`
openai-compatible adapter — see
[`docs/local-llm-staging.md`](../../../docs/local-llm-staging.md) and
`DEC-20261115-local-ollama-staging`. `MAINT_ANALYSIS_MODE=cascade` is enabled on
the VM. Full-corpus backfill completed with **0 unscored** (see
`DEC-20261116-staging-corpus-analysis-complete`, `docs/mid1/25_local_llm_staging_evidence.md`).
Local dev defaults remain `LLM_PROVIDER=groq`.

### Opt-in cost cascade

`MAINT_ANALYSIS_MODE=legacy` remains the default. In `cascade` mode, candidate
ties are reordered by meaningful older-text containment, with supplemental-ID
answer keys and generic boilerplate removed. Pairs below the pre-registered
0.79 text/scope score become deterministic `screen` decisions without a model
request. Remaining pairs use two votes, escalating to five only on initial
disagreement; a persistent split goes to review. Confidence scales the model
classification signal by vote agreement, never by the number of passes.

Every classification stores method, model, votes, passes, provider token
usage when available, agreement and timestamp in the cache and on the record
(votes are JSON text for Neo4j property compatibility). A UTC-day budget is
persisted per model and stops before 90% of configured request or token caps.
Cache hits do not debit it. `/analysis/status` groups stored results by method,
and `/analysis/run` returns its stop reason and remaining budget.

The effective threshold is 0.50. The 2026-10-17 real-corpus preflight found
1,835 model-eligible records under current positive-score pairing, materially
different from the old “roughly 460” evidence. Do not tune pairing or routing
to fit that old count without a ground-truth evaluation. See
`docs/mid1/19_confidence_and_corrections_evidence.md`.
The cascade’s offline evidence is in
`docs/mid1/21_analysis_cascade_evidence.md`; live quality remains for the
next round.

## The 2025 held-out test (pre-registered)

`integrity/heldout.py` applies what was frozen on 2023 and 2024 (`integrity/bench/protocol_2025.json`) to the 2025
pairs:
- the fitted confidence;
- the two operating points;
- the label-audit sample.

It refuses to run unless the protocol is committed, unchanged and on `origin/main`, and unless the model hash,
masking, prompt and source hash match. It chooses nothing. See
[DEC-20261203-integrity-protocol-2025](../../decisions/DEC-20261203-integrity-protocol-2025.md).

Masking sensitivity on 2024 (`classify_2024_M1_phi4-mini_v1.json` against the M2 file, same pairs and commit): with
only the citation removed (M1), the deployed pipeline's recall rises from 75.8% to 90.2% while its false links do not
change, and the rule's recall falls (a length artefact). M2 stays the headline masking (evidence log section 6.7).

## Fleet insights

`GET /integrity/insights` (`backend/integrity/insights.py`, page `/app/integrity/insights`) describes past records:
faults by month (empty months as 0), by ATA chapter (first two digits of the JASC code, "unknown" reported), repeat
faults (same part, case and whitespace ignored, same aircraft, at least 3 times in any 365 days; constants
`REPEAT_MIN` and `REPEAT_WINDOW_DAYS` come from guide 4.12; capped at 50 with the full total) and correction counts
(same definitions as `/integrity/summary`). Records without a parseable date are counted in `records_without_date`
and left out of the month and repeat views only. Reads the graph, no model call, no write; every figure is labelled
"descriptive, not a prediction".

## Fault cases

`backend/integrity/cases.py` groups a report with its corrections by citation links only: explicit citations that
hold under rule R1 (same aircraft, cited report not later; reuses `apply._citation_problem`) and stored
`SUPERSEDES` links with method `explicit_citation`. Model and automatic links never join a case. `case_id` is the
earliest member's record id. A case is open when a member carrying the "will be submitted" marker is cited by no
other member, closed otherwise; a report with no citation in or out is not a case unless it carries the marker
(an open case of one). `GET /integrity/cases?status=open|closed|all&limit&offset` computes cases from the records on
read (the migration need not have run), newest last activity first; page `/app/integrity/cases`. The migration
`python -m integrity.cases --dry-run|--apply` writes `FaultCase` nodes and `IN_CASE` edges idempotently (previous
edges replaced, vanished cases deleted); like retriage it opens the in-memory graph unless `--allow-neo4j`. A pair a
reviewer rejected (`NOT_SUPERSEDES`) never joins a case, even when the text cites it. No model call.

## Intake

`POST /maintenance/intake/extract` (`backend/integrity/intake.py`, page `/app/maintenance-ingest/extract`) reads the
twelve corpus fields out of pasted text, a `.txt` or a text PDF (pypdf; a PDF with no text layer is a 422, there is no
OCR; 2 MB cap; rate-limited like `POST /maintenance/records`). One local-model call returns JSON; each field then gets
`extracted`, `missing` or `ambiguous` with a reason: tail pattern (the corpus stores `RegistryNNumber` without the
leading N, so a tail is accepted with or without it), date parse (YYYY-MM-DD or MM/DD/YYYY, submission not before the
difficulty date), four-digit JASC code present in the graph, part name seen before ("new part name" otherwise), and any
value that cannot be found in the source text is ambiguous ("not found in the text"). The route writes nothing. The
user edits the form and confirms, and the form calls the existing `POST /maintenance/records`, which ingests the record
and runs the engine as deployed (rule R1 first). The calibrated policy is not wired into the engine (reserved, see
DEC-20261202), so the confirm step does not apply it. Make, model, serial, operator control number and submission date
are shown and marked "not stored by this form"; that route does not accept them. `python -m integrity.intake_eval`
renders seeded 2023 or 2024 records to text with a fixed template, parses them back with a model and writes per-field
accuracy with a 95% bootstrap interval (2025 is refused); a template is easier than real free text. Result on 2024 (n = 100, `intake_roundtrip_2024.json`): tail, dates, JASC and serial 98 to 99%, location 67%, control number 31%, discrepancy 25% exact (evidence log section 12). PDF input is
refused (415): the dependency cleanup removed the PDF library and CI forbids importing it; adding it back is a
decision for the owners of `requirements.txt`.

## Reviewer agreement

`backend/integrity/agreement.py` (CLI `python -m integrity.agreement export|kappa`): exports a seeded random sample of
60 records awaiting review to a blind CSV (no score, label or confidence) plus an analyst key, reads two reviewers'
labels (accept, reject, unsure) and computes Cohen's kappa with a bootstrap 95% interval and a disagreement sheet.
No model call, no graph write. The CSVs hold report text and stay out of git. See the bench README.

## Related

[FLOW-conflict-review.md](../../flows/FLOW-conflict-review.md)
