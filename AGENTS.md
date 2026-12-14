# AGENTS.md

Operating notes for this repository. Read `README.md` first for the problem and the
layout.

## Scientific rules

- The model is the long-wave (lubrication) limit for two touching sessile drops in a
  planar geometry with an insoluble surfactant and the linear equation of state
  \(\sigma = 1 - \beta\Gamma\). State \(\beta\), \(Pe\), \(\Gamma_0\), \(\theta\) and the
  precursor thickness \(h_\infty\) with every result. Results are not claims about
  contact-line physics, which the precursor film regularises.
- The reference case is \(\beta = 0.1\), \(Pe = 1\), \(\Gamma_0 = 0.8\),
  \(\theta = 20^\circ\), \(h_\infty = 10^{-4}\) (`simulationCases/coalescence.json`).
- The clean similarity eigenvalue \(V = 0.818809\) is taken from the literature;
  `src/coalescence_surfactants/similarity.py` shoots the profile for that value and does not
  determine \(V\). Do not describe the prefactor \(c_v = V/3\) as computed here.
- Scaling prefactors fitted to simulation output (for example the drift prefactor
  \(C\)) are fits over a stated time window, not derived constants; state the window and
  any time shift.
- Neck diagnostics follow `src/coalescence_surfactants/analysis.py`: the neck is the
  prominent local minimum closest to \(x = 0\), and \(x_f\) is the maximum of \(x_0(t)\)
  up to a stated time.
- Report verification, convergence and comparison with published data as separate tests.
  An independent group's published numerical solution of the same equations is
  validation (`validationCases/`), stated as code-to-code agreement, never as agreement
  with experiment or physical reality. An independent discretisation of the same problem
  in this repository is verification (`verificationCases/`).

## Repository rules

- Layout: library code in `src/coalescence_surfactants/`; the entry point
  `simulationCases/run_coalescence.py` and its default case in `simulationCases/`; each
  evidence folder owns its cases, run scripts and reference data; tools acting on run
  outputs in `postProcess/`; tests in `testCases/`. No `docs/`, no second cases tree and
  no runner at the repository root.
- An entry point is never named after the package: `simulationCases/coalescence_surfactants.py` would
  shadow `src/coalescence_surfactants/`, because a script's own folder is first on `sys.path`.
- `[tool.uv] package = false`, so `src/` is not installed. Runners and
  `testCases/__init__.py` put it on `sys.path`; run the tests from the repository root
  with `python -m unittest discover -s testCases -t .`.
- Every case is validated by `src/coalescence_surfactants/cases.py` before any output, and the
  validator names every problem. Keep `CASE_FIELDS_USED` in each runner and the
  case-schema table in `simulationCases/README.md` in step with the fields the runner
  reads.
- Every run writes `run-manifest.json` before any other output, binding the case hash,
  the component commit and the pyoomph commit, and never replaces it. Every run, fresh or
  restart, uses a new output folder.
- Study run scripts (`run_*.sh`) carry the exact production options and take the output
  folder as their argument; `testCases/` parses each against its runner's options. Name
  the script's folder `here` and the repository root `root`.
- Never commit run output, results, figures, run lists (`runs.toml`), `data-roots.toml`,
  run identities, archive paths, machine names, internal run numbers in code comments, or
  AI co-author trailers. Results and their discussion are not documented here; a
  published figure states only the solver commit and the pinned pyoomph version.
- Exception: `papers/<Slug><year>/` is the reproduction package of a paper. It holds the campaign
  case files and run scripts, curve-level reduced data (`data/rerun/`, `data/published/`),
  figure scripts and a catalogue mapping each figure and quoted number to its code and
  command and labelling each figure by the scope of its regeneration. Rendered figures go to its ignored `output/`; raw run folders never enter it.
- pyoomph is pinned in `pyproject.toml` and `uv.lock`. Change the pin only through the
  pinned-environment workflow and commit the lockfile with it. Local environment and
  build directories (`.venv*`, `.pyoomph-*`) are ignored.
- `CLAUDE.md` is local and ignored; this file is the committed operating manual.
- pyoomph's coordinate-aware integrals already carry the axisymmetric \(2\pi r\) measure;
  do not apply it twice.

## Documentation boundary

<!-- documentation-boundary-v1 -->

All content here, including this file, is public-candidate and uses calibrated research
prose. Provisional results, run records and debugging narrative do not belong in this
repository.
