---
id: DEC-20261202-integrity-calibration
title: Fitted confidence, risk-bounded policy and dry-run re-triage (code only; not wired to the engine)
status: proposed
owners: [Shahmeer]
updated: 2026-12-02
---

# DEC-20261202 — Fitted confidence, risk-bounded policy, dry-run re-triage

## Context

The deployed confidence is a hand-weighted sum (`score_confidence`). Guide defects D2, D3 and D4 show that it cannot
mean what it says. Guide sections 4.5 to 4.9 ask for a confidence fitted to data, a policy whose false-link rate is
bounded, and a dry run that shows what that policy would do to the staging queue. This note records the code (WP-A3).
The numbers come later, from step N6, when the `phi4-mini` predictions on 2023 and 2024 exist.

## Decision

1. **One feature row per (new, prior) pair** (`integrity/features.py`), the list in guide 4.5.
   - Every feature reads masked text. `pair_features` raises `LeakageError` if the new text still cites a report, or,
     under M2, if either text holds the open marker (`test_features_refuse_unmasked_text`).
   - `CLOSURE_WORDS` is a short list marked **proposal**: Shahmeer edits it after reading reports.
2. **`candidate_rank` is left out of the primary fit (proposal).**
   - In the benchmark, hard negatives are by construction candidates ranked below the true prior. On 2024 M2, 498 of
     the 499 hard negatives sit at rank above 1, and every presumed negative sits at rank 1.
   - A fit would learn "rank above 1 means no". Staging scores only its top candidate, so it never sees that case.
   - The guide's full list is kept as the ablation row `both_with_rank`, so the size of the effect is on record.
   - Every calibration result also has a rank-1-only block, `as_staging_scores_them`.
   - Not taken: keep the feature as the guide lists it. Every metric would look better than staging could achieve.
3. **L2-regularised logistic regression, fitted offline in pure Python** (`integrity/calibrate.py`).
   - The fit is Newton/IRLS, and the intercept is not penalised.
   - Continuous features are standardised with fit-split statistics.
   - The regularisation strength comes from the fixed grid `L2_GRID`, chosen on 2024 by log loss.
   - Serving is the formula `sigmoid(intercept + Σ coef·(x − mean)/scale)`.
   - Isotonic regression on top of the logistic score is reported as an alternative. It is fitted in-sample on 2023 and
     not served. Which variant ships is Shahmeer's choice.
   - Not taken: scikit-learn. It would be a new dependency, and serving must stay pure Python.
4. **Metrics for the fitted confidence and the hand-weighted score on the same pairs.**
   - They are expected calibration error (10 equal-width bins), Brier score, log loss, average precision, and
     reliability bins.
   - Each has a 95% bootstrap interval clustered by new report.
   - The ablation fits features only, model label only, both, and both with rank. It adds a paired difference
     interval and reports `both_beats_features_beyond_noise`. It does not decide whether the model label stays.
5. **Policy** (`integrity/policy.py`).
   - `t_high` is the lowest threshold whose wrong-link share among auto-accepted pairs is at most `alpha`.
   - `t_high_by_upper_bound` is the conservative alternative: the lowest threshold whose one-sided 95% Clopper-Pearson
     upper bound is at most `alpha`.
   - `t_low` is the highest threshold below `t_high` that keeps true corrections among dismissed pairs at or below
     `beta`.
   - `contradicts` and parse failures always go to review.
   - The full risk-coverage curve is written so another threshold can be picked.
   - `alpha = 0.02` and `beta = 0.05` are **proposals**, and the CLI requires both to be passed explicitly.
6. **Re-triage is a dry run only** (`python -m integrity.retriage --dry-run`).
   - It applies R1 first, then the policy. It never touches a reviewed record and writes nothing.
   - It opens only the in-memory graph unless `--allow-neo4j` is passed. It has been run in tests only, never against
     staging.
   - Features use M1 semantics on unmasked staging text. `meaningful_tokens` already strips the markers M2 removes, and
     an M2 model ignores `prior_open_marker`.
7. **The engine is not wired to the policy.** That would change what staging decides for a report, which is
   Shahmeer's decision (HANDOFF rule 1).
8. **Storage.** The `calibration_models` table holds a fitted model, and each result file carries its git commit,
   dirty flag, bench hashes and seed.

## Not decided (Shahmeer)

- `alpha`, `beta`, and whether `t_high` or `t_high_by_upper_bound` ships.
- The closure word list.
- Whether `candidate_rank` stays out.
- Logistic or isotonic.
- Whether the model label stays after the ablation.
- Whether and when staging switches to the policy, and the staging re-triage itself.

## Consequences

- With few auto-accepted pairs the Clopper-Pearson bound is wide; the result file says so.
- 2023 and 2024 numbers describe the fit and select years. They are not test results. 2025 waits for the protocol note.

## Related

- [DEC-20261124-integrity-masked-benchmark](DEC-20261124-integrity-masked-benchmark.md)
- [modules/conflict_engine.md](../context/modules/conflict_engine.md)
- `docs/plan/AGENT_GUIDE_SHAHMEER.md` sections 4.5 to 4.9
