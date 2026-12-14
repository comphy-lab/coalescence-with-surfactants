# Numerical sensitivity

Differences in the neck height \(h_0(t)\), the neck position \(x_0(t)\) and related
diagnostics when one numerical parameter is changed, for two cases at
\(\theta = 20^\circ\), \(\Gamma_0 = 0.8\):

| Case | \(\beta\) | \(Pe\) | \(h_\infty\) |
|---|---|---|---|
| `lowpe-hp1e-4` | 0.1 | 1 | \(10^{-4}\) |
| `lowpe-hp1e-3` | 0.1 | 1 | \(10^{-3}\) |
| `highpe-hp1e-4` | 0.3 | 1000 | \(10^{-4}\) |
| `highpe-hp1e-3` | 0.3 | 1000 | \(10^{-3}\) |

The baseline is `run_N5000.sh` (\(N = 5000\), \(L_x = 6\), \(h_\infty = 10^{-4}\), the
production options). Each variant changes one parameter: `run_N2500.sh` and
`run_N10000.sh` the initial mesh, `run_Lx12.sh` the domain length (\(L_x = 12\) at
\(N = 5000\), so the initial element size doubles), and the `hp1e-3` cases the precursor
thickness. All runs stop at \(t = 100\).

```bash
for c in lowpe-hp1e-4 highpe-hp1e-4; do
  for s in N5000 N2500 N10000 Lx12; do ./run_$s.sh <run-root> $c; done
done
for c in lowpe-hp1e-3 highpe-hp1e-3; do ./run_N5000.sh <run-root> $c; done
python compare.py <run-root> [--csv <file>]
```

`compare.py` makes eight comparisons, each of a variant run against the baseline
`N5000` run of the same case:

| Variant | Baseline |
|---|---|
| `N2500-<c>-hp1e-4`, `N10000-<c>-hp1e-4`, `Lx12-<c>-hp1e-4` | `N5000-<c>-hp1e-4` |
| `N5000-<c>-hp1e-3` | `N5000-<c>-hp1e-4` |

with `<c>` = `lowpe` and `highpe`; a run folder is named `<script>-<case>`. Before
comparing, it checks each run's manifest against its committed case, its script's exact
options and the pinned pyoomph commit, and requires the variant and its baseline to come
from one component commit.

For each comparison it computes, with \(a\) the variant and \(b\) the baseline:

- for \(h_0(t)\) and \(x_0(t)\), both interpolated linearly onto 200 equally spaced
  times spanning the interval covered by both runs: the RMS of \(a - b\) and the maximum
  of \(|a - b|\), each divided by the RMS of \(b\) plus \(10^{-10}\) and given in per
  cent;
- \(|a - b|/|b|\) in per cent for the maximum excursion \(x_f = \max_t x_0\) and, at
  each run's last output, for the surfactant front position (the first node right of the
  neck with \(\Gamma < 10^{-3}\)) and for \(\max|\partial_x\Gamma|\) over \(|x| \le 1\);
  the result is NaN when the quantity is undefined in either run or the baseline value
  is zero.

The neck is the prominent local minimum of \(h\) closest to \(x = 0\)
(`coalescence_surfactants.analysis.neck`). The results are written as a CSV table with
the columns `variant, baseline, h0_rms_pct, h0_max_pct, x0_rms_pct, x0_max_pct,
xf_rel_pct, front_rel_pct, max_grad_rel_pct`, to standard output or to the file given
with `--csv`. The study reports these differences and sets no acceptance threshold.
