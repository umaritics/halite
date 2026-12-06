# Record Integrity: report chapter draft

> **Draft prepared by the coding agent (Claude) for Shahmeer Atif, 3 December 2026.**
> - **Make it your own.** Rewrite it in your own words before submission, and check every number against the file
>   named beside it. The panel will ask you to explain, justify and modify any of it.
> - **The figures** are in `docs/work/shahmeer/figures/`. The evidence log (`RECORD_INTEGRITY_EVIDENCE.md`) is the
>   source for every number here; its section numbers are given in brackets.
> - **Disclosure:** the label checks were done by AI raters (two Claude models), not by people. Say so wherever you use
>   them.

---

## 1. Problem and question

Maintenance records are only useful if the latest word on each defect can be found. Some FAA Service Difficulty Reports
correct an earlier report on the same aircraft:
- **Announced:** the report says "SUPPLEMENTAL REPORT FOR (id)", so linking it needs no model.
- **Unannounced:** the report says nothing. Finding these is the research problem.

> **Research question.** With a 3.8B local model, how much of the correction workload can be decided automatically at
> a stated false-link rate, and does a fitted confidence beat the hand-weighted score? [1]

## 2. Why the earlier evaluation could not be used [3]

The Mid-I evaluation reported F1 0.762. It cannot serve as the baseline, for five reasons:
1. The model was shown the answer: the citation phrase sat inside the 800 characters sent to it in 431 of 432 citing
   reports.
2. It used a different, much larger model.
3. Its screen threshold was tuned on its own test pairs.
4. Its pair-level figures were hard-coded.
5. Its pairs came from 2025, which this work keeps as the held-out test year.

A code audit also found ten defects (D1 to D10):
- **Fixed:** the cited id was never read (D1), and review decisions did not change the graph (D5 to D7).
- **Left in place on purpose:** the deployed confidence's flaws (D2 to D4, D8), so that they could be measured.

## 3. What the product does now [4]

- A report that names an earlier report is linked to *that* report, with no model call (rule R1).
- **Accept** creates the link under the reviewer's name. **Reject** removes it, and the pair is never proposed again.
  Both decisions are audited, and re-running analysis cannot overwrite a person.
- A paginated review workbench opens a proposal without calling the model.
- New screens:
  - an integrity dashboard (reliability and risk-coverage);
  - fleet insights, labelled "descriptive, not a prediction";
  - an open-cases list (reports that promised a supplemental that never came);
  - free-text and .txt intake with per-field checks (PDF upload dropped when pypdf was removed in dependency cleanup).

## 4. Method: a citation-masked benchmark [5, 6, 7]

- **Pairs.** Every announced correction is a free label. The builder hides the announcement (masking M2 also removes
  the "will be submitted" sentence and the OPEN and CLOSED markers) and asks what staging would ask of an unannounced
  correction. Each true pair has two kinds of negatives:
  - *hard negatives*: other candidates on the same aircraft;
  - *presumed negatives*: a report with no citation, paired with its top candidate.
- **Years.** 2023 fits, 2024 selects, and 2025 tests. 2025 is opened once, under a protocol written and merged first
  (`PROTOCOL_2025.md`, enforced in code by `integrity.heldout`).
- **Systems compared on the same pairs:**
  1. the deployed pipeline (top candidate, text screen, then `phi4-mini`'s label);
  2. the old hand-weighted score, routed exactly as staging routes it;
  3. the best no-model rule;
  4. a confidence fitted by L2 logistic regression on text features and the model's label.
- **Policy.** A risk-bounded policy auto-accepts above `t_high`, dismisses below `t_low` and sends the rest to a
  person. Both thresholds were frozen from 2024.
- **Statistics.** Intervals are 95% bootstraps clustered by new report. The wrong-link share of auto-accepted links
  also gets a one-sided Clopper-Pearson upper bound.

## 5. Results

### 5.1 The model against simple rules (Figure `systems_2024.svg`, `systems_2025.svg`)

| 2025 held-out test | Precision | Recall | False-link rate |
| --- | --- | --- | --- |
| Deployed pipeline (model) | 62.9% [56.0, 70.2] | 80.9% [74.7, 86.9] | 20.7% [16.3, 25.2] |
| Best rule, top candidate | 96.6% [93.5, 99.3] | 91.7% [87.3, 95.7] | 1.4% [0.3, 2.6] |

**On data it never saw, a frozen text rule beats the 3.8B model on every measure,** with no overlap between the
intervals. 2024 predicted this (96.2%, 88.9% and 1.6% for the rule against 65.4%, 75.8% and 17.8% for the pipeline)
[6.1, 6.6].

**Why the model fails** (30 errors read, 2024) [11]:
- 10 of the 15 corrections it missed are follow-ups that complete an earlier report without contradicting it. The
  staging prompt asks for *explicit* replacement.
- 10 of the 15 false links are sibling findings from one inspection that differ only in location: left against right,
  or one station number against another.
- A draft prompt without the word "explicit" raised 2024 recall from 75.8% to 86.4%, with no measurable change in
  false links [6.3]. It was not adopted on staging.

### 5.2 A fitted confidence against the hand-weighted score (Figure `reliability_2024.svg`, `reliability_2025.svg`)

On 2025 rank-1 pairs, the only pairs staging scores:

| Measure | Fitted | Hand-weighted |
| --- | --- | --- |
| Calibration error | 4.6% [3.8, 6.9] | 33.5% [28.8, 39.2] |
| Brier score | 0.032 [0.019, 0.048] | 0.359 [0.333, 0.385] |

- **The fitted score means what it says.** The old score does not: its pairs above 0.7 contain almost no true
  corrections.
- **Ablation (2024):** the model's label adds nothing beyond noise to the text features (log loss −0.009
  [−0.020, +0.002]) [6.2].

