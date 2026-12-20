#!/usr/bin/env python3
"""Figure 9: surfactant front at beta = 0.1, Pe = 1e6, theta = 20 deg; (a) rerun, (b) generated subset at t = 100.

(a) Film at t = 10 and 20; (b) Gamma and u_s at t = 100, with the leading edge x_s from
``coalescence_surfactants.analysis.front_position`` (first node right of the neck where
Gamma < 1e-3).
"""

import numpy as np

from _common import arguments, film, panel_label, plt, profile, save, style
from coalescence_surfactants.analysis import front_position, surface_velocity

RID, BETA = "b0.1-pe1000000-th20", 0.1


def main() -> None:
    args = arguments(__doc__.splitlines()[0])
    style()
    fig = plt.figure(figsize=(5.3, 4.6))
    top = [fig.add_axes([0.08 + 0.47 * i, 0.55, 0.4, 0.38]) for i in range(2)]
    bottom = fig.add_axes([0.12, 0.08, 0.74, 0.32])
    for ax, time in zip(top, (10.0, 20.0)):
        prof = profile(args, "fig-shock", RID, time)
        mesh, line = film(ax, prof, BETA, umax=0.02, gmax=0.8, xlim=(-0.3, 0.3), zmax=0.17)
        ax.set_title(rf"$t={prof.time:g}$")
    top[0].set_ylabel(r"$z$")
    panel_label(top[0], "a")
    fig.colorbar(line, ax=top[0], orientation="horizontal", pad=0.2, label=r"$\Gamma$")
    fig.colorbar(mesh, ax=top[1], orientation="horizontal", pad=0.2,
                 label=r"$\lVert\boldsymbol{u}\rVert$")
    prof = profile(args, "fig-shock", RID, 100.0)
    _, _, u_s = surface_velocity(prof, BETA)
    bottom.plot(prof.x, prof.Gamma, "k", lw=1.8)
    twin = bottom.twinx()
    twin.plot(prof.x, u_s, color="#1b7a96", lw=1.2)
    twin.set_ylabel(r"$u_s$", color="#1b7a96")
    x_s = front_position(prof)
    if np.isfinite(x_s):
        bottom.axvline(x_s, color="r", ls=":", lw=1.5)
    bottom.set(xlim=(-0.25, 1.6), ylim=(0, 0.8), xlabel=r"$x$", ylabel=r"$\Gamma$")
    panel_label(bottom, "b")
    save(fig, args, "fig-shock")


if __name__ == "__main__":
    main()
