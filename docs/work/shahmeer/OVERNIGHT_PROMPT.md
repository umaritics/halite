# Overnight prompts for Shahmeer's Record Integrity work

Two prompts:

- **Section A** is what Shahmeer pastes into a new Claude Code session to start the night.
- **Section B** is the prompt of the hourly scheduled task that the kickoff session creates. The task restarts the work
  after a usage limit resets, and B is written so that a fresh session with no memory of this chat can follow it.

Before pasting A, Shahmeer:

1. Opens a new Code session in the folder `/Users/shero/halite`, with the permission mode set to **Auto**. A scheduled task
   created from an Auto session can be saved in Auto mode; in Default mode the overnight runs stop at permission prompts.
2. Leaves the Claude app open, the Mac plugged in and the lid open. Scheduled tasks run only while the app is open, and a
   closed lid sleeps the Mac.

---

## A. Kickoff prompt (paste this into the new session)

```text
You are continuing my Record Integrity work on our FYP project Halite (GitHub umaritics/halite) from a previous Claude
session. I am Shahmeer Atif. Work through the night without waiting for me; I will read the results in the morning.

1. Read first, in this order, before doing anything else:
   - /Users/shero/halite/.worktrees/frontend-prep/docs/work/shahmeer/HANDOFF.md, the full briefing. Its rules bind you.
     If that checkout has no such file, run
     git -C /Users/shero/halite/.worktrees/frontend-prep fetch origin
     and read it with git show origin/main:docs/work/shahmeer/HANDOFF.md.
   - /Users/shero/halite/.prep/overnight/STATE.md, the live progress.
   - The files listed in section 9 of HANDOFF.md.

2. What I approve, in my own words:
   - Download phi4-mini into Ollama (ollama pull phi4-mini), and run the stage 2 model benchmark on 2023 and 2024
     exactly as HANDOFF steps N1 to N4 describe.
   - Build, test and merge my own pull requests once every CI check passes, as before. Never merge Umar's or Usman's.
   - Use the Workflow tool to orchestrate Sonnet builders and reviewers for the coding work, as in the last session.
     You verify everything yourself before merging. Keep each workflow under about 10 agents.
   - Create, as HANDOFF step N0 says, one scheduled task that resumes this work every hour. When the 5-hour usage limit
     stops a session, the work then continues by itself after the limit resets. Use:
     taskId halite-integrity-overnight, title "Halite integrity overnight", cron 23 * * * *, notifyOnCompletion false,
     and as its prompt the text in section B of docs/work/shahmeer/OVERNIGHT_PROMPT.md, copied verbatim.
     Disable that task yourself when the queue is finished or when everything left is waiting for me.

3. What I do not approve (write it down as a proposal and move on):
   anything on staging, anything with 2025 data or --unlock-test, new dependencies, prompt changes on staging,
   changing what staging decides for a report, my reserved decisions (HANDOFF section 7), touching Umar's or Usman's
   files, messaging anyone, deleting data, force-pushing.

4. One session at a time:
   - Run the lock check in HANDOFF section 8.3 before you start.
   - Hold the lock while you work, and renew it at least every 30 minutes (longer before a workflow).
   - Release it when you stop.
   - Update STATE.md after every step, so whoever comes next, you or an hourly run, can carry on.

5. Work the queue in HANDOFF section 6 in order, starting with N0 and N1:
   - Launch the model queue (N3) as early as you can. While it runs, do the code steps (N5, N7, N8) instead of waiting.
   - When the only thing left is waiting for a model run, update STATE.md, release the lock and end your turn.
     The hourly task will pick it up.

6. For the morning, fill "Morning summary" in STATE.md in plain words:
   - what was merged, with links;
   - every new number with its interval and the file it came from;
   - what is still running and when it should finish;
   - what failed and why;
   - the decisions waiting for me, each with the proposal you used.
```

---

## B. Resume prompt (the scheduled task's prompt; copy verbatim)

```text
This is an automatic hourly run. It continues Shahmeer Atif's Record Integrity work on the Halite FYP project (GitHub
umaritics/halite) while he sleeps. Do not ask him anything. Act only within the rules below and in the briefing.

Shorthand: PY=/Users/shero/halite/.worktrees/frontend-prep/.prep/venv/bin/python   OVN=/Users/shero/halite/.prep/overnight

Step 1. One session at a time.
Run: $PY $OVN/lock.py check
- If it prints "busy", another session is working: reply with one line saying so, and stop. Change nothing.
- If it prints "free", run: $PY $OVN/lock.py hold 45 hourly run
- Renew it the same way at least every 30 minutes while you work. Before a workflow or any long wait, hold for the
  expected minutes plus 30.

Step 2. Read, in order:
- $OVN/STATE.md, the live progress.
- /Users/shero/halite/.worktrees/frontend-prep/docs/work/shahmeer/HANDOFF.md, the briefing. If that checkout lacks it,
  read it with: git -C /Users/shero/halite/.worktrees/frontend-prep fetch origin, then
  git -C /Users/shero/halite/.worktrees/frontend-prep show origin/main:docs/work/shahmeer/HANDOFF.md
- The files in HANDOFF section 9 that the next step needs.
Sections 2, 3 and 7 of HANDOFF.md bind you.

Step 3. If STATE.md says the queue is finished, or that everything left is waiting for Shahmeer:
- make sure the morning summary is written;
- disable this task: load mcp__scheduled-tasks__update_scheduled_task with ToolSearch, and call it with taskId
  halite-integrity-overnight and enabled false;
- run $PY $OVN/lock.py release, and stop.

Step 4. Otherwise, continue the queue in HANDOFF section 6 from the step STATE.md names.
- First run "Check the model queue" (HANDOFF step N3). If the queue stopped before "queue finished", start it again
  with the command given there. Never run two copies.
- Do code work while model runs go on.
- After each step, update STATE.md (next step, done, running jobs, branches and pull requests, notes for the morning)
  and renew the lock.

Step 5. Stop when one of these is true:
- the only thing left is waiting for a model run;
- the queue is finished;
- you reach something that needs Shahmeer.
Before stopping, update STATE.md including its morning summary, run $PY $OVN/lock.py release, and end with two lines
saying what this run did.

Approved by Shahmeer (his words are quoted in HANDOFF section 2):
- downloading phi4-mini;
- running the stage 2 benchmark on 2023 and 2024;
- building and merging his own pull requests once every CI check passes;
- using the Workflow tool to orchestrate Sonnet builders and reviewers, which you verify before merging.

Never:
- anything on staging, or a change to what staging decides for a report;
- 2025 data or --unlock-test;
- new dependencies, or prompt changes on staging;
- his reserved decisions (HANDOFF section 7): use the proposals there and label them;
- merging Umar's or Usman's pull requests, or editing their files;
- messaging anyone, deleting data, force-pushing.
```

---

## Stopping the night early

- In the Claude app's scheduled tasks list, switch off "Halite integrity overnight".
- A model run that is already going keeps running until it finishes. It is a local process (`run_model_queue.sh`).
  To stop it too, run `pkill -f run_model_queue.sh; pkill -f integrity.bench.run`. Finished pairs are kept; running
  the queue again later carries on from there.
