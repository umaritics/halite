# Citation-masked benchmark

Owner: Shahmeer (Record Integrity). Design and reasons:
[DEC-20261124-integrity-masked-benchmark](../../../knowledge/decisions/DEC-20261124-integrity-masked-benchmark.md).

## What it is

- Some FAA reports correct an earlier report and say so ("SUPPLEMENTAL REPORT FOR (id)"). Each one is a free label.
- The builder hides that announcement, then asks what staging would ask of an unannounced correction.
- Stage 1 (no model): is the true earlier report among the candidates, and at what rank?
- Stage 2 (the model): does the model call the pair `supersedes` or `partial_supersedes`?
- Two maskings are built. M1 removes the citation. M2 also removes the "will be submitted" sentence and the OPEN and CLOSED markers.
- Scope: in 2023 and 2024 every report that carries the announcement comes from one operator (ids starting `AALA`).
  The benchmark therefore describes that operator's reports. Presumed negatives are drawn from the same operator.

## Rules

- 2023 is the fit year. 2024 is the select year. 2025 is the test year.
- 2025 is touched once per method version, and only with `--unlock-test "<reason>"`. Every opening is logged.
- Nothing is tuned on 2025. No threshold, prompt, ordering or cut-off is chosen by looking at a 2025 number.
- The 2025 file is kept out of the working folder (see below), so a build of 2023 or 2024 cannot read it.
- Every number comes out of a run into a result file. Nothing is typed in by hand.
- Run all commands from `backend/`.

## 1. Get the FAA files

The source is public. The URL pattern is in `docs/plan/CONTRACTS.md` section 4.4:
`https://external.apic4e.faa.gov/sdrs/retrieve/SDR-{year}.csv`.

```bash
mkdir -p data/raw/faa
curl -fL -o data/raw/faa/SDR-2023.csv https://external.apic4e.faa.gov/sdrs/retrieve/SDR-2023.csv
curl -fL -o data/raw/faa/SDR-2024.csv https://external.apic4e.faa.gov/sdrs/retrieve/SDR-2024.csv
```

`data/raw/` is git-ignored. Files may also be gzipped (`SDR-2023.csv.gz`).
A build of year N reads the file of year N and of every earlier year present, because earlier years are history.
It never reads a later year.

The held-out 2025 file goes outside the repository and outside `data/raw/faa`:

```bash
mkdir -p ~/halite-heldout/faa
curl -fL -o ~/halite-heldout/faa/SDR-2025.csv https://external.apic4e.faa.gov/sdrs/retrieve/SDR-2025.csv
```

Do not build or run it before the protocol note exists (see "What has NOT been done" in the decision note).
Record its SHA-256 when you download it, so a later run can show it used the same file.
A 2025 build needs the 2023 and 2024 files beside it, so copy or link them into a folder at run time only.

## 2. Build a bench

```bash
python -m integrity.bench.build --raw-dir data/raw/faa --year 2023 --masking M2 --out data/processed/integrity_bench
python -m integrity.bench.build --raw-dir data/raw/faa --year 2023 --masking M1 --out data/processed/integrity_bench
python -m integrity.bench.build --raw-dir data/raw/faa --year 2024 --masking M2 --out data/processed/integrity_bench
python -m integrity.bench.build --raw-dir data/raw/faa --year 2024 --masking M1 --out data/processed/integrity_bench
```

Options: `--negatives` (default: as many presumed negatives as positives), `--hard-per-positive` (default 2),
`--history-limit` (default 200, the deployed cap; 0 means no cap), `--seed` (default 20261124).
Building 2025 is refused unless `--unlock-test "<reason>"` is given.
The build stops with an error if any masked text still holds a citation, a cited id, an emphasis mark or (M2) a status marker.

## 3. Run stage 1 (no model)

```bash
python -m integrity.bench.run candidates \
  --bench data/processed/integrity_bench/bench_2024_M2.jsonl \
  --out integrity/bench/results/candidates_2024_M2.json
```

It prints hit rates per ordering and writes the result file. It needs no model and takes seconds.

## 3b. Run the no-model baselines

```bash
python -m integrity.bench.run baselines \
  --bench data/processed/integrity_bench/bench_2024_M2.jsonl \
  --out integrity/bench/results/baselines_2024_M2.json
```

It scores the fixed rules in `BASELINE_RULES` (text overlap, same occurrence date, length) on every pair and as staging
would apply them (top candidate only). These are the bar the model must clear. The thresholds were chosen on 2023 and
2024 and are frozen in the code.

