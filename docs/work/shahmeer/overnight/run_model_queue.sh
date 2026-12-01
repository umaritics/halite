#!/bin/bash
# Stage 2 model runs, one after another (Ollama serves one model at a time).
# Resumable: running it again skips every pair already in the predictions files and retries failed ones.
# Start it detached so it survives the Claude session and usage limits:
#   cd /Users/shero/halite/.prep/overnight && nohup caffeinate -i bash run_model_queue.sh >/dev/null 2>&1 &
set -u
PY=/Users/shero/halite/.worktrees/frontend-prep/.prep/venv/bin/python
CODE=/Users/shero/halite/.worktrees/integrity-runs/backend   # clean detached checkout of origin/main
BENCH=/Users/shero/halite/.worktrees/frontend-prep/backend/data/processed/integrity_bench
PRED=$BENCH/predictions
OUT=/Users/shero/halite/.prep/overnight/results
LOG=/Users/shero/halite/.prep/overnight/logs
mkdir -p "$PRED" "$OUT" "$LOG"
cd "$CODE" || { echo "$(date -u +%FT%TZ) no runs worktree at $CODE" >> "$LOG/queue.log"; exit 1; }

run() {  # year masking prompt
  local name="classify_$1_$2_phi4-mini_$3"
  echo "$(date -u +%FT%TZ) start $name" >> "$LOG/queue.log"
  "$PY" -m integrity.bench.run classify --bench "$BENCH/bench_$1_$2.jsonl" --model phi4-mini \
    --base-url http://localhost:11434/v1 --prompt "$3" --mode cascade --predictions "$PRED" \
    --out "$OUT/$name.json" >> "$LOG/$name.log" 2>&1
  local rc=$?
  echo "$(date -u +%FT%TZ) end $name exit $rc" >> "$LOG/queue.log"
}

run 2024 M2 v1                 # the headline: old system against new on the selection year
run 2023 M2 v1                 # fit-year model answers, needed to fit the calibrated confidence
run 2024 M2 v2-unannounced     # draft prompt for unannounced corrections, compared with v1 on 2024
echo "$(date -u +%FT%TZ) queue finished" >> "$LOG/queue.log"
