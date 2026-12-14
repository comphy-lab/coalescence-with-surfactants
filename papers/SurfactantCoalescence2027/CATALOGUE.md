# Catalogue

Every figure and quoted number of *Sessile-drop coalescence with surfactants*, with the
runs, code, command and output that regenerate it and the scope of each regeneration.
Figure numbers follow the submitted manuscript.

Common to every run unless stated: \(\Gamma_0 = 0.8\), \(h_\infty = 10^{-4}\),
\(x \in [-3, 3]\), \(N = 5000\) initial quadratic elements, at most six refinement levels,
adaptive BDF2 with temporal error tolerance 1, first step 0.01, largest step 50, output
every 0.1. A run id `b<beta>-pe<Pe>-th<theta>[-g<Gamma0>][-hp<h_inf>]` names its physics;
`peinf` is \(Pe = \infty\). `campaign.csv` lists every run with its precursor thickness,
stop script and uses. The one exception to \(h_\infty = 10^{-4}\) is figure 12, which is
regenerated at \(h_\infty = 10^{-3}\), the precursor thickness of its archived initial
profile (`data/published/travelling/`). The campaign also lists a check run at
\(h_\infty = 10^{-4}\) (`b0.5-peinf-th20`); a check run that does not complete is left
out of the reduction, and its reason is recorded in `data/rerun/revision.json`.

`reduce_campaign.py` accepts a run only if its manifest matches the committed case, a
clean component commit, the pinned pyoomph commit and exactly the options of its run
script, it was a fresh run, and it reached the script's stop time.

Commands are run from this folder. `<run-root>` holds one folder per run id.

| Step | Command | Output |
|---|---|---|
| run one case | `./run_t<T>.sh <run-root> <run-id>` | `<run-root>/<run-id>/` |
| per-run series | `python ../../postProcess/reduce_run.py <run-root>/<run-id> cases/<run-id>.json --compress` | `<run-root>/<run-id>/series.csv` |
| reduce campaign | `make reduce RUN_ROOT=<run-root> [EXCLUDE='RUN_ID=REASON']` (the committed data leave out the check run `b0.5-peinf-th20`; see `README.md`) | `data/rerun/` |
| one figure | `cd figure-scripts && python fig_<name>.py` | the `output/` file in the figure's row |
| quoted numbers | `make results` | `output/results.json` |
| estimators on the submitted data | `make published-check` | `output/results-published.json` |

## Figures

Each figure carries one of these scopes:

- **Rerun**: regenerated from the listed campaign runs at the parameters and times stated
  in the manuscript.
- **Rerun, different stated parameter**: regenerated from a run whose parameter differs
  from the manuscript's general statement; the difference is given in the row.
- **Generated subset**: the script renders the listed runs at the parameters and times
  given in the row. The data behind the submitted panel are not archived here, and the
  rendered panel is not presented as a reproduction of it.
- **Archived reference data**: the values behind the submitted panel are kept unchanged
  in `data/published/` as a reference copy and are not plotted. The script plots the
  rerun data named in the row, which is not presented as a reproduction of the submitted
  panel.
- **Not rerunnable**: hand-drawn artwork, neither produced nor distributed here.