## 4. Run stage 2 (the model)

Stage 2 needs a running OpenAI-compatible endpoint. Staging uses `phi4-mini` through Ollama
(see `docs/local-llm-staging.md`). Pull the model first (`ollama pull phi4-mini`).

Time a few pairs first. This writes nothing:

```bash
python -m integrity.bench.run classify \
  --bench data/processed/integrity_bench/bench_2024_M2.jsonl \
  --model phi4-mini --base-url http://localhost:11434/v1 \
  --prompt v1 --mode cascade --predictions data/processed/integrity_bench/predictions \
  --time-first 20
```

Then the full run:

```bash
python -m integrity.bench.run classify \
  --bench data/processed/integrity_bench/bench_2024_M2.jsonl \
  --model phi4-mini --base-url http://localhost:11434/v1 \
  --prompt v1 --mode cascade --predictions data/processed/integrity_bench/predictions \
  --out integrity/bench/results/classify_2024_M2_phi4-mini_v1.json
```

- `--prompt` is `v1` (the staging prompt) or `v2-unannounced` (a draft, benchmark only).
- `--mode` is `cascade` (as deployed: a screen, then two votes, five on disagreement) or `legacy` (`--passes` votes, default 5).
- `--limit N` classifies N pairs drawn by seeded shuffle.
- `--api-key-env` names the variable holding the key (default `OPENAI_COMPAT_API_KEY`; a local Ollama needs none).
- A run that stops can be started again with the same command. Finished pairs are kept and skipped.
- A predictions file is tied to its bench, model, endpoint, prompt, mode and pass count. Changing any of them needs a new `--predictions` directory.
- A model failure on one pair is listed under `errors` and retried on the next run.

## 5. Draw model errors for reading (no model)

Shahmeer reads 30 model errors himself. This writes them, with the reports as they were filed:

```bash
python -m integrity.bench.errors \
  --bench data/processed/integrity_bench/bench_2024_M2.jsonl \
  --predictions data/processed/integrity_bench/predictions/bench_2024_M2__phi4-mini__v1__cascade.jsonl \
  --raw-dir data/raw/faa --out data/processed/integrity_bench/model_errors_2024_M2_v1.csv
```

- The errors are those of the system as staging runs it (`deployed_end_to_end`): true corrections it misses and
  links it makes to a wrong report.
- 30 are drawn by seeded draw, half of each kind where both have enough. The CSV says how many of each exist.
- Each row holds the ids, the true label, the model's label and votes, the screen score, the rank, the unmasked texts
  from the FAA files, and an empty `reader_notes` column.
- The CSV holds report text, so it stays under `data/processed/` (git-ignored). It refuses the 2025 split.

## 6. Fit the confidence and choose the policy (no model calls)

Needs the 2023 and 2024 predictions of the same model and prompt. From `backend/`:

```bash
python -m integrity.calibrate --fit-bench data/processed/integrity_bench/bench_2023_M2.jsonl \
  --fit-predictions data/processed/integrity_bench/predictions/bench_2023_M2__phi4-mini__v1__cascade.jsonl \
  --select-bench data/processed/integrity_bench/bench_2024_M2.jsonl \
  --select-predictions data/processed/integrity_bench/predictions/bench_2024_M2__phi4-mini__v1__cascade.jsonl \
  --version integrity-logreg-v1 --out-dir integrity/bench/results
python -m integrity.policy --model integrity/bench/results/integrity-logreg-v1.json \
  --bench data/processed/integrity_bench/bench_2024_M2.jsonl \
  --predictions data/processed/integrity_bench/predictions/bench_2024_M2__phi4-mini__v1__cascade.jsonl \
  --alpha 0.02 --beta 0.05 --out integrity/bench/results/policy_2024_M2.json
```

`alpha` and `beta` are proposals; Shahmeer decides them. Both commands refuse the 2025 split. See
[DEC-20261202-integrity-calibration](../../../knowledge/decisions/DEC-20261202-integrity-calibration.md).

## 7. The 2025 held-out test (once, after the protocol)

The protocol is fixed in advance: [`docs/work/shahmeer/PROTOCOL_2025.md`](../../../docs/work/shahmeer/PROTOCOL_2025.md)
and `protocol_2025.json` beside this README. `integrity.heldout` refuses unless that file is committed, unchanged and on
`origin/main`, and unless the model file, masking, prompt and the 2025 file's hash all match it. Run from a clean
checkout of `origin/main` so every result names a clean commit. From `backend/`:

