#!/usr/bin/env python3
"""Generated subset for figure 10(b,c): diffusive relaxation of Gamma at t = 5-25, beta = 0.1, Pe = 1, theta = 20 deg.

(b) Gamma(x, t) for t = 5..25; (c) Gamma/Gamma0 against sqrt(Pe) x / (2 sqrt(t)) with
(1 - erf)/2. Panel (a) of the manuscript figure is a hand-drawn sketch and is not produced.
"""

import numpy as np
from scipy.special import erf

from _common import GAMMA0, arguments, panel_label, plt, profile, save, style

RID, PE, TIMES = "b0.1-pe1-th20", 1.0, (5.0, 10.0, 15.0, 20.0, 25.0)


def main() -> None:
    args = arguments(__doc__.splitlines()[0])
    style()
    fig, (ax_b, ax_c) = plt.subplots(1, 2, figsize=(5.3, 2.3))
    colours = plt.get_cmap("tab10").colors
    for time, colour in zip(TIMES, colours):
        prof = profile(args, "fig-tbl", RID, time)
        ax_b.plot(prof.x, prof.Gamma, color=colour, lw=1.4)
        eta = np.sqrt(PE) * prof.x / (2 * np.sqrt(prof.time))
        ax_c.plot(eta, prof.Gamma / GAMMA0, "o", color=colour, ms=1.5,
                  label=rf"$t={prof.time:g}$")
    eta = np.linspace(-2.2, 2.2, 200)
    ax_c.plot(eta, 0.5 * (1 - erf(eta)), "k", lw=1.5,
              label=r"$\tfrac12\left[1-\mathrm{erf}\left(\tfrac{\sqrt{Pe}x}{2\sqrt{t}}\right)\right]$")
    ax_b.set(xlim=(-3, 3), xlabel=r"$x$", ylabel=r"$\Gamma$")
    ax_c.set(xlim=(-2.2, 2.2), ylim=(0, 1.02), xlabel=r"$\sqrt{Pe}\,x/(2\sqrt{t})$",
             ylabel=r"$\Gamma/\Gamma_0$")
    ax_c.legend(loc="upper right", frameon=False, markerscale=3, fontsize=6)
    panel_label(ax_b, "b")
    panel_label(ax_c, "c")
    fig.tight_layout()
    save(fig, args, "fig-tbl")


if __name__ == "__main__":
    main()
