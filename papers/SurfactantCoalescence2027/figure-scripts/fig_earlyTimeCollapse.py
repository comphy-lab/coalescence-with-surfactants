#!/usr/bin/env python3
"""Self-similar bridge profiles, beta = 0.1, Pe = 1, theta = 10 and 20 deg (figure 3).

(a) h(x, t) near the neck; (b) h/(theta^4 t) against (x - x0)/(theta^3 t), with the
similarity profile c_v F(s), c_v = (V/3)(1 - beta Gamma0/2), V = 0.818809 taken from the
literature (``coalescence_surfactants.similarity``). Profiles are centred on the neck x0.
"""

import numpy as np
from matplotlib import cm, colors

from _common import GAMMA0, arguments, neck, panel_label, plt, profile, save, style
from coalescence_surfactants.similarity import profile as similarity

BETA = 0.1
SETS = [("b0.1-pe1-th10", 10.0, [float(t) for t in range(4, 16)], "Blues"),
        ("b0.1-pe1-th20", 20.0, [round(1.0 + 0.1 * i, 1) for i in range(11)], "hot_r")]


def main() -> None:
    args = arguments(__doc__.splitlines()[0])
    style()
    fig, (ax_a, ax_b) = plt.subplots(1, 2, figsize=(5.3, 3.3))
    fig.subplots_adjust(left=0.1, right=0.97, top=0.93, bottom=0.42, wspace=0.35)
    for k, (rid, theta_deg, times, cmap_name) in enumerate(SETS):
        theta = np.deg2rad(theta_deg)
        cmap = plt.get_cmap(cmap_name)
        norm = colors.Normalize(min(times), max(times))
        for time in times:
            prof = profile(args, "fig-earlyTimeCollapse", rid, time)
            x0, _ = neck(prof.x, prof.h)
            colour = cmap(0.15 + 0.85 * norm(prof.time))
            ax_a.plot(prof.x, prof.h, color=colour, lw=1.0)
            ax_b.plot((prof.x - x0) / (theta**3 * prof.time), prof.h / (theta**4 * prof.time),
                      color=colour, lw=1.0)
        bar = fig.colorbar(cm.ScalarMappable(norm=norm, cmap=cmap),
                           cax=fig.add_axes([0.25, 0.2 - 0.14 * k, 0.5, 0.025]),
                           orientation="horizontal")
        bar.set_label(rf"$t\ (\theta={theta_deg:g}^\circ)$")
    sim = similarity()
    c_v = sim.c_v(1 - BETA * GAMMA0 / 2)
    s = np.linspace(-1.0 / c_v, 1.0 / c_v, 401)
    ax_b.plot(c_v * s, c_v * sim.F(s), "k--", lw=1.2, label="Similarity solution")
    ax_a.set(xlim=(-0.1, 0.1), ylim=(0, 0.04), xlabel=r"$x$", ylabel=r"$h(x,t)$")
    ax_b.set(xlim=(-1, 1), ylim=(0, 1), xlabel=r"$(x-x_0)/(\theta^3 t)$",
             ylabel=r"$h/(\theta^4 t)$")
    ax_b.legend(loc="lower left", frameon=False)
    panel_label(ax_a, "a")
    panel_label(ax_b, "b")
    save(fig, args, "fig-earlyTimeCollapse")


if __name__ == "__main__":
    main()