| Fig. | Scope | Runs (stop time) | Reduced data | Script | Output |
|---|---|---|---|---|---|
| 1 | not rerunnable (hand-drawn schematic) | none | — | — | — |
| 2 | (a, b) rerun; the schematic strip above them is not rerunnable | `b0.1-pe1-th20` (100) | `profiles/fig-earlyTime/` at t = 0.1, 10 | `fig_earlyTime.py` | `output/fig-earlyTime.pdf` |
| 3 | rerun | `b0.1-pe1-th10` (20), `b0.1-pe1-th20` (100) | `profiles/fig-earlyTimeCollapse/` at t = 4, 5, …, 15 (θ = 10°) and 1.0, 1.1, …, 2.0 (θ = 20°) | `fig_earlyTimeCollapse.py` | `output/fig-earlyTimeCollapse.pdf` |
| 4 | rerun; archived neck histories in `data/published/lowPe/` | β ∈ {0.5, 0.8} × Pe ∈ {1, 10}: θ = 10° (1000), θ = 20° (250) | `lowpe_neck.csv` | `fig_lowPe.py` | `output/fig-lowPe.pdf` |
| 5 | (b) archived reference data: `fig_xfVSPe.py` plots the rerun values in `xf.csv`, with a least-squares fit over \(1 \le Pe \le 10\); `data/published/xf_vs_Pe.csv` is a reference copy, not plotted; (a) not rerunnable (definition sketch) | θ = 20°, β ∈ {0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5}, 15–21 values of Pe from 1 to 10⁴ (100; longer where shared) | `xf.csv` | `fig_xfVSPe.py` | `output/fig-xfVSPe.pdf` (panel b) |
| 6 | rerun | `b0.1-pe1000-th20`, `b0.5-pe1000-th20` (100) | `profiles/fig-Pe1000_snapshots/` | `fig_Pe1000_snapshots.py` | `output/fig-Pe1000_snapshots.pdf` |
| 7 | generated subset at t = 30 (every panel) | as figure 6 | `profiles/fig-Pe1000/` at t = 30 for `b0.1-pe1000-th20` and `b0.5-pe1000-th20`, exported on \(\lvert x\rvert \le 1.05\) so that \(\chi\) over \([-1, 1]\) is computable; the t = 10 export of the same runs feeds the quoted-number snapshot | `fig_Pe1000.py` | `output/fig-Pe1000.pdf` |
| 8 | rerun; archived values in `data/published/chi_max.csv`, `data/published/chi-beta0.1/`, `data/published/chi-beta0.5/` | θ = 20°, β ∈ {0.05, 0.1, 0.125, 0.15, 0.175, 0.2, 0.25, 0.5} × 16 values of Pe from 10 to 1000 (100) | `chi_max.csv`, `chi_beta0.1.csv` | `fig_chi_analysis.py` | `output/fig_chi_analysis.pdf` |
| 9 | (a) rerun; (b) generated subset at t = 100 | `b0.1-pe1000000-th20` (100) | `profiles/fig-shock/` at t = 10, 20, 100 | `fig_shock.py` | `output/fig-shock.pdf` |
| 10 | (b, c) generated subset at t = 5, 10, 15, 20, 25; (a) not rerunnable (sketch) | `b0.1-pe1-th20` (100) | `profiles/fig-tbl/` at t = 5, 10, 15, 20, 25 | `fig_tbl.py` | `output/fig-tbl.pdf` (panels b, c) |
| 11 | generated subset at t = 30 | as figure 6 | `profiles/fig-vorticity/` at t = 30 | `fig_vorticity.py` | `output/fig-vorticity.pdf` |
| 12 | rerun, different stated parameter: \(h_\infty = 10^{-3}\) instead of \(10^{-4}\); archived profiles in `data/published/travelling/` | `b0.5-peinf-th20-hp0.001` (500); check run `b0.5-peinf-th20` (500) | `profiles/fig-travelling/` at t = 0, 40, 100; `travelling_neck.csv` | `fig_travelling.py` | `output/fig-travelling.pdf` |

In figure 5, \(x_f\) is the largest neck position \(x_0(t)\) over the outputs with
\(0 \le t \le 100\); the neck is the local minimum of \(h\) closest to \(x = 0\) among
the minima whose prominence is at least 1 % of the height range, and \(x_0 = 0\) when
there is no such minimum (`coalescence_surfactants.analysis.neck`). \(x_f\) is a maximum
over this window only. `xf.csv` records \(x_f\) and the time \(t_f\) at which it is
first attained; a \(t_f\) before \(t = 100\) leaves open whether \(x_0\) held its
maximum to the end of the window or receded, so no point is marked as limited by the
window. The line is a least-squares fit to these data, not a scaling law; `make results`
writes its coefficients to `output/results.json`.

