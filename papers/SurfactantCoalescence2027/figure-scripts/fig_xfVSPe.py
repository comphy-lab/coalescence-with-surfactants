#!/usr/bin/env python3
"""Rerun x_f/beta against Pe, theta = 20 deg; figure 5(b) reference values are archived in data/published/xf_vs_Pe.csv.

x_f = max x0(t) over t <= 100, from ``reduce_campaign.py``; the rendered panel is a
generated subset, not a reproduction of the submitted panel. Panel (a) of the manuscript
figure is a hand-drawn definition sketch and is not produced.
"""

import numpy as np

from _common import arguments, panel_label, plt, save, style, table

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
    pe = np.array([1.0, 8.0])
    ax.loglog(pe, 0.08 * pe, "k", lw=1.0)
    ax.text(1.6, 0.35, r"$\propto Pe$")
    ax.text(3, 0.015, r"Low $Pe$")
    ax.text(150, 0.015, r"High $Pe$")
    ax.set(xlim=(1, 1.2e4), ylim=(1e-2, 2), xlabel=r"$Pe$", ylabel=r"$x_f/\beta$")
    ax.legend(loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False)
    panel_label(ax, "b")
    save(fig, args, "fig-xfVSPe")


if __name__ == "__main__":
    main()
