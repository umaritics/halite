# Record Integrity: evidence log for the FYP-I final

Owner: Shahmeer Atif (Record Integrity). Last updated: 7 December 2026.

This file collects, in one place, what the old system claimed, what we found wrong with it, what we changed,
what we have measured since, and what is still to be measured. It is the source for the report chapter and the
final presentation. It is not the report chapter: Shahmeer writes that.

Rules for this file:

- Every number is copied from a committed file, and the file is named next to it. Nothing is typed from memory.
- 2023 is the fit year, 2024 the select year, 2025 the test year. No 2025 number exists yet. A 2023 or 2024 number is
  never presented as a test result.
- Each 95% interval is a bootstrap over new reports (1,000 resamples, seed 20261124).

---

## 1. The question

> With a 3.8B local model, how much of the correction workload can be decided automatically at a stated false-link rate,
> and does a fitted confidence beat the hand-weighted score?

Source: `docs/plan/AGENT_GUIDE_SHAHMEER.md` section 1.

A correction is a later report that makes an earlier one out of date. Some announce it
("SUPPLEMENTAL REPORT FOR (id)"). Some do not. Linking the announced ones needs no model. The unannounced ones are the
research problem.

---

## 2. Timeline

| Date | Event | Evidence |
| --- | --- | --- |
| 8 to 10 Sep 2026 | Mid-I evaluation of the conflict engine: F1 0.762 | `docs/evaluation_results.md`, commits `56eccb1`, `50cd34d` |
| 17 Oct 2026 | Cost cascade added (text screen before the model, threshold 0.79) | `docs/mid1/21_analysis_cascade_evidence.md`, `knowledge/decisions/DEC-20261017-analysis-cost-cascade.md` |
| 16 Nov 2026 | Staging backfill with `phi4-mini`: 494 reports left needing review, 0 reviewed | `docs/plan/AGENT_GUIDE_SHAHMEER.md` section 2.3, `knowledge/decisions/DEC-20261116-staging-corpus-analysis-complete.md` |
| 20 Nov 2026 | Code audit: defects D1 to D10 recorded | `docs/plan/AGENT_GUIDE_SHAHMEER.md` section 3 |
| 24 Nov 2026 | Frontend preparation merged (pull request 57); announced corrections linked by rule and review decisions made real (pull request 58) | `knowledge/decisions/DEC-20261124-integrity-foundation.md` |
| 25 Nov 2026 | Citation-masked benchmark merged, stage 1 run on 2023 and 2024 (pull request 59) | `knowledge/decisions/DEC-20261124-integrity-masked-benchmark.md` |
| 2 Dec 2026 | Both baselines added to the benchmark: the old hand-weighted system and no-model rules | this file, section 6 |
| 7 Dec 2026 | Staging dry-run re-triage by Umar on VM: `needs_review` 446 to 84 (-81.2%), `explicit_links` 0 to 139 | `backend/integrity/bench/results/retriage_staging_20261207.txt`, section 6.8 |

---

## 3. The old baseline

### 3.1 What it claimed

From `docs/evaluation_results.md` (threshold 0.50, model `openai/gpt-oss-120b` on Groq, 141 known pairs and 209 sampled negatives):

| System | Precision | Recall | F1 | False-conflict rate |
| --- | --- | --- | --- | --- |
| Most-recent-prior baseline | 0.380 | 0.908 | 0.536 | 1.000 |
| Engine | 0.903 | 0.660 | 0.762 | 0.048 |

The same file's threshold sweep shows F1 falling to 0.000 at thresholds of 0.70 and above.

### 3.2 Why it cannot be the baseline we report against

1. **The model could read the answer.** The prompt sends the first 800 characters of each report
   (`backend/integrity/classify.py` lines 52 to 55, unchanged from the engine). Each of the 141 positives was defined by
   the phrase "SUPPLEMENTAL REPORT FOR (id)" in the newer report. In the 2023 and 2024 FAA files that phrase starts inside
   the first 800 characters in 431 of 432 and 400 of 401 citing reports, so the model was almost always shown it.
   The engine also set the action to `supersedes` and added 0.40 to the confidence whenever the phrase appeared
   (`adjudicate` and `WEIGHTS_WITH_CITATION` in `backend/services/conflict_engine.py`). The evaluation measured whether the system can read a citation, not whether
   it can find an unannounced correction.
2. **A different model.** It used `openai/gpt-oss-120b`. Staging runs `phi4-mini` (3.8B) on a CPU.
3. **Tuned on its own test set.** The cascade screen threshold (0.79) was set as the largest value that kept all 141 pairs
   (`docs/mid1/21_analysis_cascade_evidence.md`).
4. **Not reproducible as written.** The pair-level figures are hard-coded in the report script
   (`backend/scripts/evaluate_conflict_detection.py` line 106). The harness that produced `backend/gt_results.csv` is not in the repository.
   `docs/evaluation_results.md` itself now carries a "historical evaluation only" banner.
5. **Its pairs are from 2025**, which is now the held-out test year.

### 3.3 What the old engine actually linked, even with the answer visible

From `backend/gt_results.csv` (141 rows): the engine's chosen prior was the true prior in 94 of 141 cases. The
most-recent-prior baseline picked the true prior in 128 of 141. The engine linked to its top candidate even when the
report named a different one (defect D1).

### 3.4 Defects found in the code (20 November audit)

| ID | Defect | Status |
| --- | --- | --- |
| D1 | The cited ID was never read; the engine linked to its top candidate | Fixed, pull request 58 (rule R1) |
| D2 | Two confidence signals use occurrence dates, which are equal on every true correction, so they never fire on one | Open; measured by the hand-weighted baseline in stage 2 |
| D3 | One signal (source authority) is always true | Open |
| D4 | Without a citation, a `supersedes` label alone reaches the 0.50 threshold, so the threshold filters nothing in legacy mode | Open; a test now shows it (`test_without_a_vote_agreement_a_supersedes_label_alone_reaches_the_threshold`) |
| D5 | Accept and reject did not change the graph | Fixed, pull request 58 |
| D6 | Re-processing overwrote human decisions | Fixed, pull request 58 |
| D7 | The review screen re-ran the model on every click and could show a different pair | Fixed, pull request 58 |
| D8 | Only the first candidate is classified | Open; its cost is measured (section 5.1) |
| D9 | The old evaluation was circular | Replaced by the masked benchmark (pull request 59) |
| D10 | Smaller items (stored history size capped at 50, unpaginated queue, cache without a lock) | Open. Related: the engine reads at most 200 reports per aircraft, and that limit hid no true prior in 2023 or 2024 |

D2, D3, D4 and D8 are left in the deployed code on purpose until stage 2 has measured the current system. Fixing them
first would leave nothing to compare against.

---

## 4. What changed in the product

