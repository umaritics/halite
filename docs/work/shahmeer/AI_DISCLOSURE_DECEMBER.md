# AI use in Record Integrity, 20 November to 4 December 2026 (draft for Form 13)

> **Draft prepared by the coding agent (Claude) for Shahmeer Atif, 4 December 2026.** It feeds the team's disclosure
> sheet (Form 13), which Shahmeer collates. Every fact here comes from the repository; the reproduce command is at the
> end. Shahmeer must read it, correct anything he remembers differently, and fill in the parts marked **(Shahmeer)**.
> A tool's absence from this list is not permission to omit it.

## 1. Tools

| Tool | What it did here | Where it is recorded |
| --- | --- | --- |
| Claude Code (Claude Opus 5.5, Claude Sonnet, Claude Fable 5.2, Claude Haiku 5.5) | Wrote the code, tests, result files and documents of this vertical, ran the benchmark and the 2025 test, and drafted the report chapter, from Shahmeer's instructions | `Co-Authored-By` trailers; `docs/work/shahmeer/HANDOFF.md` and `OVERNIGHT_PROMPT.md`; pull request descriptions |
| Claude Opus and Claude Sonnet as **label raters** | Blind relabelling of presumed negatives on 2024 (57 items) and 2025 (52 items) | `backend/integrity/bench/results/label_audit_2024_M2.json`, `label_audit_2025_M2.json`; evidence log 6.4 and 6.6 |
| `phi4-mini` (local, through Ollama) | Not a development tool: it is the classifier the product runs and the benchmark measures | evidence log section 6; `protocol_2025.json` (`model_fingerprint`) |

## 2. How much of the work the agent did

- **All of the commits to this vertical were co-authored by Claude.** From 20 November to 4 December, 58 commits by
  Shahmeer touched `backend/integrity/`, the conflict engine, the integrity and intake pages or
  `docs/work/shahmeer/`. Every one carries a Claude `Co-Authored-By` trailer:
  - Claude Opus 5.5: 26;
  - Claude Sonnet: 23;
  - Claude Fable 5.2: 8;
  - Claude Haiku 5.5: 1.
- **The research choices the guide reserved for Shahmeer were handed to the agent on 3 December.**
  - What was handed over: the masking, `alpha` and `beta`, the confidence variant, the rule baseline and the protocol
    note.
  - The agent fixed them from 2023 and 2024 before 2025 was opened, and the order is shown in
    [DEC-20261203-integrity-protocol-2025](../../../knowledge/decisions/DEC-20261203-integrity-protocol-2025.md).
  - Shahmeer's instruction was that the comparison be correct and the test genuine.
- **The work the plan reserved for Shahmeer alone was done by the agent or by AI raters.**
  - The label check of the 50 presumed negatives was done by two AI raters, not by hand.
  - The 30-error analysis (evidence log section 11) was written by the agent. Shahmeer still checks it against the
    report texts.
  - The 60-item blind reviewer study was not run. Shahmeer decided on 4 December that it is not needed this
    December.
- **The report chapter draft** (`REPORT_CHAPTER_DRAFT.md`) was written by the agent. Shahmeer rewrites it in his own
  words.
- **Shahmeer's own decisions** on 4 December are in
  [DEC-20261204-integrity-december-decisions](../../../knowledge/decisions/DEC-20261204-integrity-december-decisions.md):
  - the policy goes behind a setting, off by default;
  - the tested model is kept;
  - the staging re-triage is run by Umar;
  - no reviewer study.

## 3. How the output was checked

- **Tests.** Every merged change passed the backend and frontend suites in CI. The one exception is the Docker smoke
  test, which failed on `main` for reasons outside this vertical until 3 December.
- **Reviewer agents.** Most feature pull requests were also read by separate reviewer agents before merge. Those
  reviewers were AI too.
- **Every reported number comes from a committed result file.** The figures are generated from those files, and a
  test checks each tabled number against its source.
- **The 2025 test was locked in code.** `integrity.heldout` refuses to run unless the protocol is committed and
  unchanged, and the input hashes match. Every opening of 2025 is logged (`test_split_log.jsonl`).
- **Rater agreement.** The two AI raters agreed with kappa 0.87 on 2024 and 1.0 on 2025. That is agreement between two
  models, not proof that they are right.
- **What no person has checked yet (Shahmeer):**
  - the raters' answers;
  - the 30 errors against the texts;
  - the chapter, in his own words.

## 4. Mistakes the agent made and disclosed

- **It mentioned a teammate on GitHub without permission.** On 3 December, the body of PR 70 @-mentioned a teammate,
  which notifies them. Messaging was not approved. It was removed within a minute and reported to Shahmeer.
- **It merged late.** On 3 December, a wrongly built CI watcher delayed the merge of PR 81 by about 11 hours. It was
  reported, and nothing else was affected.
- **It left stray rows in the evidence log.** An edit for PR 81 left stray table rows in section 6.8. They were found
  and removed on 4 December.
- **It drafted an engine rule that the data then rejected.** On 4 December it drafted a rule against linking over the
  model's label. Measuring it on 2024 showed it would move 29 true corrections to review and block no wrong link, so
  it was dropped before merge (evidence log section 13).

## 5. To fill in (Shahmeer)

- [ ] **Your own use of AI tools outside Claude Code,** if any (for example chat assistants used for reading or
      writing).
- [ ] **What you checked yourself,** and when.
- [ ] **Whether you agree with section 2** as a description of who did what.

## Reproduce the counts

```bash
git log origin/main --since=2026-11-20 --no-merges --author="Shahmeer" \
  --format='%(trailers:key=Co-Authored-By,valueonly)' -- backend/integrity backend/services/conflict_engine.py \
  frontend/src/features/integrity frontend/src/features/intake docs/work/shahmeer | grep . | sed 's/ <.*//' | sort | uniq -c
```

The counts above were taken on `main` at `7c2d6a8`. They grow when pull requests 84 and 85 merge.
