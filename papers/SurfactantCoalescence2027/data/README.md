# Data

## Figure 5(b)

`figure5b/peaks.csv` contains one selected observation per pair of β and Pe.
The calculations use θ = 20°, Γ₀ = 0.8 and a precursor thickness of 0.0001.
The extended runs used solver revision `bebb3b1ba9828a6affa3abf1deb9cba8e6d431eb`
and pyoomph `daf24dd53fd50ba1eab60d9804075548a6802792`. The per-run manifests
are outside this package. [revision.json](rerun/revision.json) records the
same revisions for the original campaign only.
The domain lengths, meshes and observation windows differ from the short campaign.

- `x_f` is the largest supported rightward position of the same geometric neck,
  measured from first contact. Divide by β once for the plotted ordinate.
- `Lx` is the length of the centred domain, `N` the initial element count and
  `dx_peak` the local nodal spacing at the peak.
- `peak_first` and `peak_last` delimit the first and last samples attaining that
  position. `field_before` and `field_after` bracket the peak with saved profiles.
  `trusted_end` is the end of the usable track. All times are dimensionless.

The peak must be followed by a retreat and supported by the geometric minimum
in the saved fields within one local spacing. A lost neck or a maximum at the
end of the track does not qualify. These are finite observations. A later,
larger excursion is possible. Selection favours the widest tested domain,
then finer local spacing. For β = 0.5 at Pe = 1000 and 10000, the matched
coarse peaks agreed across lengths 12 and 18, so the finer length-12
measurements are used. This selection does not establish convergence.

The table supports reproduction of the panel and its excursion diagnostic.
The extended trajectories and field tracking are outside this package.
`make reduce` writes only the original campaign reduction.

## Campaign and historical data

- `rerun/` holds the curve-level data the figure scripts plot, written by
  `reduce_campaign.py` from the campaign's run folders. Every file derives from runs
  whose `run-manifest.json` matched the committed case file, a clean component commit
  and a recorded pyoomph commit, and which reached their declared stop time.
  - `lowpe_neck.csv`, `travelling_neck.csv`, `clean_neck.csv`: `run_id, t, h0, x0`, the
    neck height and position at every output.
  - `xf.csv`: `run_id, beta, Pe, x_f, t_f`, the maximum of `x0(t)` over `t <= 100` and its
    time. This short-window comparison is separate from figure 5(b).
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
- `published/` holds historical reduced data, kept unchanged for comparison with `rerun/`. See `published/README.md`.

Lengths are scaled by the drop contact radius, times by the visco-capillary time and
`Gamma` by the saturation concentration; `x = 0` is the initial contact point.