| Before | Now | Where |
| --- | --- | --- |
| A report that cites an earlier one was linked to whatever ranked first | It is linked to the report it names, with no model call, confidence 1.0, method `explicit_citation` | Pull request 58, `backend/integrity/apply.py` |
| Accept and reject only changed a status | Accept creates the link with the reviewer's name; reject removes it and the pair is never proposed again; both are audited | Pull request 58 |
| Re-running analysis could overwrite a reviewer | A reviewed report is skipped unless an admin forces it | Pull request 58 |
| The review screen called the model on each click | It reads the stored proposal | Pull request 58 |
| Reports compared by submission time as raw strings | Compared as time-zone-aware instants | Pull request 58, `backend/integrity/timeutil.py` |
| The Single Record Submission form never worked (date format) | Fixed, found by using it | Pull request 58 |

---

## 5. New measurements so far (no model)

Source files: `backend/integrity/bench/results/candidates_{2023,2024}_{M1,M2}.json` and
`backend/integrity/bench/results/baselines_{2023,2024}_{M1,M2}.json`. Masking M2 (the stricter one) is shown; M1 is in
the same folder. Benchmark sizes: 2023 has 428 positives, 444 hard negatives and 428 presumed negatives; 2024 has 396,
499 and 396.

### 5.1 Stage 1: is the right earlier report found?

| Year | Old order (legacy), first | Staging order (text overlap), first | Staging order, in the top 3 |
| --- | --- | --- | --- |
| 2023 (fit) | 74.5% [70.8, 78.5] | 91.4% [88.8, 93.7] | 98.6% [97.4, 99.5] |
| 2024 (select) | 64.9% [60.1, 69.2] | 91.9% [89.4, 94.4] | 97.5% [95.7, 99.0] |

- The true prior was a candidate in every case in both years, and the 200-report history cap hid none.
- So the candidate step does not lose corrections; the order does. Classifying only the first candidate (D8) loses about
  8% of corrections before the model sees them.
- Classifying the top 3 would recover most of them at about 2.4 model calls per report instead of 1 (2024: `mean_classified_per_report`).

### 5.2 How far do rules with no model get?

Every pair scored (`every_pair` in the baseline files):

| Rule | Year | Precision | Recall | False-link rate |
| --- | --- | --- | --- | --- |
| Screen passes (what staging sends to the model) | 2024 (select) | 53.6% [50.3, 56.7] | 99.5% [98.7, 100.0] | 38.1% [34.5, 41.7] |
| Same occurrence date | 2024 (select) | 68.6% [64.6, 72.0] | 100.0% [100.0, 100.0] | 20.2% [17.5, 23.1] |
| Same date, new text repeats 95% of the old, and is 20 or more characters longer | 2023 (fit) | 97.4% [95.5, 99.0] | 95.8% [93.9, 97.7] | 1.3% [0.5, 2.2] |
| The same rule | 2024 (select) | 95.9% [93.8, 97.7] | 94.9% [92.6, 96.9] | 1.8% [1.0, 2.8] |

The same rule applied as staging would (top candidate only): 2024 precision 96.2% [93.9, 97.9], recall 88.9% [85.8, 92.0],
false-link rate 1.6% [0.8, 2.5].

How to read it, with its limits:

- The screen lets almost every correction through but also 38% of the negatives, so the model receives many look-alikes.
- The best rule's thresholds were chosen by reading the 2023 and 2024 files on 25 November. They are frozen in
  `BASELINE_RULES` (`backend/integrity/bench/run.py`) so 2025 sees them unchanged. Until 2025 is run, this is a fit and
  select result, not a test result.
- Presumed negatives are presumed. The 50-row hand check (section 8) estimates how many are real corrections.
- This rule is the bar the model must clear. If the model does not beat it, that is an answer to the research question,
  not a failure: dropping the model would remove about 1,000 model calls from a staging run (guide section 4.6).

### 5.3 Scope found in the data

- Every report with "SUPPLEMENTAL REPORT FOR" in 2023 and 2024 comes from one operator (ids starting `AALA`):
  432 of 432 in 2023 and 401 of 401 in 2024. The old 141 pairs are also all `AALA` (`backend/gt_results.csv`).
  Results describe that operator's reports.
- Some corrections are announced in wordings the shared citation pattern does not read. 77 such reports in 2023 and 221
  in 2024 were left out of the benchmark (`presumed_pool_left_out_unparsed_correction` in each manifest).
- Source of these counts: `knowledge/decisions/DEC-20261124-integrity-masked-benchmark.md`, "Scope found in the data".

---

## 6. Old against new on the same pairs (stage 2)

The stage 2 runner now scores four systems from one set of model answers, so the comparison is on identical pairs:

| System in the result file | What it is |
| --- | --- |
| `handweighted_v0.as_deployed` | **The old baseline**: each pair routed exactly as staging routes it today (top candidate, screen, hand-weighted score, threshold 0.50, review queue). A test checks it gives the same score and outcome as `process_record` (`test_handweighted_baseline_routes_a_pair_exactly_as_process_record_does`). |
| `handweighted_v0.every_pair` | The same score if every pair reached the model |
| `systems.model` | The model's label alone |
| `systems.deployed_end_to_end` | Top candidate and screen, then the model's label |

Rule baselines (section 5.2) need no model and are already measured.

### 6.1 Result on 2024 (select year, masking M2, prompt v1, cascade mode)

Source: `backend/integrity/bench/results/classify_2024_M2_phi4-mini_v1.json`. Run on 2 December 2026:
- model `phi4-mini` through a local Ollama (`ollama list` ID `78fad5d182a7`);
- clean `main` commit `e382fca`;
- 1,291 pairs: 396 positives, 499 hard negatives, 396 presumed negatives;
- no errors and no parse failures.

The intervals are 95% bootstrap intervals clustered by new report. **This is the select year, not a test result.**

| System | Precision | Recall | False-link rate (all negatives) | False links on hard negatives | False links on presumed negatives |
| --- | --- | --- | --- | --- | --- |
| `systems.model` (the label alone, every pair) | 33.8% [31.6, 35.8] | 83.3% [79.6, 86.8] | 72.3% [69.1, 75.5] | 71.7% [66.5, 76.2] | 73.0% [68.7, 77.0] |
| `systems.cascade_as_deployed` (screen, then the label) | 55.0% [51.4, 58.6] | 82.8% [78.9, 86.4] | 29.9% [26.5, 33.2] | 22.0% [17.7, 26.2] | 39.9% [35.1, 44.9] |
| `systems.deployed_end_to_end` (top candidate, screen, label) | 65.4% [61.0, 69.5] | 75.8% [71.6, 80.0] | 17.8% [15.1, 20.3] | 0.2% [0.0, 0.8] | 39.9% [35.1, 44.9] |
| Best no-model rule, every pair (`baselines_2024_M2.json`, `same_date_containment_0.95_new_longer`) | 95.9% [93.8, 97.7] | 94.9% [92.6, 96.9] | 1.8% [1.0, 2.8] | | |
| The same rule, top candidate only | 96.2% [93.9, 97.9] | 88.9% [85.8, 92.0] | 1.6% [0.8, 2.5] | | |

The old system as staging runs it (`handweighted_v0.as_deployed`: top candidate, screen, hand-weighted score, threshold 0.50):

