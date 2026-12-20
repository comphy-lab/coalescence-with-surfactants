# Coalescence runner

[`run_coalescence.py`](run_coalescence.py) runs the pyoomph solver for one case file and
writes one new output folder: `run-manifest.json` first (the case hash, the case fields
used, the units, the command line, the component commit and the installed pyoomph
revision), then `progress.jsonl` and the solver output.
[`coalescence.json`](coalescence.json) is the default case.

```bash
python simulationCases/run_coalescence.py simulationCases/coalescence.json --out <new folder> [options]
python simulationCases/run_coalescence.py simulationCases/coalescence.json --out <new folder> --check
```

**Case file** (`pyoomph-case-v1`). The case supplies the physics; every numerical
parameter and the stop criterion come from the options, which the manifest records.

| Field | Meaning |
|---|---|
| `schema` | `pyoomph-case-v1` |
| `case_id` | identifier of the case: letters, digits, `.`, `_` or `-` |
| `geometry.kind`, `.coordinates` | `planar` with `["x", "y"]` (the only geometry the solver supports) |
| `geometry.frame` | `laboratory` |
| `nondimensionalization` | the scale of each dimensional quantity |
| `physics.problem` | `sessile-drop-coalescence-insoluble-surfactant` |
| `physics.beta` | surfactant strength \(\beta \ge 0\) |
| `physics.Pe` | surface Péclet number \(> 0\), or the string `"inf"` for no surface diffusion |
| `physics.Gamma0` | initial coverage of the left drop, in \([0, 1]\), with \(\beta\Gamma_0 < 1\) |
| `physics.theta_deg` | contact angle in degrees, in \((0, 90)\) |
| `physics.precursor_thickness` | precursor-film thickness \(h_\infty > 0\) |

**Options.** Every option is recorded in the manifest's `argv`.

| Option | Default | Meaning |
|---|---|---|
| `--t-end` | 100 | stop time |
| `--outstep` | 0.1 | output interval |
| `--startstep` | 0.01 | first time step |
| `--maxstep` | 50 | largest time step |
| `--temporal-error` | 1 | temporal error tolerance of the adaptive BDF2 stepping |
| `--Lx` | 6 | domain length, \([-L_x/2, L_x/2]\) |
| `--N` | 5000 | number of initial quadratic line elements |
| `--max-refinement-level` | 6 | maximum spatial refinement level |
| `--vtu` | off | also write VTU mesh output |
| `--check` | off | validate the case and options, then stop without writing |
| `--restart-from` | — | continue a saved state of the same case |

**Output.** `domain/domain_NNNNNN.txt` holds `x, h, p, Gamma` for each output, with the
time in the header (`@time=`). The run's `progress.jsonl` ends with an `end` event whose
`status` is `reached_stop` when the stop time was reached.

The runner refuses an invalid case or option, and an output folder that already holds
anything, before it writes. A restart (`--restart-from <state>`) continues a state of the
same case into its own new folder.
