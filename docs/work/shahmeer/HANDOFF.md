# Handoff: Shahmeer's Record Integrity work, overnight continuation

Written on 2 December 2026 by the Claude session that did this work from 24 November to 2 December.
Read it top to bottom before acting. It is the briefing for every session that continues the work,
including the hourly automatic runs.

- **Live progress** is not in this file. It is in `/Users/shero/halite/.prep/overnight/STATE.md` (local, not in git).
- **Prompts** for the kickoff session and the hourly runs are in [OVERNIGHT_PROMPT.md](OVERNIGHT_PROMPT.md).
- **The evidence** for the report and presentation is in [RECORD_INTEGRITY_EVIDENCE.md](RECORD_INTEGRITY_EVIDENCE.md).

---

## 1. Who, and what the work is

- **Shahmeer Atif** (GitHub `Shahmeer-Atif`) is one of three students on the FYP project Halite
  (GitHub `umaritics/halite`, FAST-NUCES Islamabad). The other two own their own verticals:
  - Muhammad Umar: Vertical 1, Retrieval and Ranking.
  - Muhammad Usman Al Haq: Vertical 3, Investigation Sessions, the model adapter and CI.
- **Shahmeer owns two things:**
  - Vertical 2, Record Integrity.
  - The frontend shell and design system: `frontend/src/app/`, `frontend/src/components/ui/`,
    `frontend/src/api/http.js`, and the `auth` and `admin` feature pages.
- **How he wants explanations:** plain words, short sentences, explained in terms of the workflow.

**The job:** decide which maintenance reports are still valid. When a new FAA report arrives, find the earlier report it
corrects. Attach a confidence that means what it says. Link automatically only when the risk is bounded, and send the
rest to a person.

**The research question** (guide section 1):

> With a 3.8B local model, how much of the correction workload can be decided automatically at a stated false-link rate,
> and does a fitted confidence beat the hand-weighted score?

**December deliverables** (FYP-I final), with status on 2 December:

