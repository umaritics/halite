# Protocol for the 2025 held-out test (Record Integrity)

Written 3 December 2026, **before the 2025 file was opened**. The machine-readable copy is
`backend/integrity/bench/protocol_2025.json`. `python -m integrity.heldout` refuses to run unless that file is committed,
unchanged since that commit, and on `origin/main`. The git history therefore shows that this note came first.

## 1. Question

With a 3.8B local model, how much of the correction workload can be decided automatically at a stated false-link
rate, and does a fitted confidence beat the hand-weighted score? (Guide section 1.)

## 2. Data

- **File:** FAA SDR 2025, `SDR-2025.csv`, SHA-256 `1b2ca9bc234fb978a2e3494386621897d5bd0ecb4e5fff62da494e015adba7e7`. It was downloaded on
  24 November 2026 and has been kept unopened outside the repository since then. The bench build refuses any other file.
- **Benchmark:** built by the same builder as 2023 and 2024 (`integrity-bench-1`), with the same options and seed, and
  with masking **M2**. 2023 and 2024 are used as history only.
- **Scope:** one operator (`AALA`), the only operator whose reports carry the announcement in 2023 and 2024. If 2025
  has others, the builder's operator mix reports them and the result describes that mix.

## 3. What is frozen (all chosen on 2023 and 2024 only)

| Item | Frozen value | Chosen how |
| --- | --- | --- |
| Masking | M2 | The stricter masking; M1 is a 2024 sensitivity check only |
| Model and prompt | `phi4-mini` (`78fad5d182a7`), prompt `v1`, cascade mode | `v1` is the staging prompt; the confidence was fitted on `v1` answers |
| Fitted confidence | `integrity-logreg-v1.json` (SHA-256 `da830289…`): logistic, text features plus the model label, `candidate_rank` left out | Fitted on 2023; L2 strength chosen on 2024 by log loss |
| Primary operating point | `alpha` 0.03, `beta` 0.05: `t_high` 0.9584, `t_low` 0.6715 | 2024: the lowest threshold with observed wrong-link share at most `alpha`. `alpha` 0.02 has no qualifying threshold on 2024 |
| Secondary operating point | `alpha` 0.05: `t_high` 0.5403, `t_low` 0.5333 | Same rule. It leaves almost no review band, so it is secondary |
| Rule baseline | `same_date_containment_0.95_new_longer`, top candidate only | The best no-model rule on 2023 and 2024 |
| Old system | Hand-weighted score, threshold 0.50, routed as staging routes it | Unchanged since deployment |
| Intervals | 95% bootstrap, 1,000 resamples, clustered by new report; one-sided 95% Clopper-Pearson for the wrong-link share | As on 2024 |

Why `alpha` 0.03 and not 0.02: on 2024 no threshold keeps the observed wrong-link share at or below 2%. All 7 pairs
that hold it above 2% were later judged real corrections by two blind raters (section 6), so the floor looks like label
noise. The limit was **not** relaxed by relabelling those 7, because they were picked by the model's own score. 0.03 is
the strictest limit that 2024 supports with its labels as built.

## 4. Comparisons and expected outcomes (written before the test)

1. **H1, the systems:** the deployed pipeline (`systems.deployed_end_to_end`) against the rule baseline and the old
   system as deployed, on precision, recall and false-link rate.
   - *Expected from 2024:* the rule beats the pipeline on precision and false-link rate. Recall is close.
2. **H2, the confidence:** fitted against hand-weighted on rank-1 pairs, on expected calibration error, Brier score and
   log loss.
   - *Expected:* the fitted confidence is lower on all three, with intervals that do not overlap.
3. **H3, the policy:** at the primary operating point, coverage, review load, wrong-link share with its upper bound,
   and false-link rate.
   - *Expected:* a wrong-link share near 3%. The upper bound may exceed `alpha`; if it does, that is reported.

Secondary analyses: the `alpha` 0.05 point; prompt `v2-unannounced` (deployed pipeline only); the label audit.
Anything else computed on 2025 is labelled exploratory.

## 5. How it is run, once

The commands are in the 2025 runbook section of `backend/integrity/bench/README.md`:
1. build;
2. candidates and baselines;
3. classify with `v1`;
4. `integrity.heldout`;
5. classify with `v2-unannounced`.

Every opening writes one line to `test_split_log.jsonl`. Each method version opens 2025 once. If a run fails
technically (a crash, Ollama stopping), the same command resumes it. Nothing is changed and re-run because of a result.

## 6. Label audit (same rubric as 2024)

- **Rubric:** `docs/work/shahmeer/LABEL_RUBRIC.md`.
- **Raters:** two independent blind raters, who do not see the model's score or which set a pair came from. A third
  reader settles disagreements.
- **Pairs audited:** every presumed negative that an operating point auto-accepts, plus a seeded random 50 presumed
  negatives drawn without looking at any score.
- **Reporting:** the wrong-link share is reported both as built (primary) and after the audit (secondary).

The 2024 check, which this audit repeats:
- the raters were two AI models (Claude Opus and Claude Sonnet), each blind;
- they agreed on 55 of 57 pairs, Cohen's kappa 0.87;
- 1 of the 50 random presumed negatives is a real correction (2%; 2 of 50 if the disputed pair P42 counts);
- all 7 high-score pairs are real corrections.

**The raters are AI models, not people.** That must be said wherever these numbers appear. Shahmeer reads the
disagreements and a sample himself before presenting.

## 7. What would count against the method

- H2 fails: the fitted confidence is no better calibrated than the hand-weighted score on 2025.
- H3's wrong-link share is far above 3%: for example, an upper bound above 10%.

Either result is reported as it comes out.