The flow fields in figures 2, 6, 9 and 11 are the leading-order lubrication velocity
\(u = \tfrac12\partial_x p\,z(z-2h) - \beta\,\partial_x\Gamma\,z\), with \(w\) from
continuity and vorticity \(\omega = \partial_x p\,(z-h) - \beta\,\partial_x\Gamma\)
(`coalescence_surfactants.analysis.reconstruct_flow`), evaluated from the saved profiles.

## Quoted numbers

The Quantity and Where columns cite the manuscript; the remaining columns describe the
check applied to the data.

| Quantity | Where | Definition and evidence | Code | Output key in `results.json` |
|---|---|---|---|---|
| \(c_v = 0.273\) | §3.2; appendix B | \(V/3\) with \(V = 0.818809\) taken from Hernández-Sánchez et al. (2012). Not recomputed: the shooting code takes \(V\) as input. The rerun tests the prediction \(h_0 = c_v(1-\beta\Gamma_0/2)\theta^4 t\) by the fitted slope of \(h_0/\theta^4\) on \(0.5 \le t \le 5\) | `results.py: growth_slopes` | `c_v_clean`, `neck_growth` |
| Collapse of figure 4b within about 10 % over \(0.3 \lesssim t \lesssim 30\) | §3.2 | per low-\(Pe\) run, \(\lvert h_0/(c_v(1-\beta\Gamma_0/2)\theta^4 t) - 1\rvert\) on \(0.3 \le t \le 30\) with \(c_v = V/3\): largest and median value and the fraction of samples within 10 % | `results.py: collapse_residual` | `collapse_residual` |
| Clean limit recovers \(h_0 = 0.273\,\theta^4 t\) | §2.2 | same slope for the two \(\beta = 0\) runs `b0-pe1-th{10,20}-g0` (stop 20) | `results.py: growth_slopes` (on `clean_neck.csv`) | `clean_limit` |
| \(C \approx 8.4\) | §3.3, figure 4d | the estimator behind the submitted value: \(x_0\) divided by \(c_v'\beta\Gamma_0 Pe^{1/2}/(3\sqrt\pi)\) with \(c_v' = 0.272(1-\beta\Gamma_0/2)\theta^4\); each run cut at a fixed time (300 for θ = 10°; 42, 55, 30, 45 for the θ = 20° runs); samples whose 7-point local log–log slope lies within 0.5 of 3/2 kept if at least 10; each run's time origin shifted to its first kept sample; samples beyond t = 50 dropped; \(\log C\) the pooled mean of \(\log(x_0/x_a) - \tfrac32\log(t-t_0)\). Reported beside it: the same ratio with \(c_v = V/3\), no shift, on \(1 \le t \le 10\). Figure 4d draws \(C t^{3/2}\) without the shift, as a guide carrying this prefactor | `results.py: fit_C_submitted_method, fit_C_fixed_window` | `x0_prefactor_submitted_method`, `x0_prefactor_fixed_window` |
| \(x_f \sim \beta Pe\) at low \(Pe\) | §4.1, figure 5 | least-squares fit of \(\log(x_f/\beta)\) against \(\log Pe\) to every point with \(1 \le Pe \le 10\), all \(\beta\) pooled, the line drawn in figure 5(b); \(x_f = \max x_0(t)\) over \(0 \le t \le 100\) | `results.py: low_pe_fit` | `xf.low_pe_fit` (slope also as `xf.low_pe_slope`) |
| \(\beta_c\) between 0.1 and 0.15 (θ = 20°, §4.2); \(\beta_c \approx 0.15\) (§6) | §4.2, §6 | the quoted bracket is the excursion criterion (`beta_c.from_xf`); the cancellation criterion (`beta_c.from_chi`) is an independent check reported separately, and the two need not coincide. Excursion: \(x_f(Pe)\) falls when its value at the largest \(Pe\) is more than 10 % below its maximum over \(Pe \ge 50\); the bracket is the largest falling \(\beta\) and the next larger rising \(\beta\). Cancellation: with \(\chi_{\max}\) taken over \(t \le 100\), \(\beta\) is cancelling when \(\chi_{\max} \ge 0.01\) at some \(Pe\), one-signed when every \(\chi_{\max}\) is defined and below 0.01, and otherwise undetermined | `results.py: xf_results, chi_results` | `beta_c`, `xf`, `chi` |
| \(\widetilde{M}_c \approx 1.0\)–\(1.5\) | §4.2 | the reduced Marangoni number \(3\beta\Gamma_0/[2(1-\beta\Gamma_0/2)\theta^2]\) of Karpitschka et al. (2014) at the two ends of the excursion bracket of \(\beta_c\), θ = 20° | `results.py: reduced_marangoni` | `reduced_marangoni_c` |
| \(\chi \approx 0.18\) for the snapshot of figure 7(e) (\(\beta = 0.1\)); \(\chi_{\max} \approx 0.18\) at \(Pe = 1000\) (figure 8) | §4.3 | \(\chi(t)\) for \(\beta = 0.1\), \(Pe = 1000\) at \(t = 10\), and its maximum over \(t \le 100\) with the time of the maximum, reported separately. Figure 7 is drawn at \(t = 30\), so the value at \(t = 10\) is a separate check, not an evaluation of the drawn panel | `results.py: chi_quoted_check` | `chi_beta0.1_pe1000` |
| Velocity reversal at \(x \simeq 0.2\), local maximum of \(\Gamma\) and two-lobed \(T\) for \(\beta = 0.1\); one-signed \(u_s\) and \(T\), monotonic \(\Gamma\) for \(\beta = 0.5\) | §4.3, figure 7 | at \(Pe = 1000\), \(t = 10\) (the t = 10 export of `profiles/fig-Pe1000/`), within \(\lvert x\rvert < 1\): zeros of \(u_s\), interior maxima of \(\Gamma\), sign changes of \(T\), and \(\chi\). Figure 7 is drawn at \(t = 30\), so this is a separate check, not an evaluation of the drawn panel | `results.py: snapshot` | `snapshot_t10` |
| \(h_\infty\) of figure 12 | figure 12 | the figure run is at \(h_\infty = 10^{-3}\); the check run `b0.5-peinf-th20` at \(10^{-4}\) is listed in `campaign.csv`. A check run can be left out with `make reduce RUN_ROOT=<run-root> EXCLUDE='RUN_ID=REASON'`; excluded check runs and their reasons are listed in `revision.json` | `reduce_campaign.py` | `revision.json: excluded` |

`make results` applies the estimators in `results.py` to the rerun data and
`make published-check` applies them to `data/published/`, so that each estimator can be
checked against the submitted curves; `make published-check` runs every `results.py`
estimator except `clean_limit` and `snapshot_t10`, whose inputs are not in the archive.
Both write the computed values as they are. The table maps each quoted number to its
estimator and does not by itself confirm the quoted value. The figure-12 check is
recorded by the reducer (its row above); the numerical-sensitivity comparison has its own
section below.

## Numerical sensitivity

`../../verificationCases/numerical-sensitivity/` compares runs of two cases,
(β, Pe) = (0.1, 1) and (0.3, 1000) at θ = 20°, in which one numerical parameter (initial
mesh, domain length or precursor thickness) differs from the production options. Its
README lists the comparisons and the differences `compare.py` computes; the command is
`python compare.py <run-root> [--csv <file>]` from that folder, and it is not part of the
`make` targets here.

## Data from the submitted figures

`data/published/` holds the archived reduced data behind the submitted figures where
they were kept (see its README), unchanged, so that each rerun curve can be compared
with its archived counterpart. The submitted figure files are not distributed here.