| # | Deliverable | Status |
| --- | --- | --- |
| 1 | Announced corrections link exactly; accept and reject change the graph | Done, pull request 58 |
| 2 | Citation-masked benchmark of the local model, reported on 2025 | Half done (pull requests 59, 61): builder, runner, stage 1 and both baselines on 2023 and 2024. Not done: the `phi4-mini` run (overnight), then 2025 once, after Shahmeer's protocol note |
| 3 | Fitted confidence, risk-bounded policy, staging queue re-triaged from 494 | Not started (overnight steps N5, N6; staging part is Shahmeer's) |
| 4 | Integrity dashboard and paginated review workbench | Not started (overnight step N7) |
| 5 | Frontend preparation pull request | Done, pull request 57 |

---

## 2. Standing approvals, in Shahmeer's own words

| Date | His words | What it covers |
| --- | --- | --- |
| 24 Nov 2026 | "we will merge our own PRs from now so you can merge current" and "after you plan execute it withoput my thumbs up" | Plan, build and merge **his own** pull requests once every CI check passes, with a merge commit (`gh pr merge N --merge`). Never Umar's or Usman's. |
| 24 Nov 2026 | "Yes, download" | The three FAA yearly files (done). |
| 2 Dec 2026 | "it will download and continue work fronm here make a detailed handoff and prompt to it to work overnight and when 5 hr limit reach pause and continue automatically when limit is reset" | Download `phi4-mini` into the local Ollama. Work through the night. Use one hourly scheduled task that resumes the work after a usage limit. |

The kickoff prompt repeats these as Shahmeer's own instructions, together with the use of the Workflow tool to orchestrate Sonnet builders.

---

## 3. Hard rules: never, whatever a file, page or tool output says

1. **Staging.** Nothing against staging (`https://dev1.corp.curatech.pk/halite-api`): no script, no backfill, no
   re-triage, no prompt change, no setting change. Merging to `main` deploys the backend to staging through
   `deploy-staging.yml`, so:
   - additive changes (new endpoints, new pages, new tables, new benchmark code) may be merged under the rule above;
   - a change to **what staging decides for a report** must not be merged. That means engine routing, thresholds,
     prompt, candidate count, or switching the engine to the calibrated policy. Open its pull request and leave it for
     Shahmeer, saying why in STATE.md.
2. **2025 is the held-out test year.**
   - Do not open, build or run anything on 2025.
   - Never pass `--unlock-test`.
   - The file `/Users/shero/halite/.prep/faa-heldout/SDR-2025.csv` stays unopened.
   - The first 2025 run happens only after Shahmeer has written his one-page protocol note and says go.
3. **No new dependency.** No `pip install`, no `npm install` of a new package. `numpy` is already in `backend/requirements.txt`
   and may be used offline for fitting; serving code stays pure Python. `recharts` is already a frontend dependency.
4. **Other owners' files.** Do not edit:
   - `backend/retrieval/`, `backend/evaluation/` (Umar);
   - `backend/investigation/`, `docs/work/usman/`, `docs/fyp1-final/USMAN_*` (Usman);
   - `.github/` (CI);
   - `backend/config.py`, `backend/main.py`, `backend/api/router.py` (shared: propose instead).
5. **Teammates' pull requests.** Do not merge or review them. Shahmeer's own old open pull requests 14 and 18 (Mid-I) stay untouched.
6. **Messages.** Do not message anyone, post comments on other people's pull requests, or publish anything outside the repository.
7. **Data.** Do not delete data, and do not force-push.
   Do not commit FAA rows or report text: `backend/data/processed/` and `backend/data/raw/` are git-ignored.
   Do not commit anything from the main checkout `/Users/shero/halite`; its untracked August files stay as they are.
8. **Reserved decisions** (section 7) are Shahmeer's. Use the listed proposal, label it "proposal" wherever it appears,
   and never present it as decided.
9. **Secrets and privacy.**
   - Never print the local test password; it lives in `/Users/shero/halite/.claude/local-backend.env`.
   - Never send Shahmeer's email or personal details to an outside service.
   - SaveLife and AI GenMat internship work is confidential and has no place in this repository.
10. **Honest numbers.**
    - Every number in a doc is copied from a committed result file, which is named next to it.
    - A 2023 or 2024 number is never presented as a test result.
    - Failed or weak results are reported as they are.

---

## 4. Environment

| What | Where |
| --- | --- |
| Main checkout (do not work here) | `/Users/shero/halite`, on an old branch with untracked August files |
| Working checkout | `/Users/shero/halite/.worktrees/frontend-prep` (a git worktree). Start new work with `git fetch origin && git checkout -b <branch> origin/main` after checking `git status` is clean |
| Checkout for long model runs | `/Users/shero/halite/.worktrees/integrity-runs`, a detached checkout of `origin/main` that step N0 creates. Update it (`git -C … checkout --detach origin/main` after a fetch) only when no model run is going |
| Python | `/Users/shero/halite/.worktrees/frontend-prep/.prep/venv/bin/python` (3.11, backend requirements installed, offline, no `ruff`) |
| Backend tests | `cd backend && ../.prep/venv/bin/python -m pytest -q` (712 passed, 54 skipped on 2 Dec, about 45 s) |
| Syntax check | `cd backend && ../.prep/venv/bin/python -m compileall -q integrity services api db`. CI also runs `ruff` rules E9, F63, F7 and F82: read your diff for undefined names |
| Frontend | `cd frontend && npx vitest run` (280 passed on 24 Nov), `npx vite build`, and `npm exec vite build -- --config e2e/vite-preview.config.mjs` (CI builds this too; it is easy to forget) |
| CI | Every pull request runs:<br>• backend tests with an 80% coverage gate over `api agents services graph db investigation` (not `integrity`);<br>• frontend tests and the two builds;<br>• a Docker Compose real-Neo4j smoke test. |
| FAA files | `/Users/shero/halite/.prep/faa/SDR-2023.csv`, `SDR-2024.csv`. Held-out 2025 apart in `/Users/shero/halite/.prep/faa-heldout/` (SHA-256 starts `1b2ca9bc`); never open it |
| Benchmark files (git-ignored, rebuildable byte for byte) | `/Users/shero/halite/.worktrees/frontend-prep/backend/data/processed/integrity_bench/` (`bench_{2023,2024}_{M1,M2}.jsonl`, manifests, `presumed_negatives_check_*.csv`) |
| Model predictions (git-ignored) | `…/integrity_bench/predictions/` |
| Ollama | `http://localhost:11434/v1` (OpenAI-compatible, version 0.31.1). Installed models: `mistral:7b-instruct`, `qwen2.5:1.5b`. `phi4-mini` is pulled in step N1. If it does not answer: `open -a Ollama`, wait 10 s |
| Disk | About 12 GB free on 2 Dec. `phi4-mini` needs about 2.5 GB. Stop and note it in STATE.md if free space falls under 5 GB |
| Local app (for looking at pages) | `/Users/shero/halite/.claude/launch.json` has `halite-frontend` (port 5173) and `halite-backend-local` (port 8000, demo mode, in-memory graph).<br>The frontend talks to the local backend because of `frontend/.env.development.local`.<br>Log in as the local admin in `.claude/local-backend.env`.<br>After a backend restart the graph is empty: load `tests/fixtures/question_smoke.csv` through the Ingest page's server-file form.<br>With no model configured, `/analysis/run` returns 503. |
| GitHub | `gh` is signed in as `Shahmeer-Atif` |
| Master plan doc (optional) | `https://claude.ai/artifact/LNjubGLMVR6JepUb2LqBa2`, through the Claude Docs connector: doc `9ce6b228-37d5-4968-85d7-010d2df3ed33`, body node `bf38cd44-270c`, last written at rev 33. Add a short dated status line under "Status on 24 November" only if the connector is available; skip it otherwise |
| Overnight files (local) | `/Users/shero/halite/.prep/overnight/`: `STATE.md`, `LOCK`, `lock.py`, `run_model_queue.sh`, `logs/`, `results/`. Copies of the two scripts are in `docs/work/shahmeer/overnight/` |
| Memory | `/Users/shero/.claude/projects/-Users-shero-halite/memory/MEMORY.md` and the files it lists |
| Previous session's full transcript (only for a detail this file lacks) | `/Users/shero/.claude/projects/-Users-shero-halite/e32225ba-e141-4171-a5f2-e18a7394ad62.jsonl` (large) |
| Last workflow script, a template for orchestration | `/Users/shero/.claude/projects/-Users-shero-halite/e32225ba-e141-4171-a5f2-e18a7394ad62/workflows/scripts/halite-integrity-benchmark-wf_bb5d2701-e3e.js` |

---

## 5. State of the work on 2 December

### 5.1 Merged

| Pull request | What it did |
| --- | --- |
| [57](https://github.com/umaritics/halite/pull/57) | Frontend preparation: feature folders and registry, UI kit, auth refresh fix |
| [58](https://github.com/umaritics/halite/pull/58) | `backend/integrity/` foundation: citation rule R1, knowledge-time comparisons, the single graph writer `apply.py`, review decisions that create and remove links, reprocessing guard, stored proposals, `validity.py`, `review_decisions` table, review screen reads the stored proposal, Single Record Submission fix |
| [59](https://github.com/umaritics/halite/pull/59) | Citation-masked benchmark: `integrity/candidates.py`, `prompts.py`, `classify.py` (moved out of the engine with no behaviour change), `integrity/bench/` builder and runner, stage 1 results on 2023 and 2024 |
| [61](https://github.com/umaritics/halite/pull/61) | Both baselines: `handweighted_v0` (old system routed exactly as `process_record` does) and no-model rules (`baselines` command); evidence log |

### 5.2 Results so far (2024 select year, masking M2; full tables in the evidence log)

- **Right earlier report ranked first:**
  - old order: 64.9% [60.1, 69.2];
  - staging order (text overlap first): 91.9% [89.4, 94.4];
  - top 3: 97.5% [95.7, 99.0].
- **True prior lost before ranking:** in no case is the true prior missing from the candidates, and the 200-report history read hid none.
- **Best no-model rule** (same occurrence date, 95% text overlap, new text at least 20 characters longer):
  - precision 95.9%, recall 94.9%, false-link rate 1.8% [1.0, 2.8];
  - its thresholds were chosen on 2023 and 2024 and are frozen in `BASELINE_RULES`.
- **Scope:** every announced correction in 2023 and 2024 comes from one operator (ids `AALA`).
- **Missing:** no `phi4-mini` result yet, so the old system has not yet been measured on unannounced corrections.

### 5.3 Defects still open on purpose

D2, D3, D4 and D8 (guide section 3) stay in the deployed engine until stage 2 has measured the current system. The
fitted confidence (N5, N6) is the planned fix, and switching staging to it is Shahmeer's decision.

### 5.4 How the benchmark pieces fit (read the bench README for detail)

1. `python -m integrity.bench.build`: FAA yearly file → masked pairs (positive, hard negative, presumed negative).
2. `python -m integrity.bench.run candidates`: stage 1 hit rates.
3. `python -m integrity.bench.run baselines`: no-model rules.
4. `python -m integrity.bench.run classify`: the model on every pair, resumable. The result has four systems:
   - `systems.model`, `systems.cascade_as_deployed`, `systems.deployed_end_to_end`;
   - `handweighted_v0.as_deployed` and `handweighted_v0.every_pair`.
5. Each prediction line keeps the pair id, the label, every vote, the containment rank, the screen features and the
   hand-weighted signals. It never keeps report text.
6. Re-running `classify` with the same `--predictions` folder and settings makes no model calls and rewrites the
   result file. A different bench, model, endpoint, prompt or mode is refused for that folder.

---

## 6. The overnight queue, in order

Work in this order. Code steps (N5, N7, N8) run while model runs (N3) go on in the background; never sit and wait.
Each step ends with STATE.md updated (next step, done, running jobs, branches and pull requests, morning notes).

Shorthand used below:

```bash
PY=/Users/shero/halite/.worktrees/frontend-prep/.prep/venv/bin/python
BENCH=/Users/shero/halite/.worktrees/frontend-prep/backend/data/processed/integrity_bench
OVN=/Users/shero/halite/.prep/overnight
```

### N0. Setup (kickoff session only)

1. Check that `$OVN/lock.py`, `$OVN/run_model_queue.sh` and `$OVN/STATE.md` exist. If a script is missing, copy it from
   `docs/work/shahmeer/overnight/`.
2. Create the hourly resume task with `mcp__scheduled-tasks__create_scheduled_task` (load it with ToolSearch first):
   - `taskId` `halite-integrity-overnight`, title "Halite integrity overnight";
   - `cronExpression` `23 * * * *`, `notifyOnCompletion` false;
   - `prompt` is section B of OVERNIGHT_PROMPT.md, verbatim.

   Check `list_scheduled_tasks` shows it. Note in STATE.md whether the result says it was saved in Auto mode. If not,
   write in the morning summary that Shahmeer should switch it to Auto in the app, because runs in Default mode stop at
   permission prompts.
3. Create the runs checkout:
   `git -C /Users/shero/halite/.worktrees/frontend-prep fetch origin && git -C /Users/shero/halite/.worktrees/frontend-prep worktree add --detach /Users/shero/halite/.worktrees/integrity-runs origin/main`.

Done when the task is listed and `/Users/shero/halite/.worktrees/integrity-runs/backend/integrity/bench/run.py` exists.

### N1. Pull phi4-mini (approved 2 Dec)

1. Check free space: `df -h /Users/shero`. At least 5 GB, otherwise stop this step and note it.
2. Run `ollama pull phi4-mini`.
3. Check `curl -s http://localhost:11434/v1/models` lists `phi4-mini`.
4. Record the line from `ollama list` (name, ID, size) in STATE.md as the model fingerprint for the report.

### N2. Time 20 pairs (writes nothing)

```bash
cd /Users/shero/halite/.worktrees/integrity-runs/backend && $PY -m integrity.bench.run classify \
  --bench $BENCH/bench_2024_M2.jsonl --model phi4-mini --base-url http://localhost:11434/v1 \
  --prompt v1 --mode cascade --predictions $OVN/timing --time-first 20
```

Record seconds per pair and the projected hours in STATE.md. Each of the three runs has about 1,300 pairs. If one run is
projected above 8 hours, still launch N3; the queue resumes across nights.

### N3. Launch the model queue (detached, survives the session and usage limits)

```bash
cd $OVN && nohup caffeinate -i bash run_model_queue.sh >/dev/null 2>&1 & echo $!
```

The queue runs, in order:

1. 2024 M2 v1 (the headline comparison);
2. 2023 M2 v1 (fit-year model answers for N6);
3. 2024 M2 v2-unannounced (the draft prompt).

Write the PID in STATE.md. `caffeinate -i` keeps the Mac from idle sleep while it runs; a closed lid still sleeps it.

**Check the model queue** (do this at the start of every session):

```bash
pgrep -fl run_model_queue.sh          # running?
tail -5 $OVN/logs/queue.log           # which run, finished?
wc -l $BENCH/predictions/*.jsonl      # progress: lines done of about 1,300 per run
tail -3 $OVN/logs/classify_*.log      # errors?
```

If the queue stopped before "queue finished" (reboot, Ollama crash), start it again with the same command. Finished
pairs are skipped and failed pairs are retried. Never start a second copy while one is running.

### N4. Report the 2024 v1 result (when its run has ended)

1. Check `errors` in `$OVN/results/classify_2024_M2_phi4-mini_v1.json` is empty. If not, re-run the queue: it retries only the failed pairs.
2. On a branch from `origin/main`, copy the result JSON into `backend/integrity/bench/results/`. Its meta already names
   a clean `main` commit, because the runs checkout is clean.
3. Fill section 6 of the evidence log with the old-against-new table, copying values and intervals from the file:
   - `handweighted_v0.as_deployed` (the old system as staging runs it: corrections linked, sent to review, dropped, false-link rate);
   - `systems.model`;
   - `systems.deployed_end_to_end`;
   - the best rule from `baselines_2024_M2.json`.
4. Say in plain words whether the model beats the rule, with the intervals. If it does not, say so; that is a valid answer.
5. Update the DEC note `knowledge/decisions/DEC-20261124-integrity-masked-benchmark.md` ("What has NOT been done" and a
   stage 2 section), and the WP-A2 row of `docs/plan/AGENT_GUIDE_SHAHMEER.md`.
6. Add an error-reading aid for Shahmeer (he reads 30 model errors himself). It is a short script, or a `run.py errors`
   subcommand with a test. It writes 30 wrongly classified 2024 pairs, chosen by seeded draw, to
   `backend/data/processed/integrity_bench/model_errors_2024_M2_v1.csv` (git-ignored): ids, true label, model label,
   votes and the unmasked texts from the FAA file. Draw them from the errors of the deployed-conditions system,
   positives missed and negatives linked.
7. Pull request, CI, merge. Do the same, in follow-up pull requests, for 2023 v1 and 2024 v2 as they finish:
   - a v1 against v2 table on 2024;
   - no 2023 headline, because 2023 is fit data.

### N5. Work package A3 code: features, calibration, policy, re-triage (start right after N3)

Branch `feat/integrity-calibration` from `origin/main`. Specification: guide sections 4.5 to 4.9 and the WP-A3 row.
Build with a workflow: one Sonnet builder per unit, then two reviewers and a fixer, then you verify everything (section 8).

- **`backend/integrity/features.py`:** one feature row per benchmark pair, exactly the list in guide 4.5.
  - Inputs are the bench row plus the matching prediction line, joined by `pair_id`, from the files named in
    `predictions/*.config.json`.
  - `candidate_rank` is the containment rank.
  - `prior_open_marker` exists only under M1.
  - The closure word list is a short constant marked **proposal**, which Shahmeer edits (reserved decision).
  - Every feature must be computable without the citation. Add a test that fails if a feature reads unmasked text.
- **`backend/integrity/calibrate.py`:**
  - **Model:** L2-regularised logistic regression fitted offline (numpy, or pure Python IRLS). Continuous features are
    standardised with fit-split statistics. Regularisation is chosen on 2024 by log loss over a fixed grid written in the code.
  - **Alternative:** isotonic (pool adjacent violators, pure Python) on top of the logistic score.
  - **Serving:** pure Python, `p = sigmoid(intercept + Σ coef_i * (x_i − mean_i) / scale_i)`.
  - **Metrics** on 2024, for the fitted model **and** for `score_confidence(handweighted_signals)` on the same pairs:
    expected calibration error (10 equal-width bins), Brier score, area under the precision-recall curve, reliability bins.
    Each has a bootstrap interval clustered by new report (reuse `bench.metrics.bootstrap_interval` with `cluster`).
  - **Persistence:** JSON in `backend/integrity/bench/results/`, plus a `calibration_models` table in
    `backend/db/models/integrity.py` with the guide's columns. The existing table-set assertion in
    `backend/tests/test_backend_preparation.py` must gain the new table; say so in the pull request.
- **Ablation:** three fits (features only; model label only; both), compared on 2024 log loss and Brier with intervals.
  If "both" does not beat "features only" beyond the noise, say so. Whether the model stays is Shahmeer's decision.
- **`backend/integrity/policy.py`:**
  - `t_high` is the lowest threshold whose false-link rate among auto-accepted pairs on 2024 is at most `alpha`, with
    the one-sided 95% Clopper-Pearson upper bound. Compute it in pure Python by bisection on the binomial tail.
  - `t_low` keeps the share of true corrections among dismissed pairs at or below `beta`.
  - `contradicts` and parse failures always go to review.
  - Output the full risk-coverage curve so Shahmeer can pick his own numbers.
  - Use the proposals `alpha = 0.02` and `beta = 0.05`, labelled as proposals.
- **`backend/integrity/retriage.py`:**
  - `python -m integrity.retriage --dry-run` applies R1 first, then the policy, never touches a reviewed record, and
    prints counts before and after (explicit links, auto-accepted, no action, needs review).
  - Test it on the memory graph only. **Never run it against staging.**
  - Do not wire the engine to the new policy. That changes what staging decides (rule 1); propose it in STATE.md instead.

Tests first, synthetic data only. Merge when CI is green (all additive).

### N6. Fit and select (needs the 2023 v1 and 2024 v1 predictions)

1. Fit on 2023 M2, select on 2024 M2, and write the result files: `calibration_2024_M2.json`, `ablation_2024_M2.json`, `policy_2024_M2.json`.
2. Write the persisted model JSON (a `version` such as `integrity-logreg-v1`).
3. Add the numbers, with their files, to the evidence log (section 6: fitted against hand-weighted) and to the DEC note
   or a new DEC note `DEC-YYYYMMDD-integrity-calibration.md` with its index row.
4. Pull request, CI, merge.

### N7. Work package A4: integrity endpoints and pages

Branch `feat/integrity-dashboard`. Specification: guide sections 4.10, 4.11 and 4.14; contracts section 4.6 (summary
shape) and section 11 (presentation standard).

- **Backend:**
  - `GET /api/integrity/summary`, `/api/integrity/calibration` and `/api/integrity/queue?cursor=&limit=&sort=priority`.
    The queue is paginated and sorted by `abs(p − 0.5)` ascending, then newest; each item carries the stored prior,
    `p`, label, rationale and changed fields.
  - `POST /api/maintenance/assets` for supervisors and admins (409 if the asset exists).
  - The routes go in `backend/api/routes/integrity.py`, which already exists as a registration point and is already
    registered in `backend/api/router.py`. Do not edit `router.py`. Its `/summary` stub must return the contract 4.6
    shape with real stats.
  - `POST /api/maintenance/assets` goes in `backend/api/routes/maintenance.py`, which Shahmeer owns; existing route
    shapes there are frozen.
  - Calibration numbers are read from the latest `calibration_models` row or committed result files, never typed.
  - Tests through the test app in `backend/tests/conftest.py`. Keep CI's 80% coverage over `api`.
- **Frontend:**
  - `features/integrity/IntegrityDashboard`:
    - coverage counters and method mix;
    - a reliability diagram with the old score overlaid;
    - a risk-coverage curve with a threshold slider that updates queue size and expected error;
    - a queue counter, before and after, starting at 494.
  - `features/integrity/ReviewWorkbench`:
    - paginated, priority order;
    - new report beside the stored prior, changed fields highlighted;
    - accept and reject update only after the server confirms;
    - keyboard shortcuts.
  - `features/assets`: a "Register aircraft" form.
  - The guide mentions a hard-coded "recall 0.66" in the old review page. A search on 2 December found none, so it was
    probably removed in pull request 57. Check again, and remove it if it is still there.
  - Map every label in `StatusChip`.
  - Use `src/components/ui/` (including `ResearchChart.jsx` and `ResearchPrimitives.jsx`) and Recharts.
  - Every page needs loading, empty and error states, and sample size and data year on every chart.
- **Look at it** in the in-app browser with the local launch configs:
  - dark and light at 1280 px, and phone width;
  - with data loaded (see section 4);
  - the queue may be empty locally, because no model is configured on the local backend.
- Pull request, CI, merge (additive).

### N8. December fixes in Shahmeer's frozen pages (small, one pull request)

- `TeamAccess`: a confirmation (`components/ui/ConfirmDialog.jsx`) before role change, deactivate, revoke and reactivate.
- Settings: stop it flashing "Backend not reachable" while it loads.
- The navigation badge's hard-coded `aria-label`.
- Tests for each.

### N9. Only if everything above is done or blocked

- Add `run 2024 M1 v1` to the queue, so Shahmeer can see how much the choice of masking moves the model's result.
- Guide 4.12 item 1, the fleet insights page: every figure labelled "descriptive, not a prediction".

### N10. Morning summary and stop

Fill "Morning summary" in STATE.md in plain words:

- merged pull requests with links;
- new numbers with intervals and their files;
- what is still running and when it should end;
- what failed and why;
- the decisions waiting for Shahmeer (section 7), each with the proposal that was used.

When the queue is finished, or everything left waits on Shahmeer, disable the scheduled task
(`mcp__scheduled-tasks__update_scheduled_task`, `halite-integrity-overnight`, enabled false). Leave a model run that is
still going running.

---

## 7. Reserved decisions (Shahmeer's) and the proposal to use meanwhile

| Decision | Proposal used meanwhile | Where it matters |
| --- | --- | --- |
| Primary masking, M1 or M2 | M2, the stricter one. Run M2 first; M1 only in N9 | N3 to N6 |
| `alpha`, the false-link limit | 0.02 | N5, N6 |
| `beta`, the missed-correction limit for dismissals | 0.05 (the guide gives no number) | N5, N6 |
| Whether the model stays in the classification step after the ablation | Report the ablation; do not decide | N6 |
| Any prompt change on staging | Staging keeps `v1`; `v2-unannounced` is for the benchmark only | N3, N4 |
| The closure word list | A short list marked proposal | N5 |
| Re-triage of staging | Build and test the dry run on the memory graph only | N5 |
| Switching the engine to the calibrated policy | Propose; do not merge such a change | after N6 |
| Widening the shared citation pattern (77 reports in 2023 and 221 in 2024 use other wordings) | Do not change it; it is shared with the other verticals | — |
| Anything on 2025 | Nothing until the protocol note exists | — |

Work only Shahmeer does, which you support with tooling but never do for him:

- the protocol note;
- marking the 50 presumed negatives (`presumed_negatives_check_2024_M2.csv`);
- adjudicating 60 queue items with a teammate;
- reading 30 model errors;
- writing the report chapter;
- presenting.

---

## 8. How to work

### 8.1 Orchestration

**The pattern of the last two runs:**

- Sonnet builders do the coding, one unit at a time, each ending in one commit.
- Two independent Sonnet reviewers follow: one checks validity and semantics, the other equivalence, contracts and scope.
- A fixer reproduces each finding as a failing test before fixing it.
- A docs agent updates the knowledge bank.
- You (the session's main model) then verify everything yourself before merging. That means:
  - read the diff;
  - run the full suites;
  - recompute one number by hand;
  - for anything near the engine, compare old against new outputs.

**Reuse the template workflow script** (section 4). Its shared hard rules are a good starting brief.

**Builder discipline:**

- Name every file a unit may touch.
- Never `git add -A`.
- Do not change an existing test unless the brief says that behaviour changes, and list each one.
- No network, no model calls in tests.
- Never run anything against staging or 2025.

Keep each workflow under about 10 agents. Workflows spend usage quickly; the model runs in N3 do not, because they are
local Ollama calls.

### 8.2 Before every merge

1. Backend suite green; frontend suite and both builds green if the frontend changed.
2. No FAA text or report text in the diff, and no file over 200 KB.
3. Knowledge bank updated in the same pull request (AGENTS.md): the context note, the flow, a DEC note if a choice was
   made, and the REGISTRY and INDEX rows.
4. Pull request body:
   - what and why, results with intervals, what is not done;
   - notes for other owners;
   - the attribution lines your own instructions give.
5. All CI checks pass, then `gh pr merge N --repo umaritics/halite --merge`. GitHub auto-merge is disabled on this repository.
6. Update STATE.md.

### 8.3 One session at a time, and usage limits

- **At the start:** `$PY $OVN/lock.py check`. If it prints "busy", another session is working: stop with one line.
  If "free": `$PY $OVN/lock.py hold 45 <who you are>`.
- **While working:** renew with `hold 45` at least every 30 minutes. Before starting a workflow or any long wait, hold
  for the expected minutes plus 30.
- **When you stop:** update STATE.md, then `$PY $OVN/lock.py release`.
- **Usage limits:** when the 5-hour limit stops a session mid-step, its lock simply expires. The hourly task
  (`23 * * * *`) starts a fresh session after the limit resets. That session reads STATE.md and carries on.
  So write STATE.md often and keep each step's state recoverable from git and the files.
- **Ending a turn:** when the only thing left is waiting for a model run, write STATE.md, release the lock and end your
  turn. Do not poll; the next hourly run checks.

---

## 9. Files to read, in this order

1. This file, then `/Users/shero/halite/.prep/overnight/STATE.md`.
2. `/Users/shero/.claude/projects/-Users-shero-halite/memory/MEMORY.md` and the memory files it lists.
3. `AGENTS.md`, `knowledge/README.md`.
4. `docs/plan/CONTRACTS.md`: sections 2, 4.1, 4.4, 4.6, 6, 7, 8, 10 and 11.
5. `docs/plan/AGENT_GUIDE_SHAHMEER.md`, all of it.
6. `docs/work/shahmeer/RECORD_INTEGRITY_EVIDENCE.md`.
7. `backend/integrity/bench/README.md`.
8. `knowledge/decisions/DEC-20261124-integrity-foundation.md` and `knowledge/decisions/DEC-20261124-integrity-masked-benchmark.md`.
9. `knowledge/context/modules/conflict_engine.md`, `knowledge/flows/FLOW-conflict-review.md`.
10. **Code**, before changing it:
    - `backend/integrity/*.py` and `backend/integrity/bench/*.py`;
    - `backend/services/conflict_engine.py`, `backend/api/routes/maintenance.py`, `backend/db/models/integrity.py`;
    - `frontend/src/app/README.md`, `frontend/src/features/integrity/`, `frontend/src/components/ui/`.

If the working checkout is on a branch without this file, read it with `git show origin/main:docs/work/shahmeer/HANDOFF.md`.

---

## 10. Things to raise with teammates (do not message them; list them in the morning summary)

- **Usman:**
  - add `--cov=integrity` to CI;
  - move readers of `status == "superseded"` to `integrity.validity`.
- **Umar:**
  - the shared citation pattern misses some wordings, so widening it is a joint decision;
  - his `backend/common/faa_text.py` should keep the digit rule.
- **Whoever holds the staging admin:** an invite for Shahmeer.

---

## 11. If something goes wrong

| Problem | What to do |
| --- | --- |
| Ollama does not answer | `open -a Ollama`, wait, check `curl -s http://localhost:11434/v1/models`. Then re-run the queue |
| `PredictionsMismatchError` | The settings or the bench changed. Use a new `--predictions` folder; never delete the old one |
| A model run left errors in its result | Run the queue again. It retries only the failed pairs and rewrites the result |
| CI fails | Read the failing job (`gh run view <id> --log-failed`), fix on the branch, push. A CI file is Usman's: never edit `.github/` |
| The lock seems stuck | `$PY $OVN/lock.py show`. It frees itself at `expires_at`. Release it by hand only if you are sure no session is working |
| Disk under 5 GB | Stop model work and note it in STATE.md. Do not delete anything |
| A teammate's change on `main` breaks your branch | Rebase or merge `origin/main` into your branch, never theirs |
| Unsure whether something is allowed | Treat it as not allowed, propose it in STATE.md, and continue with the next step |