```bash
REASON="protocol-2025-v1: the one pre-registered run"
RAW=$(mktemp -d)   # the 2025 file joins the earlier years only for this run
ln -s /path/to/SDR-2023.csv /path/to/SDR-2024.csv /path/to/heldout/SDR-2025.csv "$RAW"/
shasum -a 256 "$RAW"/SDR-2025.csv   # must equal heldout_source_sha256 in protocol_2025.json
python -m integrity.bench.build --raw-dir "$RAW" --year 2025 --masking M2 --out data/processed/integrity_bench --unlock-test "$REASON"
python -m integrity.bench.run candidates --bench data/processed/integrity_bench/bench_2025_M2.jsonl \
  --out integrity/bench/results/candidates_2025_M2.json --unlock-test "$REASON"
python -m integrity.bench.run baselines --bench data/processed/integrity_bench/bench_2025_M2.jsonl \
  --out integrity/bench/results/baselines_2025_M2.json --unlock-test "$REASON"
python -m integrity.bench.run classify --bench data/processed/integrity_bench/bench_2025_M2.jsonl --model phi4-mini \
  --base-url http://localhost:11434/v1 --prompt v1 --mode cascade --predictions data/processed/integrity_bench/predictions \
  --out integrity/bench/results/classify_2025_M2_phi4-mini_v1.json --unlock-test "$REASON"
python -m integrity.heldout --protocol integrity/bench/protocol_2025.json \
  --bench data/processed/integrity_bench/bench_2025_M2.jsonl \
  --predictions data/processed/integrity_bench/predictions/bench_2025_M2__phi4-mini__v1__cascade.jsonl \
  --out integrity/bench/results/heldout_2025_M2.json --unlock-test "$REASON"
# secondary: the draft prompt, deployed pipeline only
python -m integrity.bench.run classify --bench data/processed/integrity_bench/bench_2025_M2.jsonl --model phi4-mini \
  --base-url http://localhost:11434/v1 --prompt v2-unannounced --mode cascade \
  --predictions data/processed/integrity_bench/predictions \
  --out integrity/bench/results/classify_2025_M2_phi4-mini_v2-unannounced.json --unlock-test "$REASON-v2"
```

Each classify run takes about 2 to 4 hours on a quiet laptop and resumes if stopped. A technical failure is resumed
with the same command; nothing is re-run because of a result. The label audit then labels, blind, the pair ids listed
in `heldout_2025_M2.json` (`auto_accepted_presumed_negatives` per operating point, and `audit_random_sample`) with
[`LABEL_RUBRIC.md`](../../../docs/work/shahmeer/LABEL_RUBRIC.md).

## Reviewer agreement

Two reviewers label the same sample of queue items, then Cohen's kappa says how far they agree (guide 4.12 item 4).
No model is called. Run from `backend/`:

```bash
python -m integrity.agreement export --out-csv data/processed/integrity_review/review_items.csv --key data/processed/integrity_review/review_key.json --n 60 --seed 20261203
python -m integrity.agreement kappa --a labels_a.csv --b labels_b.csv --out data/processed/integrity_review/kappa.json --key data/processed/integrity_review/review_key.json
```

- `export` takes a seeded random sample (not the top of the priority order) of the records awaiting review and
  writes one CSV for the reviewers, without the model's score, label or confidence, and a key JSON for the analyst
  (item to record ids, stored score, label and method, seed, time, git commit). It reads the in-memory graph unless
  `--allow-neo4j` is given, and prints which graph before it connects. Fewer than `--n` waiting means all are exported.
- Each reviewer fills the `label` column with `accept`, `reject` or `unsure` and returns a CSV with `item` and `label`.
  A bad label, a missing label or a repeated item is refused by name.
- `kappa` uses the items both files label and writes n, observed and expected agreement, kappa (null with a reason
  when expected agreement is 1), the 3x3 confusion matrix and a 95% bootstrap interval (1000 resamples, seeded), plus
  the files' SHA-256 and the git commit. With `--key` it also writes `<out>_adjudication.csv` of the disagreements.
- The exported CSVs hold report text. Keep them out of git: the default paths sit under
  `backend/data/processed/integrity_review/`, which is git-ignored.

## What each file holds

