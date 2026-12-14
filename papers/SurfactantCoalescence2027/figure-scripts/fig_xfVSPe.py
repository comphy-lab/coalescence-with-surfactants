#!/usr/bin/env python3
"""Figure 5(b) regenerated from data/rerun/xf.csv: x_f/beta against Pe, theta = 20 deg.

x_f is the largest neck position x0(t) over the outputs with 0 <= t <= 100
(``reduce_campaign.py``). The neck is the local minimum of h closest to x = 0 among the
minima whose prominence is at least 1 % of the height range, and x0 = 0 when there is no
such minimum (``coalescence_surfactants.analysis.neck``). x_f is a maximum over this
window only. xf.csv records x_f and the time t_f at which it is first attained; a t_f
before t = 100 leaves open whether x0 held its maximum to the end of the window or
receded, so no point is marked as limited by the window. The black line is a
least-squares fit of log(x_f/beta) against log Pe to every point with 1 <= Pe <= 10,
all beta pooled (``results.low_pe_fit``): a fit to these data, not a scaling law.
``make results`` writes its coefficients to output/results.json (key
``xf.low_pe_fit``). The archived values in data/published/xf_vs_Pe.csv are a reference
copy and are not plotted. Panel (a) of the manuscript figure is a hand-drawn definition
sketch and is not produced.
"""

import numpy as np

from _common import arguments, panel_label, plt, save, style, table
from results import XF_LOW_PE, low_pe_fit

BETAS = [0.5, 0.4, 0.3, 0.2, 0.15, 0.1, 0.05]


def main() -> None:
    args = arguments(__doc__.splitlines()[0])
    style()
    xf = table(args, "xf.csv")
    fig, ax = plt.subplots(figsize=(3.2, 2.6))
    ax.axvspan(1, 50, color="#7ec8f2", alpha=0.6, lw=0)
    ax.axvspan(50, 1.2e4, color="#b8f5b0", alpha=0.6, lw=0)
    cmap = plt.get_cmap("RdYlBu_r")
    for i, beta in enumerate(BETAS):
        group = xf[np.isclose(xf["beta"], beta)].sort_values("Pe")
        ax.loglog(group["Pe"], group["x_f"] / beta, "o", ms=3.5, mec="k", mew=0.5,
                  color=cmap(1 - i / (len(BETAS) - 1)), label=rf"$\beta={beta:g}$")
    fit = low_pe_fit(xf)
    pe = np.logspace(np.log10(XF_LOW_PE[0]), np.log10(XF_LOW_PE[1]), 20)
    ax.loglog(pe, np.exp(fit["intercept"]) * pe ** fit["slope"], "k", lw=1.0,
              label=r"fit, $1\le Pe\le 10$")
    ax.text(3, 0.015, r"Low $Pe$")
    ax.text(150, 0.015, r"High $Pe$")
    ax.set(xlim=(1, 1.2e4), ylim=(1e-2, 2), xlabel=r"$Pe$", ylabel=r"$x_f/\beta$")
    ax.legend(loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False)
    panel_label(ax, "b")
    save(fig, args, "fig-xfVSPe")


if __name__ == "__main__":
    main()
