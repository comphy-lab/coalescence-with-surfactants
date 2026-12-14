#!/usr/bin/env bash
# Numerical-sensitivity run: --Lx 6 --N 10000, to t = 100.
# Usage: run_N10000.sh <run-root> <case-name>   (writes <run-root>/N10000-<case-name>/)
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd "$here/../.." && pwd)"
run_root="$1"
case_name="$2"
python "$root/simulationCases/run_coalescence.py" "$here/cases/$case_name.json" --out "$run_root/N10000-$case_name" \
    --t-end 100 --outstep 0.1 --startstep 0.01 --maxstep 50 --temporal-error 1 \
    --Lx 6 --N 10000 --max-refinement-level 6