| Outcome | Share, with interval |
| --- | --- |
| True corrections linked automatically | 56.6% [51.9, 61.2] |
| True corrections sent to review | 19.7% [15.9, 23.8] |
| True corrections dismissed | 23.7% [19.7, 27.9] |
| False-link rate (negatives linked automatically) | 6.6% [5.0, 8.3] |
| Hard negatives linked | 0.2% [0.0, 0.6] |
| Presumed negatives linked | 14.6% [11.3, 18.1] |
| Wrong among its automatic links | 20.8% [16.3, 25.6] |
| Share of all pairs sent to review | 14.6% [12.8, 16.7] |

Counts by kind (from the same file):
- Positives: 224 linked, 78 to review, 94 dismissed.
- Hard negatives: 1 linked, 498 no action.
- Presumed negatives: 58 linked, 111 to review, 227 no action.

**What it says, in plain words:**

1. **The model's label alone is not usable as a link decision.** It calls 977 of 1,291 pairs `supersedes` or
   `partial_supersedes`, and it links 72% of the negatives. On unannounced corrections it says "yes" to nearly
   anything on the same aircraft.
2. **The deployed pipeline is safer, mainly because of the parts that are not the model.**
   - Hard negatives are almost never linked (0.2%), because staging sends only its top candidate.
   - Presumed negatives, which are the top candidate of an unrelated report, are linked 40% of the time.
3. **The old system as staging runs it** adds the hand-weighted score and the threshold:
   - it links 57% of true corrections automatically and sends 20% to review;
   - it falsely links 6.6% of negatives;
   - one in five of its automatic links is wrong.
4. **The no-model rule beats the model on every measure, and the intervals do not overlap.**
   - Like for like, under the same top-candidate restriction:
     - precision 96.2% [93.9, 97.9] against 65.4% [61.0, 69.5] for the deployed pipeline;
     - recall 88.9% [85.8, 92.0] against 75.8% [71.6, 80.0];
     - false-link rate 1.6% [0.8, 2.5] against 17.8% [15.1, 20.3].
   - On every pair the rule also beats the model's label alone: precision 95.9% against 33.8%, and false-link rate
     1.8% against 72.3%.
   - The rule's thresholds were chosen on 2023 and 2024 (section 5.2), so this is a select-year comparison.
     2025 decides it.
   - This holds under masking M2. Under M1, which leaves wording that gives the label away, the pipeline's recall is
     higher than the rule's (section 6.7).
5. **So the answer on 2024 is that a 3.8B model's label does not beat simple text rules on this operator's
   corrections.** This is a valid answer to the research question (guide section 4.6). Whether the label still adds
   anything as one feature among others is what the ablation in WP-A3 measures, once the 2023 run exists.

Limits:
- one operator (`AALA`);
- presumed negatives are presumed; the 50-row hand check estimates their label noise;
- 2023 and 2024 only;
- one prompt (v1).

The v2 prompt run on 2024 is in section 6.3. 30 errors of the deployed pipeline (15 missed corrections, 15 false links, by
seeded draw) are in `backend/data/processed/integrity_bench/model_errors_2024_M2_v1.csv` (git-ignored) for
Shahmeer to read.

### 6.2 Fitted confidence against the hand-weighted score (fit 2023, select 2024)

Source files, all in `backend/integrity/bench/results/`: `calibration_2024_M2.json`, `ablation_2024_M2.json`,
`policy_2024_M2.json`, and the model `integrity-logreg-v1.json`. Fitted on 2023 M2 v1 predictions (1,300 pairs, the
fit year), regularisation chosen on 2024 by log loss (grid 0.001 to 100; chosen 0.1). Scored on 2024 M2 v1
(1,291 pairs). The intervals are 95% bootstrap intervals clustered by new report.
**2024 is the select year, not a test result.** The hand-weighted score is not fitted; it is what staging uses today.

Calibration, rank-1 only (what staging scores):

| Measure (lower is better unless marked) | Fitted logistic | Hand-weighted (old) |
| --- | --- | --- |
| Expected calibration error | 4.7% [3.9, 6.1] | 30.8% [27.2, 34.4] |
| Brier score | 0.035 [0.026, 0.044] | 0.364 [0.348, 0.381] |
| Log loss | 0.147 [0.106, 0.194] | 1.409 [1.185, 1.668] |
| Average precision (higher is better) | 95.7% [92.4, 98.6] | 40.8% [37.3, 44.7] |

Every pair (the same comparison without routing):

| Measure | Fitted logistic | Hand-weighted (old) |
| --- | --- | --- |
| Expected calibration error | 2.3% [1.8, 3.2] | 34.9% [32.7, 37.4] |
| Brier score | 0.026 [0.020, 0.033] | 0.401 [0.388, 0.413] |
| Log loss | 0.109 [0.083, 0.138] | 1.537 [1.340, 1.761] |

**What it says, in plain words:**

1. **The fitted confidence is far better calibrated than the hand-weighted score.** On 2024 rank-1 pairs, the 153 pairs
   the old score puts at 0.7 or more contain no true correction at all, while the 46 it scores near 0.15 are
   corrections 76% of the time. These are the reliability bins in `calibration_2024_M2.json`, block
   `handweighted.as_staging_scores_them`. Above 0.7 the old score points the wrong way (defects D2 and D3). The fitted model's error is a few percent on every measure.
2. **Adding the model's label does not help beyond noise.** Ablation on 2024 (fit on 2023):
   - features only: log loss 0.118 [0.088, 0.151], Brier 0.028 [0.021, 0.034];
   - model label only: log loss 0.503, Brier 0.168, so the label alone is poorly calibrated;
   - both: log loss 0.109 [0.083, 0.138], Brier 0.026;
   - both minus features only: log loss −0.009 [−0.020, +0.002]. The flag `both_beats_features_beyond_noise` is false.
   - Whether the model label stays is Shahmeer's decision (reserved). The numbers say it adds little on top of the text features.
3. **Adding `candidate_rank` is not used** (reserved; the proposal is to leave it out, see DEC-20261202). Its ablation
   row `both_with_rank` is worse on log loss (+0.015 [−0.003, +0.039]).
4. **Isotonic regression is reported as an alternative, not served.** On rank 1 its calibration error is lower,
   2.7% [2.0, 4.1], but its log loss is higher, 0.198 [0.110, 0.319]. The logistic model is served as the
   **proposal**; which variant ships is Shahmeer's decision.

Policy (`alpha = 0.02` and `beta = 0.05` are **proposals**, reserved for Shahmeer):

- **No threshold meets alpha.** On 2024 no auto-accept threshold keeps the wrong-link share within 2%, and none keeps the
  one-sided 95% upper bound within 2%. So the policy auto-accepts nothing at these limits.
- **The dismissal side does meet beta.** `t_low = 0.67` dismisses 912 of 1,291 pairs. Of those, 45 are true corrections,
  4.9% (within the 5% limit). The other 379 go to review.
