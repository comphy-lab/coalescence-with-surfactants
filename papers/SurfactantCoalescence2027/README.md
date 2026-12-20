# SurfactantCoalescence2027

Reproduction materials for *Sessile-drop coalescence with surfactants* (J. Talukdar,
D. Rocha, C. Diddens, J. H. Snoeijer, D. Lohse and V. Sanjay; submitted to the *Journal of
Fluid Mechanics*). [`CATALOGUE.md`](CATALOGUE.md) maps every figure and every quoted
number to its runs, code, command and output, and labels each figure by scope: rerun at
the stated parameters, rerun with a stated different parameter, generated subset,
selected measurements, archived reference data, or hand-drawn and not rerunnable.

## Layout

| Path | Contents |
|---|---|
| `campaign.py`, `campaign.csv`, `cases/` | the campaign case list: run id, physics, run script and the figures or checks each run feeds |
| `run_t{20,100,250,500,1000}.sh` | production options; each takes `<run-root> <run-id>` and writes `<run-root>/<run-id>/` |
| `reduce_campaign.py` | checks every run and writes the curve-level data in `data/rerun/` |
| `data/figure5b/peaks.csv` | selected geometric neck maxima for figure 5(b), independent of the short campaign |
| `data/rerun/` | reduced data from the rerun; `data/published/` the historical comparison data |
| `figure-scripts/` | one script per regenerated figure (panels and scope in `CATALOGUE.md`), `results.py` for the quoted numbers, `_common.py` shared helpers |
| `output/` | rendered figures and `results.json` (ignored) |

## Reproducing

From this directory, use `make fig_xfVSPe` for figure 5(b) and `make fig_Pe1000`
for figure 7. These targets render the committed measurements with the environment
in step 1. The first target uses the [selected peaks](data/README.md) on the longer
domains. Steps 2 and 3 rebuild the original campaign, including the earlier
100-time-unit comparison. They cannot reconstruct the selected peaks from raw
histories. The two reductions share a parameter grid and have separate inputs.

1. Build the pinned environment from the repository's `pyproject.toml` and `uv.lock`.
   Rendering the figures also needs a system LaTeX installation (`latex` with `amsmath` and `lmodern`
   and the Computer Modern Type 1 fonts), which the Python environment does not provide;
   `make render-check` confirms it works before any run is started.
2. From this folder, with the environment's `python` first on `PATH`, run every campaign
   row and reduce each run that completes:

   ```bash
   RUN_ROOT=<run-root>
   tail -n +2 campaign.csv | while IFS=, read -r rid beta pe g0 th hinf script uses; do
     if ./"$script" "$RUN_ROOT" "$rid" < /dev/null; then
       python ../../postProcess/reduce_run.py "$RUN_ROOT/$rid" "cases/$rid.json" --compress
     else
       echo "$rid did not complete" >&2
     fi
   done
   ```

   The rows are independent; run them in parallel where resources allow. Every row that
   feeds a figure or a quoted number must complete. The one check run,
   `b0.5-peinf-th20` (\(h_\infty = 10^{-4}\) beside figure 12), need not.
3. Reduce the campaign and render. The committed `data/rerun/` was reduced with the
   check run left out:

   ```bash
   make reduce RUN_ROOT="$RUN_ROOT" EXCLUDE='b0.5-peinf-th20=check run did not reach its declared stop time'
   make all
   ```

   Without `EXCLUDE`, `make reduce` requires the check run to have completed.

`make figures` alone re-renders from the committed tables and profiles. `make check` confirms
that `cases/` and `campaign.csv` match `campaign.py`.

Data are released under CC BY 4.0 ([`LICENSE-DATA.md`](LICENSE-DATA.md)).
