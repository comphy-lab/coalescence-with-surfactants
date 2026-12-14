#!/usr/bin/env python3
"""Compare numerical-sensitivity runs with their baseline (N = 5000, Lx = 6, h_inf = 1e-4).

Reads the run folders written by the ``run_*.sh`` scripts of this study below one run
root, checks each ``run-manifest.json`` against its committed case, and prints, for the
neck height ``h0(t)`` and the neck position ``x0(t)``, the relative RMS and maximum
differences from the baseline on 200 common times (normalised by the baseline RMS), the
relative difference in the maximum excursion ``x_f = max_t x0``, and, at the last output,
the relative differences in the surfactant front position (``analysis.front_position``)
and in the largest concentration gradient over ``|x| <= 1``. Each run must carry exactly
its script's options and the pinned pyoomph commit.

    python compare.py <run-root> [--csv <file>]
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))

from coalescence_surfactants.analysis import (front_position, maximum_excursion,  # noqa: E402
                                              maximum_gradient, profile_at, time_series)
from coalescence_surfactants.runs import checked_manifest, pinned_pyoomph_commit  # noqa: E402

PYOOMPH = pinned_pyoomph_commit(HERE.parents[1])

# (variant run, baseline run): run folders are <script-name>-<case-name>.
COMPARISONS = [
    (f"{variant}-{base}-hp1e-4", f"N5000-{base}-hp1e-4")
    for base in ("lowpe", "highpe") for variant in ("N2500", "N10000", "Lx12")
] + [(f"N5000-{base}-hp1e-3", f"N5000-{base}-hp1e-4") for base in ("lowpe", "highpe")]


def signal_difference(t1, s1, t2, s2, n_points=200):
    """Relative RMS and maximum difference (%) of s1 from the baseline s2."""
    start, stop = max(t1[0], t2[0]), min(t1[-1], t2[-1])
    times = np.linspace(start, stop, n_points)
    a, b = np.interp(times, t1, s1), np.interp(times, t2, s2)
    scale = np.sqrt(np.mean(b**2)) + 1e-10
    return (float(np.sqrt(np.mean((a - b) ** 2)) / scale * 100),
            float(np.max(np.abs(a - b)) / scale * 100))


def load(run_root: Path, name: str):
    variant, case_name = name.split("-", 1)
    run = run_root / name
    try:
        manifest = checked_manifest(run, HERE / "cases" / f"{case_name}.json",
                                    HERE / f"run_{variant}.sh", PYOOMPH)
    except ValueError as exc:
        raise SystemExit(f"refused: {exc}") from exc
    beta = json.loads((HERE / "cases" / f"{case_name}.json").read_text())["physics"]["beta"]
    series = time_series(run, beta)
    last = profile_at(run, float(series[-1, 0]))
    return (str(manifest["component_commit"]), series[:, 0], series[:, 1], series[:, 2],
            front_position(last), maximum_gradient(last))


def relative(a: float, b: float) -> float:
    return abs(a - b) / abs(b) * 100 if np.isfinite(a) and np.isfinite(b) and b else float("nan")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run_root", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    rows = []
    for variant, base in COMPARISONS:
        commit_v, tv, hv, xv, front_v, grad_v = load(args.run_root, variant)
        commit_b, tb, hb, xb, front_b, grad_b = load(args.run_root, base)
        if commit_v != commit_b:
            raise SystemExit(f"refused: {variant} ({commit_v}) and {base} ({commit_b}) come "
                             "from different component commits")
        h_rms, h_max = signal_difference(tv, hv, tb, hb)
        x_rms, x_max = signal_difference(tv, xv, tb, xb)
        xf_v, _ = maximum_excursion(tv, xv)
        xf_b, _ = maximum_excursion(tb, xb)
        rows.append({"variant": variant, "baseline": base, "h0_rms_pct": h_rms, "h0_max_pct": h_max,
                     "x0_rms_pct": x_rms, "x0_max_pct": x_max,
                     "xf_rel_pct": relative(xf_v, xf_b),
                     "front_rel_pct": relative(front_v, front_b),
                     "max_grad_rel_pct": relative(grad_v, grad_b)})
    writer = csv.DictWriter(args.csv.open("w", newline="") if args.csv else sys.stdout,
                            fieldnames=list(rows[0]))
    writer.writeheader()
    for row in rows:
        writer.writerow({k: (f"{v:.4g}" if isinstance(v, float) else v) for k, v in row.items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