- **Trade-off on the curve (point estimates, 2024):** about 400 auto-accepted pairs at a wrong-link share of about
  5.2% (upper bound about 7.5%). The curve in `policy_2024_M2.json` gives the other points for Shahmeer to choose from.
- **Why nothing reaches 2%: a floor of high-score "wrong" links, all presumed negatives.**
  - Even at a threshold of 0.95, 7 of 219 auto-accepted pairs (3.2%) are labelled wrong.
  - All 7 are presumed negatives at rank 1: a report with no citation, paired with its top candidate.
  - A presumed negative is only presumed. A real unannounced correction among them would count as a "wrong" link
    here.
  - None of the 7 is in the 50-row hand-check file, so they are worth reading first:
    `backend/data/processed/integrity_bench/high_score_presumed_negatives_2024_M2.csv` (git-ignored, with texts).
    If they turn out to be real corrections, the floor is label noise, not model error, and a 2% limit may be
    reachable.
  - Recomputed by the lead from `integrity-logreg-v1.json` and the 2024 predictions. Judging them is Shahmeer's.
- **Review load is higher than the old system's.** At these limits the review queue is 29% of pairs, against 15% for
  the old system (section 6.1). That is the cost of the stricter limit, and it is what Shahmeer must weigh.

Limits: one operator; presumed negatives are presumed; the policy and the rank-1 numbers are tuned on 2024, so a
2025 test is still needed before any of this is claimed. Results were written from commit `caac820`; the policy file
records a dirty flag because the calibration files were untracked when it ran.

### 6.3 Prompt v1 against the draft `v2-unannounced` (2024, M2, cascade)

`v2-unannounced` drops the word "explicit" from the definition of `supersedes`, to let the model link corrections that
do not say they are corrections (DEC-20261124, decision 11). **It is a benchmark draft; staging keeps `v1`.** Changing
the staging prompt is Shahmeer's decision.

Source files in `backend/integrity/bench/results/`: `classify_2024_M2_phi4-mini_v1.json` and
`classify_2024_M2_phi4-mini_v2-unannounced.json`. Both runs used:
- the same clean commit `e382fca`;
- the same bench file (SHA-256 `312d290f…`) and seed;
- the same 1,291 pairs;
- no errors and no parse failures.

The intervals are 95% bootstrap intervals clustered by new report, each computed for one run on its own. They are not
intervals of the difference, so the text below claims a change only where the two intervals do not overlap. That test
is conservative. **2024 is the select year, not a test result.** 2023 is fit data and gets no headline.

| System and measure | v1 | v2-unannounced |
| --- | --- | --- |
| `systems.model` precision | 33.8% [31.6, 35.8] | 35.0% [33.0, 36.8] |
| `systems.model` recall | 83.3% [79.6, 86.8] | 94.2% [91.7, 96.4] |
| `systems.model` false-link rate | 72.3% [69.1, 75.5] | 77.4% [74.6, 80.3] |
| `systems.deployed_end_to_end` precision | 65.4% [61.0, 69.5] | 67.3% [63.0, 71.2] |
| `systems.deployed_end_to_end` recall | 75.8% [71.6, 80.0] | 86.4% [82.8, 89.8] |
| `systems.deployed_end_to_end` false-link rate | 17.8% [15.1, 20.3] | 18.5% [16.1, 21.3] |
| `systems.deployed_end_to_end` F1 | 70.2% [66.6, 73.5] | 75.7% [72.3, 78.6] |
| Old system as deployed: true corrections linked automatically | 56.6% [51.9, 61.2] | 56.8% [52.0, 61.4] |
| Old system as deployed: true corrections sent to review | 19.7% [15.9, 23.8] | 29.8% [25.3, 34.6] |
| Old system as deployed: true corrections dismissed | 23.7% [19.7, 27.9] | 13.4% [9.9, 16.8] |
| Old system as deployed: false-link rate | 6.6% [5.0, 8.3] | 9.6% [7.8, 11.7] |
| Old system as deployed: wrong among its automatic links | 20.8% [16.3, 25.6] | 27.7% [23.1, 33.2] |
| Old system as deployed: share of pairs sent to review | 14.6% [12.8, 16.7] | 17.1% [15.1, 19.2] |

The old system appears in both columns because its hand-weighted score reads the model's label, so the prompt changes
its routing too.

Label counts for `systems.model`, from the same files:
- `supersedes` 485 under v1 against 646 under v2;
- `no_conflict` 212 against 130;
- `scope_disjoint` 90 against 44;
- `contradicts` 12 against 51. `contradicts` always goes to review.

**What it says, in plain words:**

1. **v2 finds more of the true corrections.** As staging would run it, recall rises from 75.8% to 86.4%. The intervals
   do not overlap. Under the old system as deployed, true corrections dismissed fall from 23.7% to 13.4%, also without
   overlap.
2. **It does not make the model more careful.** The label alone links 77.4% of negatives under v2, against 72.3% under
   v1, with overlapping intervals. As deployed, the false-link rate is 18.5% against 17.8%, again overlapping. v2 says
   "yes" more often, and the added yeses are mostly true corrections because staging's top-candidate restriction filters
   the rest.
3. **In the old system the cost is more review and probably more wrong links.**
   - True corrections sent to review rise from 19.7% to 29.8% (no overlap).
   - The false-link rate is 9.6% against 6.6%, and wrong automatic links are 27.7% against 20.8%. Both intervals
     overlap, so a rise is likely but not shown.
4. **The no-model rule still wins on precision and false links.** Top candidate only, the rule from section 6.1 has
   precision 96.2% [93.9, 97.9], against 67.3% [63.0, 71.2] for v2 as deployed. Its false-link rate is 1.6% [0.8, 2.5],
   against 18.5% [16.1, 21.3]. Recall no longer separates them: 88.9% [85.8, 92.0] against 86.4% [82.8, 89.8].
5. **Proposal (not applied):** if the model stays in the pipeline (reserved, section 6.2 ablation), v2 is the better
   prompt for recall at no measurable precision cost on 2024. Adopting it on staging changes what staging decides, so it
   waits for Shahmeer and for 2025.

### 6.4 How good is the answer key? Blind label check of presumed negatives (2024)

Source: `backend/integrity/bench/results/label_audit_2024_M2.json`. Rubric: `docs/work/shahmeer/LABEL_RUBRIC.md`.

- **The pairs:** 57 in all, shuffled with a seed.
  - The 50 presumed negatives in `presumed_negatives_check_2024_M2.csv`, a random sample made by the builder.
  - The 7 presumed negatives that the fitted confidence scored at 0.95 or more (section 6.2).
- **The raters:** two independent raters, blind to the model's scores and to which set a pair came from.
  - **The raters were AI models (Claude Opus and Claude Sonnet), not people.** Shahmeer reads the disagreements and a
    sample himself before presenting.
  - Disagreements were settled by a third reader.

| Measure | Value |
| --- | --- |
| Agreement between the two raters | 55 of 57 (96.5%), Cohen's kappa 0.87 |
| Random 50: real corrections among the presumed negatives | 1 of 50, 2.0% (one-sided 95% upper bound 9.1%); 2 of 50 if the disputed pair P42 counts |
| High-score 7: real corrections | 7 of 7 |