| File | Holds |
| --- | --- |
| `bench_<year>_<masking>.jsonl` | One pair per line: the masked new and prior records, `kind` (`positive`, `hard_negative`, `presumed_negative`), label, ranks of the true prior under each ordering, text-overlap features. |
| `bench_<year>_<masking>.manifest.json` | Counts, source file hashes, rejected citations, operator mix, the options used, positives hidden by the history cap, the unlock reason. |
| `presumed_negatives_check_<year>_<masking>.csv` | 50 of the presumed negatives that are in that bench file, unmasked, with an empty `is_really_a_correction` column for a human to fill in. The share marked as real corrections estimates the label noise of the pairs the benchmark scores. |
| `candidates_<year>_<masking>.json` | Stage 1. Hit rates at 1, 3, 5 and anywhere with 95% bootstrap intervals, for three orderings (`legacy`, `containment`, `submission_gap`) and three rank sets (`ranks`, `ranks_ignoring_chain`, `ranks_capped`); share of true priors that are not candidates; candidate counts; metadata (file hashes, git commit, dirty flag, seed). |
| `baselines_<year>_<masking>.json` | No-model rules: precision, recall, F1, false-link rate (also by kind of negative), each on every pair and top candidate only. |
| `classify_<year>_<masking>_<model>_<prompt>.json` | Stage 2. Three systems and the old hand-weighted baseline (below): precision, recall, F1, false-link rate (also split by hard and presumed negatives), confusion, parse-failure rate, seconds and model calls per pair. Intervals are 95% bootstrap. |
| `<bench stem>__<model>__<prompt>__<mode>.jsonl` and `.config.json` | Resumable predictions: ids, labels, every vote, the pair's place in the candidate order, timings and tokens, never report text; and the configuration that made them. |
| `model_errors_<year>_<masking>_<prompt>.csv` | 30 drawn errors of the deployed system with unmasked texts, for a person to read (git-ignored). |
| `test_split_log.jsonl` | One line per opening of the 2025 split: file, model, prompt, reason, git commit, time. |

The three systems in a stage 2 result, all computed from the same stored model answers:

| System | What it answers |
| --- | --- |
| `model` | How good is the model's label on every pair, if every pair were shown to it? |
| `cascade_as_deployed` | The same, but a pair below the screen threshold is a "no" with no model call, as staging does. |
| `deployed_end_to_end` | What staging would really have done: only the first candidate in its order reaches the model (defect D8), then the screen. A true prior that is not first is a miss. |

The result also holds `handweighted_v0`, the old baseline: each pair routed into link, review or no action exactly as
`process_record` routes it today, with the hand-weighted score and the 0.50 threshold. `as_deployed` uses the top
candidate only and the screen; `every_pair` does not. It reports corrections linked, sent to review and dropped, the
false-link rate and the share of links that are wrong. A test checks it against `process_record` itself.

The first two assume every pair reaches the model (`assumes_every_pair_reaches_the_model: true`), so they do not count
stage 1 misses against recall. `deployed_end_to_end` does. When the first candidate is a sibling in the same citation
chain, that sibling is not in the benchmark, so its outcome is unknown and the true prior behind it counts as missed.

Intervals resample new reports, not single pairs: a positive and its hard negatives share the new report's text.

## What is committed and what is not

Committed:

- the code in this folder and its tests (`backend/tests/test_integrity_bench_*.py`);
- the result files in `results/` (`candidates_*.json`, later `classify_*.json`).

Not committed:

- the FAA files (`backend/data/raw/` and `backend/data/processed/` are git-ignored);
- the bench files, manifests, hand-check CSVs and predictions, which sit under `backend/data/processed/integrity_bench/`;
- the 2025 FAA file, which is kept outside the repository.

A result file names its bench by SHA-256, so a bench can be rebuilt and checked against it.
The bench is deterministic for a given seed and set of source files.

## Report figures

Figures for the report chapter are drawn from the committed result files only (no model, no bench files, no 2025
data unless its result files are committed). From `backend/`:

```bash
python -m integrity.bench.figures --results integrity/bench/results --out ../docs/work/shahmeer/figures
```

Each figure is an `.svg` plus an `.md` holding the plotted values with intervals and the source path of every row;
`index.md` lists them. A figure whose result file is missing (the 2025 ones, `heldout_2025_M2.json`, the M1 run) is
skipped and listed there; rerun the command once the file is committed.

## Tests

```bash
python -m pytest tests/test_integrity_bench_*.py tests/test_integrity_candidates.py tests/test_integrity_classify.py
```

`test_citation_never_reaches_the_model` fails if "SUPPLEMENTAL REPORT FOR", a cited id or (M2) "WILL BE SUBMITTED"
reaches the model. `check_no_leaks` runs before any model call and raises `LeakageError` on a leaked text.
