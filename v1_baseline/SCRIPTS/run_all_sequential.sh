#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
for project in "$ROOT"/ABM_*x*_F*; do
  [[ -d "$project" ]] || continue
  echo "===== Running $(basename "$project") ====="
  (cd "$project" && vivado -mode batch -source create_and_run.tcl -log "$(basename "$project").log" -journal "$(basename "$project").jou")
done
python3 "$ROOT/aggregate_results.py"