**What it says, in plain words:**

1. **The benchmark's negatives are mostly right.** About 2% of presumed negatives are really corrections, so the
   2023 and 2024 numbers stand.
2. **The highest-scoring "wrong links" are not model errors.** All 7 are real corrections the operator did not
   announce, which is the case the system exists to find.
3. **That does not license relabelling them.** They were checked *because* the model flagged them. Fixing only those
   would flatter the model, so every headline number keeps the labels as built.
   - The relabelled figures are a sensitivity check only (in the same file).
   - At `alpha` 0.03 on 2024, the wrong-link share is 6 of 201 auto-accepted pairs (3.0%, upper bound 5.8%) as built,
     and 0 of 201 (upper bound 1.5%) after the audit.
4. **The 2025 test repeats this check by protocol, applied the same way to every operating point:**
   - every auto-accepted presumed negative;
   - plus a seeded random 50, drawn without looking at any score.

### 6.5 The 2025 test is pre-registered

Before the 2025 file was opened, the protocol was written and committed:
- the note `docs/work/shahmeer/PROTOCOL_2025.md`;
- its machine-readable copy `backend/integrity/bench/protocol_2025.json`;
- the evaluator `python -m integrity.heldout`, which refuses an uncommitted or changed protocol.

All of this was chosen on 2023 and 2024 and is frozen:
- masking M2, prompt v1;
- the fitted model `integrity-logreg-v1`;
- the primary operating point `alpha` 0.03 (`t_high` 0.958, `t_low` 0.672) and the secondary point `alpha` 0.05;
- the rule baseline;
- the expected outcomes.

`test_split_log.jsonl` records every opening.

### 6.6 The 2025 held-out test result (pre-registered, run once)

**This is the test result.** The protocol (section 6.5) was merged on `origin/main` (`a047099`) before the 2025 file was
opened. Every opening is logged in `backend/integrity/bench/results/test_split_log.jsonl`: candidates, baselines,
classify v1, the held-out evaluation, and classify v2.

**The run:**
- **Code:** a clean checkout of `a047099`. The result files record `git_dirty: true` only because the opening log
  itself is an untracked file in that checkout.
- **Model:** `phi4-mini` (`78fad5d182a7`), prompt `v1`, masking M2.
- **Data:** the 2025 FAA file, whose SHA-256 matched the protocol's.
- **Pairs:** 520 (157 positives, 206 hard negatives, 157 presumed negatives), all from operator `AALA`.
- **Quality:** no errors, no parse failures, and no pair without a prediction.
- **Intervals:** 95% bootstrap, clustered by new report.

Source files, all in `backend/integrity/bench/results/`: `classify_2025_M2_phi4-mini_v1.json`, `baselines_2025_M2.json`,
`candidates_2025_M2.json`, `heldout_2025_M2.json` and `label_audit_2025_M2.json`.

**H1, the systems** (expected: the rule beats the pipeline on precision and false-link rate, with recall close):

| System (2025) | Precision | Recall | False-link rate |
| --- | --- | --- | --- |
| Deployed pipeline (`systems.deployed_end_to_end`) | 62.9% [56.0, 70.2] | 80.9% [74.7, 86.9] | 20.7% [16.3, 25.2] |
| Best rule, top candidate only | 96.6% [93.5, 99.3] | 91.7% [87.3, 95.7] | 1.4% [0.3, 2.6] |
| The model's label alone, every pair | 35.0% [31.5, 38.4] | 84.7% [79.0, 90.6] | 68.0% [62.7, 73.5] |

Old system as deployed (`handweighted_v0.as_deployed`):
- 55.4% [47.3, 62.8] of true corrections linked automatically;
- 26.1% sent to review and 18.5% dismissed;
- false-link rate 7.7% [5.1, 10.5];
- 24.3% [16.7, 32.1] of its automatic links wrong.

**Confirmed, and more strongly than expected.** The rule beats the deployed pipeline on all three measures, and the
intervals do not overlap, recall included. The 2025 values sit within a few points of 2024 for every system.

**H2, the confidence** (rank-1 pairs, the only ones staging scores: 306 pairs, 306 reports; expected: fitted lower on
all three):

| Measure | Fitted logistic | Hand-weighted (old) |
| --- | --- | --- |
| Expected calibration error | 4.6% [3.8, 6.9] | 33.5% [28.8, 39.2] |
| Brier score | 0.032 [0.019, 0.048] | 0.359 [0.333, 0.385] |
| Log loss | 0.131 [0.082, 0.191] | 1.387 [1.048, 1.814] |
| Average precision (higher is better) | 96.7% [93.2, 99.5] | 43.3% [37.7, 50.1] |

**Confirmed.** The intervals do not overlap on any measure, and the fitted confidence is as well calibrated on 2025 as
on 2024 (4.7%).

**H3, the policy** at the primary operating point (`alpha` 0.03; `t_high` 0.958 and `t_low` 0.672, frozen from 2024):

| Measure (all 520 pairs) | Value |
| --- | --- |
| Auto-accepted / to review / no action | 75 / 77 / 368 |
| Review load | 14.8% [12.4, 17.4] |
| Wrong links among auto-accepted | 3 of 75: 4.0% [0.0, 8.8] |
| One-sided 95% Clopper-Pearson upper bound | 10.0% (10.01%) |
| False-link rate (wrong links over all negatives) | 0.8% [0.0, 1.9] |
| Rank-1 pairs only: review load / wrong share / false-link rate | 24.2% / 4.3% / 1.9% |

**Against the protocol:**
- **The expectation was a share near 3%.** It came out at 4.0%, and the upper bound exceeds `alpha`.
- **Section 7 named an upper bound above 10% as counting against the method.** The bound is 10.01%, so by the letter
  of the protocol H3 is marginally a failure. The reason is how few pairs were auto-accepted (75): 3 wrong links in 75
  cannot bound the rate below 10%.
- **This is reported as it came out.** The threshold was not changed, and nothing was re-run.

**Pre-registered label audit** (secondary; `label_audit_2025_M2.json`; same rubric; two blind raters, who are AI models,
Claude Opus and Claude Sonnet):