### 5.3 How much can be decided automatically (Figure `risk_coverage_2024.svg`, `risk_coverage_2025.svg`)

At the frozen primary operating point (`alpha` 0.03), on 2025 [6.6]:
- 75 of 520 pairs were auto-accepted, 368 dismissed and 77 (14.8%) sent to a person.
- 3 of the 75 automatic links are wrong by the benchmark's labels: 4.0%, one-sided upper bound 10.01%.
- The false-link rate over all negatives is 0.8%.
- **The cost of the dismissals** (exploratory, not pre-registered): 16 of the 368 dismissed pairs are true corrections.
  That is 4.3% of those dismissed, within `beta` 0.05, but it is 10.2% of all true corrections, dismissed without a
  person seeing them.
- **This is a marginal failure by the protocol's own rule.** The protocol named an upper bound above 10% as counting
  against the method. The reason is the small number of automatic links, not a high error rate.
- **The pre-registered blind audit:** two raters, agreement 52 of 52, found all 3 "wrong" links to be real
  unannounced corrections. Audited, the share is 0 of 75 (upper bound 3.9%). This is reported as a secondary result,
  because relabelling only what the model flagged would flatter it. The random 50 put label noise at about 4% (2% in
  2024) [6.4, 6.6].

### 5.4 Answer to the research question

1. **Decided automatically:** about 85% of the correction workload, with a measured false-link rate below 1% and a
   wrong-link share of 4% among automatic links (0% after the audit). The price is that about one true correction in
   ten is dismissed. Lowering `t_low` trades review load for fewer missed corrections; that is the policy's other dial. However, the 3.8B model's label is not what
   makes this work. The text features and simple rules carry it.
2. **The fitted confidence:** yes, it beats the hand-weighted score, by a wide margin, on held-out data.

## 6. Threats to validity

- **One operator.** Every announcement in 2023 to 2025 comes from operator AALA.
- **Masked announced corrections stand in for unannounced ones.** They may differ in ways masking cannot remove.
- **The result depends on how much is masked.** On 2024, the lighter masking M1 leaves wording that gives the label
  away. Under M1 the model's recall rises above the rule's (90.2% against 82.1%), with the same false links. The
  pre-registered M2 removes that wording (evidence log section 6.7).
- **Presumed negatives are presumed.** Noise is about 2 to 4%, concentrated where the model is most confident, and the
  labels were checked by AI raters.
- **The wrong-link bound rests on 75 automatic links.**
- **The rule's thresholds were chosen by reading 2023 and 2024,** so 2025 is the only fair test of them, and it was run
  once.
- **Staging is unchanged by default.** The engine runs the tested policy only when `INTEGRITY_POLICY=calibrated` is
  set. On 2024 it then matches the tested policy except for 3 negatives (evidence log section 13). The staging queue
  before and after is measured by a dry run on the VM.

## 7. Next steps

- **Ship the rule and the fitted confidence on staging.** Drop the model's label from the decision, or keep it as a
  feature only.
- **Tighten the policy bound** with more held-out data, or with audited labels fixed in advance as primary in the next
  protocol.
- **Add a location-token guard** against sibling findings (proposal only).
- **Classify the top three candidates:** about 8% of corrections are lost by classifying only the first [5.1].
- **Run a human reviewer-agreement study** with the WP-A8 tool: 60 queue items, Cohen's kappa.

## Figures

All are generated from committed files by `python -m integrity.bench.figures` (see `figures/index.md`). Each figure has
a table beside it with every plotted value and its source.
