#!/usr/bin/env bash
# Run one campaign case to t = 1000 with the production options.
# Usage: run_t1000.sh <run-root> <run-id>   (writes <run-root>/<run-id>/; see campaign.csv)
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd "$here/../.." && pwd)"
run_root="$1"
run_id="$2"
python "$root/simulationCases/run_coalescence.py" "$here/cases/$run_id.json" --out "$run_root/$run_id" \
    --t-end 1000 --outstep 0.1 --startstep 0.01 --maxstep 50 --temporal-error 1 \
    --Lx 6 --N 5000 --max-refinement-level 6
