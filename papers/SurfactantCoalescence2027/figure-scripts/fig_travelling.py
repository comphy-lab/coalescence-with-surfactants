#!/usr/bin/env python3
"""Figure 12, rerun at h_inf = 1e-3 (stated exception): purely advective limit 1/Pe = 0, beta = 0.5, theta = 20 deg.

(a) h(x, t) and (b) Gamma(x, t) at t = 0, 40, 100; (c) x0(t) with a guide x0 ~ t.
"""

import numpy as np

from _common import arguments, panel_label, plt, profile, save, style, table

RID = "b0.5-peinf-th20-hp0.001"  # h_inf = 1e-3, the stated exception in CATALOGUE.md
STYLE = {0.0: ("#1f77b4", 2.0), 40.0: ("#d9541e", 1.6), 100.0: ("#edb120", 1.6)}


def main() -> None:
    args = arguments(__doc__.splitlines()[0])
    style()
    fig = plt.figure(figsize=(5.3, 3.2))
    ax_a = fig.add_axes([0.08, 0.56, 0.4, 0.38])
    ax_b = fig.add_axes([0.08, 0.1, 0.4, 0.38], sharex=ax_a)
    ax_c = fig.add_axes([0.62, 0.1, 0.34, 0.5])
    for time, (colour, width) in STYLE.items():
        prof = profile(args, "fig-travelling", RID, time)
        ax_a.plot(prof.x, prof.h, color=colour, lw=width, label=rf"$t={prof.time:g}$")
        ax_b.plot(prof.x, prof.Gamma, color=colour, lw=width)
    neck = table(args, "travelling_neck.csv")
    neck = neck[(neck["run_id"] == RID) & (neck["t"] > 0) & (neck["x0"] > 0)]
    ax_c.loglog(neck["t"], neck["x0"], "o", color="#f08080", ms=2)
    t = np.array([0.5, 25.0])
    ax_c.loglog(t, 0.025 * t, "k", lw=1.0)
    ax_c.text(1.0, 0.12, r"$x_0\propto t$")
    ax_a.set(xlim=(-2, 2), ylim=(0, None), ylabel=r"$h$")
    ax_b.set(ylim=(0, 1), xlabel=r"$x$", ylabel=r"$\Gamma$")
    ax_c.set(xlabel=r"$t$", ylabel=r"$x_0$")
    ax_a.legend(loc="center left", bbox_to_anchor=(1.3, 0.6), frameon=False)
    for ax, letter in zip((ax_a, ax_b, ax_c), "abc"):
        panel_label(ax, letter)
    save(fig, args, "fig-travelling")


if __name__ == "__main__":
    main()
