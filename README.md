# Sessile-drop coalescence with insoluble surfactant

## Problem

Two viscous sessile drops of contact radius \(L\) and contact angle \(\theta\) touch at
\(x = 0\) on a planar substrate covered by a precursor film of thickness \(h_\infty\). The
left drop carries an insoluble surfactant at uniform coverage \(\Gamma_0\); the right drop
is clean. The code solves the long-wave (lubrication) equations for the film height
\(h(x,t)\), the pressure \(p(x,t)\) and the interfacial concentration \(\Gamma(x,t)\), with
the linear equation of state \(\sigma = 1 - \beta\Gamma\):

$$
\partial_t h - \partial_x\!\left(\tfrac{h^3}{3}\partial_x p + \tfrac{\beta h^2}{2}\partial_x\Gamma\right) = 0,\qquad
p = -\partial_x\!\left[(1-\beta\Gamma)\,\partial_x h\right],
$$

$$
\partial_t\Gamma - \partial_x\!\left(\tfrac{h^2\Gamma}{2}\partial_x p + \beta h\Gamma\,\partial_x\Gamma + \tfrac{1}{Pe}\partial_x\Gamma\right) = 0 .
$$

Lengths are scaled by \(L\), time by the visco-capillary time \(L\mu/\sigma_0\), pressure by
\(\sigma_0/L\) and \(\Gamma\) by the maximum coverage \(\Gamma_\infty\) (the reference coverage
`Gamma_ref` named in each case file).

| Symbol | Meaning |
|---|---|
| \(\beta\) | surfactant strength \(a\Gamma_\infty/\sigma_0\): fractional reduction of surface tension at coverage \(\Gamma_\infty\) |
| \(Pe\) | surface Péclet number \(\sigma_0 L/(\mu D_s)\); \(Pe = \infty\) removes surface diffusion |
| \(\Gamma_0\) | initial coverage of the left drop, in units of \(\Gamma_\infty\) |
| \(\theta\) | contact angle, setting the spherical-cap initial shapes centred at \(x = \pm 1\) |
| \(h_\infty\) | precursor-film thickness, which regularises the contact lines |

## Layout

| Path | Contents |
|---|---|
| `src/coalescence_surfactants/` | equations, problem class, case validation, run-output analysis, similarity profile, provenance |
| `simulationCases/` | the entry point `run_coalescence.py` and the default case `coalescence.json` |
| `verificationCases/numerical-sensitivity/` | sensitivity of the neck diagnostics to mesh, domain length and precursor thickness |
| `postProcess/reduce_run.py` | per-run time series of the neck diagnostics; optional compression of profiles |
| `papers/SurfactantCoalescence2027/` | campaign, reduced data, figure scripts and catalogue for the accompanying paper |
| `testCases/` | unit tests of the case schema, runner options and run scripts |

## Method

pyoomph finite elements on a uniform line mesh of \(N\) quadratic (`C2`) elements over
\([-L_x/2, L_x/2]\), with spatial adaptivity driven by an error estimator on \(h\) and
adaptive BDF2 time stepping controlled by a temporal error tolerance. Natural boundary
conditions at the domain ends give zero flux and \(\partial_x h = 0\). Profiles of
\(x, h, p, \Gamma\) are written at a fixed output step. The neck is the prominent local
minimum of \(h\) closest to \(x = 0\); \(x_0(t)\) is its position and \(h_0(t)\) its height.

## Running

The environment is pinned by `pyproject.toml` and `uv.lock` (Python 3.13 and a tagged
pyoomph revision built from source).

```bash
python simulationCases/run_coalescence.py simulationCases/coalescence.json --out <new folder>
python postProcess/reduce_run.py <run folder> simulationCases/coalescence.json
python -m unittest discover -s testCases -t .
```

`simulationCases/README.md` lists the case fields and runner options;
`papers/SurfactantCoalescence2027/README.md` describes how to rerun the paper's campaign and
regenerate its figures; its `CATALOGUE.md` states the scope of each figure.
