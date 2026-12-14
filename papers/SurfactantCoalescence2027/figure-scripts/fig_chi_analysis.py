#!/usr/bin/env python3
"""Stress cancellation chi over |x| < 1, theta = 20 deg (figure 8).

(a) chi(t) for beta = 0.1 and 250 <= Pe <= 1000, coloured by log10 Pe; (b) chi_max
against Pe for beta = 0.05, 0.1, 0.15, 0.25, 0.5.
"""

import numpy as np
from matplotlib import cm, colors

from _common import arguments, panel_label, plt, save, style, table

MARKERS = {0.05: ("o", "#1f1f7a"), 0.1: ("s", "#4b1f8f"), 0.15: ("D", "#8a2fb0"),
           0.25: ("^", "#b0b02f"), 0.5: ("v", "#e8e82f")}


def main() -> None:
    args = arguments(__doc__.splitlines()[0])
    style()
    fig, (ax_a, ax_b) = plt.subplots(1, 2, figsize=(5.3, 2.2))
    chi_t = table(args, "chi_beta0.1.csv")
    chi_t = chi_t[chi_t["Pe"] >= 250]
    norm = colors.Normalize(np.log10(250), 3.0)
    for pe, group in chi_t.groupby("Pe"):
        ax_a.plot(group["t"], group["chi"], color=cm.viridis(norm(np.log10(pe))), lw=1.0)
    top = chi_t.groupby("Pe")["chi"].max().max()
    ax_a.hlines(top, 30, 65, color="k", lw=2)
    ax_a.text(67, top, r"$\chi_{\max}$", va="center")
    bar = fig.colorbar(cm.ScalarMappable(norm=norm, cmap="viridis"), ax=ax_a)
    bar.set_label(r"$\log_{10}(Pe)$")
    ax_a.set(xlim=(0, 100), ylim=(0, 0.2), xlabel=r"$t$", ylabel=r"$\chi$")
    chi = table(args, "chi_max.csv")
    for beta, (marker, colour) in MARKERS.items():
        group = chi[np.isclose(chi["beta"], beta)].sort_values("Pe")
        ax_b.semilogx(group["Pe"], group["chi_max"], marker, color=colour, mec="k", mew=0.4,
                      ms=4, ls="none", label=rf"$\beta={beta:g}$")
    ax_b.set(xlabel=r"$Pe$", ylabel=r"$\chi_{\max}$", ylim=(-0.01, 0.36))
    ax_b.legend(loc="upper left", frameon=True)
    panel_label(ax_a, "a")
    panel_label(ax_b, "b")
    fig.tight_layout()
    save(fig, args, "fig_chi_analysis")


if __name__ == "__main__":
    main()
