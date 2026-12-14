# Data

- `rerun/` holds the curve-level data the figure scripts plot, written by
  `reduce_campaign.py` from the campaign's run folders. Every file derives from runs
  whose `run-manifest.json` matched the committed case file, a clean component commit
  and a recorded pyoomph commit, and which reached their declared stop time.
  - `lowpe_neck.csv`, `travelling_neck.csv`, `clean_neck.csv`: `run_id, t, h0, x0`, the
    neck height and position at every output.
  - `xf.csv`: `run_id, beta, Pe, x_f, t_f`, the maximum of `x0(t)` over `t <= 100` and its
    time.
  - `chi_max.csv`: `run_id, beta, Pe, chi_max, t_chi_max`, the maximum over `t <= 100`.
  - `chi_beta0.1.csv`: `Pe, t, chi` for the beta = 0.1 cancellation runs.
  - `profiles/<figure>/<run-id>_t<time>.csv`: the fields `x, h, p, Gamma` (or a subset)
    of one output inside the plotted window; `profiles/index.json` gives each file's run
    and the output time actually used (the output nearest the requested time).
  - `revision.json`: the single component commit and pyoomph commit of every run.
    The recorded component commit, `bebb3b1`, is not part of the published history. The
    files a run executes are identical in that commit and in this history: the library
    `src/coalescence_surfactants/` apart from the post-processing module `analysis.py`,
    `simulationCases/`, `pyproject.toml`, `uv.lock`, and this package's `cases/`,
    `campaign.csv` and `run_t*.sh`.
- `published/` holds the reduced data behind the manuscript figures as they were
  submitted, kept unchanged for comparison with `rerun/`. See `published/README.md`.

Lengths are scaled by the drop contact radius, times by the visco-capillary time and
`Gamma` by the saturation concentration; `x = 0` is the initial contact point.
