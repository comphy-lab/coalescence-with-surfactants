# Numerical sensitivity

Sensitivity of the neck height \(h_0(t)\), the neck position \(x_0(t)\) and the maximum
excursion \(x_f = \max_t x_0\) to the numerical parameters, for two cases at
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

`compare.py` checks each run's manifest against its committed case, its script's exact
options and the pinned pyoomph commit, requires each variant and its baseline to come
from one component commit, and prints the relative RMS and maximum
differences of \(h_0(t)\) and \(x_0(t)\) from the baseline on 200 common times,
normalised by the baseline RMS, and the relative differences in \(x_f\), in the
surfactant front position (first node right of the neck with \(\Gamma < 10^{-3}\)) and in
\(\max|\partial_x\Gamma|\) over \(|x| \le 1\) at the last output.
