#!/bin/bash
# Runs every job from param_sweep_jobs.py, 4 at a time, writing JSON + EPS to results/sweep/.
# Needs Python 3.9+ with tkinter and xvfb-run (Linux) for the headless display.
# Usage (from the repo root): tools/run_sweep.sh [python]
PY=${1:-python3}
mkdir -p results/sweep
python3 tools/param_sweep_jobs.py | while IFS=$'\t' read name seed params; do
  out="results/sweep/${name}_s${seed}"
  [ -f "$out.json" ] && continue
  printf '%s\0%s\0%s\0' "$out" "$seed" "$params"
done | xargs -0 -n3 -P4 sh -c 'xvfb-run -a "$0" tools/run_headless.py . "$1.json" "$2" "$3" "$1" > "$1.out" 2>&1' "$PY"
