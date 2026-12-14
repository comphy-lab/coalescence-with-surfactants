#!/usr/bin/env python3
"""Early-time bridge flow, beta = 0.1, Pe = 1, theta = 20 deg (manuscript figure 2a,b).

Panels: film at t = 0.1 and t = 10 with the reconstructed lubrication velocity. The
schematic above these panels in the manuscript figure is drawn by hand and not produced.
"""

from _common import arguments, film, panel_label, plt, profile, save, style

RID, BETA = "b0.1-pe1-th20", 0.1


def main() -> None:
    args = arguments(__doc__.splitlines()[0])
    style()
    fig, axes = plt.subplots(1, 2, figsize=(5.3, 2.6), sharey=True)
    for ax, time, label in zip(axes, (0.1, 10.0), "ab"):
        prof = profile(args, "fig-earlyTime", RID, time)
        mesh, line = film(ax, prof, BETA, umax=0.01, gmax=1.0, xlim=(-0.3, 0.3), zmax=0.17)
        ax.set_title(rf"$t={prof.time:g}$")
        panel_label(ax, label)
    axes[0].set_ylabel(r"$z$")
    fig.colorbar(line, ax=axes[0], orientation="horizontal", pad=0.22, label=r"$\Gamma$")
    fig.colorbar(mesh, ax=axes[1], orientation="horizontal", pad=0.22,
                 label=r"$\lVert\boldsymbol{u}\rVert$")
    save(fig, args, "fig-earlyTime")


if __name__ == "__main__":
    main()