- **The raters agreed on all 52 items** (Cohen's kappa 1.0). The items were every auto-accepted presumed negative at
  either operating point, plus the seeded random 50.
- **All 3 "wrong links" at the primary point are real corrections** (and all 4 at the secondary point). After the
  audit, the primary point has 0 wrong of 75, upper bound 3.9%.
- **Random 50 presumed negatives:** 2 are real corrections (4.0%, upper bound 12.1%), and both are among the pairs the
  policy auto-accepted.

Secondary operating point (`alpha` 0.05, `t_high` 0.540):
- 151 auto-accepted, 4 wrong (2.6%, upper bound 6.0%);
- review load 1.3%, false-link rate 1.1%;
- after the audit, 0 wrong of 151 (upper bound 2.0%).

**Exploratory (not pre-registered): what the dismissals cost.** Source: `heldout_2025_M2_dismissed_exploratory.json`,
same frozen outputs, opening logged. No model call was made and no threshold was changed.
- At the primary point, 16 of the 368 dismissed pairs are true corrections: 4.3% [2.4, 6.3], upper bound 6.5%. That is
  within `beta` 0.05.
- But it means **10.2% [5.7, 14.9] of all true corrections are dismissed without a person seeing them.**
- At the secondary point: 10 of 362 dismissed (2.8%), which is 6.4% of true corrections.

**Secondary: prompt `v2-unannounced` on 2025** (`classify_2025_M2_phi4-mini_v2-unannounced.json`, same commit and pairs,
no errors). A change is claimed only where the intervals do not overlap.

| As deployed (`deployed_end_to_end`) | v1 | v2-unannounced |
| --- | --- | --- |
| Precision | 62.9% [56.0, 70.2] | 63.7% [57.0, 70.3] |
| Recall | 80.9% [74.7, 86.9] | 91.7% [87.0, 95.7] |
| False-link rate | 20.7% [16.3, 25.2] | 22.6% [18.1, 27.2] |

- **v2 again raises recall**, without overlap (barely), with no measurable change in precision or false links. The
  pattern is the same as on 2024 (section 6.3).
- **It still loses to the rule** on precision (96.6%) and false links (1.4%). Recall is now level with the rule's
  91.7%.
- **Through the old hand-weighted routing, v2 links more negatives.** The false-link rate is 13.8% [10.1, 17.5]
  against 7.7% [5.1, 10.5], without overlap, and 35.2% of its automatic links are wrong.
- **So v2 is not a drop-in improvement for the system as deployed.** Staging keeps `v1`.

**What it says, in plain words:**

1. **On data the method never saw, simple text rules beat the 3.8B model as a link decision** on every measure. That is
   the main answer to the research question, and it held exactly as 2024 predicted.
2. **A fitted confidence is far better calibrated than the hand-weighted score.** The fitted score means what it says.
   The old score is miscalibrated by about 34 points and points the wrong way above 0.7.
3. **The risk-bounded policy decides about 85% of pairs without a person,** at the cost of dismissing about one true
   correction in ten (exploratory figure above).
   - Every link it made automatically that the answer key calls wrong turned out, on blind reading, to be a real
     unannounced correction: the case the system exists to find.
   - With the labels as built, the guarantee is weaker than hoped, because the upper bound is 10% on only 75 links.
   - More 2025 data, or the audit's corrected labels used as primary in a future protocol, would tighten it. That is a
     next step, not something changed after the fact.
4. **Label noise among presumed negatives is about 2 to 4% in both years.** It is concentrated exactly where the model
   is most confident, so headline false-link rates for the model are, if anything, overstated.

Limits:
- one operator;
- the raters are AI models;
- 2025 has fewer pairs than 2024 (520 against 1,291);
- the prompt `v2-unannounced` result on 2025 is secondary (above).

### 6.7 Masking M1 against M2 (2024, prompt v1)

Source: `backend/integrity/bench/results/classify_2024_M1_phi4-mini_v1.json`, read against `classify_2024_M2_phi4-mini_v1.json`
(section 6.1). The rule numbers come from `baselines_2024_M1.json` and `baselines_2024_M2.json`.

How the M1 run was done:
- finished on 3 December 2026 at 01:20 UTC;
- clean `main` commit `e382fca`, the same commit as the M2 run;
- the same 1,291 pairs (pair IDs checked identical): 396 positives, 499 hard negatives, 396 presumed negatives;
- no errors and no parse failures;
- paused for the 2025 run and then resumed from its saved predictions.

The difference between the two:
- **M1** removes the citation only.
- **M2** also removes the "supplemental report will be submitted" wording and the OPEN and CLOSED markers. These tell
  the reader where a report is in its life, so they can give the label away (`backend/integrity/bench/masking.py`).

The intervals are 95% bootstrap intervals clustered by new report. **This is the select year, not a test result.**

| System | M2 precision | M1 precision | M2 recall | M1 recall | M2 false-link rate | M1 false-link rate |
| --- | --- | --- | --- | --- | --- | --- |
| `systems.model` (the label alone, every pair) | 33.8% [31.6, 35.8] | 36.6% [34.7, 38.6] | 83.3% [79.6, 86.8] | 98.2% [96.8, 99.3] | 72.3% [69.1, 75.5] | 75.2% [72.3, 78.2] |
| `systems.cascade_as_deployed` | 55.0% [51.4, 58.6] | 58.6% [55.2, 62.0] | 82.8% [78.9, 86.4] | 97.7% [96.1, 99.0] | 29.9% [26.5, 33.2] | 30.5% [27.1, 33.8] |
| `systems.deployed_end_to_end` | 65.4% [61.0, 69.5] | 69.3% [65.2, 73.1] | 75.8% [71.6, 80.0] | 90.2% [87.3, 93.0] | 17.8% [15.1, 20.3] | 17.7% [15.2, 20.4] |
| Rule `same_date_containment_0.95_new_longer`, top candidate only | 96.2% [93.9, 97.9] | 96.2% [93.8, 98.0] | 88.9% [85.8, 92.0] | 82.1% [78.1, 86.0] | 1.6% [0.8, 2.5] | 1.5% [0.8, 2.3] |
| The same rule, every pair | 95.9% [93.8, 97.7] | 95.6% [93.3, 97.5] | 94.9% [92.6, 96.9] | 88.1% [84.8, 91.1] | 1.8% [1.0, 2.8] | 1.8% [1.0, 2.7] |

The old system as staging runs it (`handweighted_v0.as_deployed`):

| Outcome | M2 | M1 |
| --- | --- | --- |
| True corrections linked automatically | 56.6% [51.9, 61.2] | 68.7% [64.1, 73.5] |
| True corrections dismissed | 23.7% [19.7, 27.9] | 9.6% [6.7, 12.4] |
| False-link rate | 6.6% [5.0, 8.3] | 6.3% [4.8, 7.9] |
| Wrong among its automatic links | 20.8% [16.3, 25.6] | 17.1% [13.3, 21.4] |

Counts for the deployed pipeline:
- M2: 300 corrections found, 96 missed, 159 false links.
- M1: 357 corrections found, 39 missed, 158 false links.

**What it says, in plain words:**

1. **The wording M2 hides helps the model find corrections, and changes nothing else.**
   - With that wording left in, the pipeline finds 57 more of the 396 corrections: recall goes from 75.8% to 90.2%,
     and the intervals do not overlap.
   - Its false links stay the same: 159 against 158, a false-link rate of 17.8% against 17.7%.
   - A cue that raises "yes" on true corrections only is what label leakage looks like. So M1 overstates what the
     model can do on a correction that nobody announced. This is why M2 is the headline masking and why the 2025
     protocol fixed M2.
2. **The rule moves the other way.** Its recall falls from 88.9% to 82.1% (top candidate only) under M1, and its
   precision does not change.
   - A local check of the bench files explains it. The bench files are not committed because they hold FAA text.
   - The corrections the rule loses fail mainly on its "new text at least 20 characters longer" test. The wording M1
     leaves in makes the earlier report longer.
   - So this is an artefact of the masking, not something the rule gets wrong about the reports.
3. **Under M1 one cell of the 2024 comparison flips: recall.**
   - Under M1 the pipeline's recall of 90.2% [87.3, 93.0] is above the rule's 82.1% [78.1, 86.0], and the intervals
     do not overlap.
   - The rule still wins clearly on the measures that decide whether a link can be trusted. Its precision is 96.2%
     against 69.3%, and its false-link rate is 1.5% against 17.7%.
   - The conclusion in section 6.1, "the rule beats the model on every measure", holds under M2 only. Under M1 the
     honest version is that the model finds more corrections and links about one in six negatives, and the rule finds
     fewer but is almost never wrong.
4. **The old system also gains under M1.** It dismisses 9.6% of true corrections instead of 23.7%. The hand-weighted
   score uses the model's label, so the same leakage reaches it.

For the panel: if someone asks whether M2 removes too much and handicaps the model, this table is the answer. Removing
the extra wording costs the model recall and changes none of its false links. That pattern is what you expect from a
cue that gives the answer away, not from losing real evidence. A real unannounced correction does not say that a
supplemental report will follow.

Limits:
- this is 2024 only;
- the explanation of the rule's drop comes from a local check, not a committed file.

### 6.8 Staging dry-run re-triage (7 December 2026)

Source: `backend/integrity/bench/results/retriage_staging_20261207.txt`, generated on the staging VM by Umar with `python -m integrity.retriage --dry-run --protocol --allow-neo4j` against the live Neo4j staging graph (2,079 records; dry run only, nothing written).

Policy: `integrity-logreg-v1@protocol-2025-v1/alpha_0.03` (`t_high = 0.9584257778991927`, `t_low = 0.6715325903353558`).

| Outcome | Before (legacy `handweighted`) | After (Rule R1 + `calibrated`) | Change |
| --- | ---: | ---: | ---: |
| `explicit_links` (Rule R1) | 0 | **139** | +139 deterministic ID links (no LLM call) |
| `auto_accepted` (unannounced) | 356 | **35** | -321 uncalibrated automatic links removed |
| `no_action` | 954 | **1,498** | +544 non-corrections cleanly dismissed |
| `needs_review` | 446 | **84** | **-362 (-81.2% review queue cut)** |
| **Paired total** | **1,756** | **1,756** | Identical paired set |

Excluded / unchanged rows (summing with 1,756 paired records to all 2,079 graph records):
- `unchanged (reviewed by a person)`: **0**
- `skipped, stored_outcome_unreadable`: **304** (legacy status values such as pre-PR-#58 `"superseded"` overwrites without `status_before_superseded`; omitted from both columns so the before/after comparison stays apples-to-apples, which also explains why the paired `needs_review` baseline starts at 446 rather than the raw 494 count)
- `skipped, text_names_a_supplemental_report_without_an_id`: **19** (under live `INTEGRITY_POLICY=calibrated`, `live_policy.score` routes `LeakageError` records to review, making worst-case queue load `84 + 19 = 103`, still a **-76.9%** reduction from 446)

Staging itself remains on `INTEGRITY_POLICY=handweighted` until explicitly switched.

---

## 7. How each conclusion was reached

1. **Announced corrections need no model.** The old engine linked the cited report in 94 of 141 cases even though the ID
   was written in the text. Reading the ID makes it exact. *Evidence:* `backend/gt_results.csv`; tests in
   `backend/tests/test_integrity_engine.py`.
2. **The 0.762 F1 says nothing about unannounced corrections.** The model and the confidence score both saw the phrase
   that defined the label. *Evidence:* section 3.2.
3. **A fair test needs the announcement hidden.** Hiding it turns the announced pairs into labelled unannounced ones.
   Reviewers found that leftover bold marks and resubmitted copies still gave the label away; both were removed and each
   has a test. *Evidence:* `backend/tests/test_integrity_bench_review_fixes.py`,
   `test_citation_never_reaches_the_model`.
4. **The candidate step is not the weak point; the order and the top-1 limit are.** *Evidence:* section 5.1.
5. **A simple rule sets a high bar.** *Evidence:* section 5.2. Whether the model clears it is the next measurement.
6. **The result describes one operator.** *Evidence:* section 5.3.

---

## 8. Work only Shahmeer does

On 3 December 2026 Shahmeer handed the reserved choices and the protocol to the coding agent. They are fixed in
DEC-20261203-integrity-protocol-2025 and the protocol note. The 50-row and 7-row label checks were done by two blind
AI raters (section 6.4). What still needs him:
- **Read the label-check disagreements and a sample of the raters' answers**
  (`backend/integrity/bench/results/label_audit_2024_M2.json`, with the texts in the git-ignored CSVs). He presents
  them, so he should agree with them.
- **Read 30 model errors** and say what a 3.8B model gets wrong. A written analysis prepared for him is in section 11;
  he checks it against the texts.
- **Present.** The report chapter can be drafted for him, but he must be able to defend every line.

---

## 9. Suggested order of evidence for the presentation

1. The old claim and why it was circular (section 3).
2. What the product does differently now: exact citation links, review that changes the graph (section 4, live demo).
3. The masked benchmark and why it is fair (section 7, points 2 and 3).
4. Stage 1: the order matters and the top-1 limit costs about 8% (section 5.1).
5. The bar: the best rule against the old system and the model on the same pairs (sections 5.2 and 6), then the fitted
   confidence and the queue cut from 446 paired records to 84 (-81.2%, plus 139 explicit Rule R1 links; section 6.8).

Questions to expect: why a masked announced correction stands in for an unannounced one; why masking M2 and not M1
(section 6.7); why one operator; how noisy the
presumed negatives are; why the rule thresholds were chosen on 2023 and 2024 and not 2025.

---

## 10. Reproduce

From `backend/`, with the FAA files in a folder (see `backend/integrity/bench/README.md`):

```bash
python -m integrity.bench.build --raw-dir <faa dir> --year 2024 --masking M2 --out data/processed/integrity_bench
python -m integrity.bench.run candidates --bench data/processed/integrity_bench/bench_2024_M2.jsonl --out integrity/bench/results/candidates_2024_M2.json
python -m integrity.bench.run baselines --bench data/processed/integrity_bench/bench_2024_M2.jsonl --out integrity/bench/results/baselines_2024_M2.json
```

Each result file records the bench file's SHA-256, the git commit and the seed.

---

## 11. What the model gets wrong: 30 errors read (2024, M2, v1)

Source: `backend/data/processed/integrity_bench/model_errors_2024_M2_v1.csv` (git-ignored, with texts). It holds a
seeded draw from the deployed pipeline's errors: 15 missed corrections and 15 false links. The reading below was
**prepared by the coding agent (Claude) for Shahmeer to check against the texts**. Item numbers are rows of that file.
No report text is quoted here.

### 11.1 Missed corrections (15)

| Pattern | Rows | Count | Whose error |
| --- | --- | ---: | --- |
| The model said `supersedes`, but the true prior was not the top candidate (rank 2 to 4), so staging never asked about it | 1, 2, 4, 7, 9 | 5 | Stage 1 (the top-1 rule), not the model |
| The true prior was the top candidate; the new report repeats the prior's complaint and adds the fix and "closed"; the model answered `no_conflict` | 3, 5, 6, 8, 10, 11, 12, 13, 14, 15 | 10 | The model |

- **The ten model misses are one case:** a follow-up that *completes* the earlier report rather than contradicting it.
  - Prompt `v1` defines `supersedes` as an *explicit* replacement. With the announcement masked, a "repeat plus
    resolution" report does not look like one, so the model says there is no conflict.
  - This is the case the draft prompt `v2-unannounced` was written for. It drops "explicit", and on 2024 its recall as
    deployed rises from 75.8% to 86.4% (section 6.3).
  - The text-overlap rule catches these pairs, because the new text contains the old one.
- **A third of the misses are retrieval, not judgement.** Staging scores only its top candidate; section 5.1 puts the
  cost of that limit at about 8% of corrections.

### 11.2 False links (15, all presumed negatives at rank 1)

| Pattern | Rows | Count |
| --- | --- | ---: |
| Sibling findings from one inspection: the same templated text, differing only in a location token (left against right, door 4L against 2L, station or row numbers, seat 18 against 25, inboard against mid track) | 16, 18, 19, 20, 21, 22, 25, 26, 28, 30 | 10 |
| A recurrence or another event weeks to a year later (lavatory door, seat light) | 17, 24 | 2 |
| Looks like a real unannounced correction (the new report repeats an open report and adds the fix), so the label is probably wrong | 23, 27 | 2 |
| Unclear (near-identical battery replacement with differing unit numbers) | 29 | 1 |

- **The dominant failure is location blindness.** Base-maintenance write-ups follow templates, and two findings from
  one check differ by a side, a station or a seat number. A 3.8B model treats near-identical text as the same event.
  - The rule baseline avoids most of these because it also requires the new text to be clearly longer (it adds a
    resolution).
  - Comparing location tokens explicitly is a cheap guard. It is a proposal only: not tried, and not to be tuned on 2025.
- **Two of the 15 "false links" are probably label noise,** the same kind the blind check found (section 6.4). The 2025
  audit, fixed in advance, measures this the same way for every operating point.

### 11.3 In one paragraph (for the report)

On 2024 the small model fails in two systematic ways, not at random:
- It misses corrections that complete an earlier report without saying so, because the staging prompt asks for
  explicit replacement.
- It links sibling findings that share a template but differ in location.

Both are visible in the text and both are caught by simple text rules. That explains why the best rule beats the model
(section 6.1), and why the fitted confidence gains little from the model's label (section 6.2).

---

## 12. Free-text intake: round-trip accuracy (2024)

Source: `backend/integrity/bench/results/intake_roundtrip_2024.json`.

**The run:**
- **Records:** 100 seeded records from the 2024 FAA file (fit and select years only; the command refuses 2025).
- **Rendering:** each record was rendered to text with a fixed template and read back by `phi4-mini` through
  `python -m integrity.intake_eval`.
- **Code:** clean commit `8b14e2b`.
- **Failed model calls:** none.
- **Scoring:** exact match after the validator's normalisation, with a 95% bootstrap interval over records.
- **A best case for pasted reports:** the template states every field in its own sentence, which is easier than real
  free text.

| Field | Accuracy | Field | Accuracy |
| --- | --- | --- | --- |
| RegistryNNumber | 99% [97, 100] | JASCCode | 99% [97, 100] |
| DifficultyDate | 99% [97, 100] | SubmissionDate | 99% [97, 100] |
| AircraftSerialNumber | 98% [95, 100] | AircraftMake | 94% [89, 98] |
| PartCondition | 94% [89, 98] | AircraftModel | 89% [82, 95] |
| PartName | 88% [81, 95] | PartLocation | 67% [57, 76] |
| OperatorControlNumber | 31% [22, 40] | Discrepancy | 25% [17, 34] |

**What it says, in plain words:**
- **The short structured fields read back almost perfectly,** which is what the confirm form needs most: tail,
  dates, JASC code and serial number.
- **The location is often reworded** (67%). The validator marks 25 of the 100 location values "ambiguous", so the
  form flags most of them for the user.
- **The report's own control number is usually left out** (69 of 100 "missing").
- **The discrepancy text rarely comes back word for word** (25% exact). Exact match is a harsh test for a long
  sentence, and a paraphrase counts as wrong. The confirm form shows the text for the user to correct.
- **The form stores** tail, date, part, condition, location, JASC code and discrepancy. The other fields are shown
  but not stored (section 4, WP-A6).

---

## 13. The calibrated policy in the live engine

Decided by Shahmeer on 4 December 2026 ([DEC-20261204-integrity-december-decisions](../../../knowledge/decisions/DEC-20261204-integrity-december-decisions.md)).

How the setting works:
- The engine runs the pre-registered model and the `alpha_0.03` thresholds when `INTEGRITY_POLICY=calibrated` is set.
- The default, `handweighted`, keeps staging as it was.
- The engine refuses a model file whose hash differs from the protocol.

Two rules stay in front of the policy: a pair the screen keeps from the model is no action, and a split model vote goes
to a person. Their cost was measured on the 2024 select year, on the top-candidate pairs staging scores. 2025 was not
opened again.

Source: `backend/integrity/bench/results/live_check_2024_M2.json`, from clean commit `de6229b`, n = 761 pairs.

| Primary point, 2024 | As tested | As the engine runs it |
| --- | --- | --- |
| Linked automatically | 175 | 175 |
| Sent to review | 170 | 171 |
| No action | 416 | 415 |
| Wrong among automatic links | 3.4% [1.1, 6.7] | 3.4% [1.1, 6.7] |
| False-link rate | 1.5% [0.5, 3.0] | 1.5% [0.5, 3.0] |
| Review load | 22.3% [19.6, 25.1] | 22.5% [19.7, 25.2] |
| True corrections dismissed | 42 of 364 | 42 of 364 |

The two rules moved 3 pairs, all negatives:
- the screen moved 1 from review to no action;
- vote splits moved 2 from no action to review.

No true correction moved. So the engine runs the tested policy, with a negligible difference.

A draft third rule was dropped. It refused to link when the model's label was not a supersession. On 2024 it would
have moved 29 true corrections from automatic links to review and blocked no wrong link (`rejected_rule_no_link_against_model_label`
in the same file). The fitted score is right where the model's label is wrong, which fits section 6.2: the label adds
little.

Operational status:
- The staging dry-run re-triage table is now recorded in section 6.8 (`backend/integrity/bench/results/retriage_staging_20261207.txt`).
- Staging stays on `INTEGRITY_POLICY=handweighted` (default) until `INTEGRITY_POLICY=calibrated` is switched on in staging for live demo operation.
