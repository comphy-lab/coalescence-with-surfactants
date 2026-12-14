#!/usr/bin/env python3
"""Film snapshots at Pe = 1000, theta = 20 deg (figure 6): beta = 0.1 at t = 5, 10, 30
(top) and beta = 0.5 at t = 5, 20, 80 (bottom), laboratory frame."""

from _common import arguments, film, plt, profile, save, style

ROWS = [("b0.1-pe1000-th20", 0.1, (5.0, 10.0, 30.0)), ("b0.5-pe1000-th20", 0.5, (5.0, 20.0, 80.0))]


def main() -> None:
    args = arguments(__doc__.splitlines()[0])
    style()
    fig, axes = plt.subplots(2, 3, figsize=(5.3, 4.4), sharey=True)
    fig.subplots_adjust(left=0.1, right=0.98, top=0.9, bottom=0.25, hspace=0.75, wspace=0.12)
    for row, (rid, beta, times) in enumerate(ROWS):
        for col, time in enumerate(times):
            prof = profile(args, "fig-Pe1000_snapshots", rid, time)
            mesh, line = film(axes[row, col], prof, beta, umax=0.01, gmax=1.0,
                              xlim=(-0.4, 0.4), zmax=0.17, arrows=10)
            axes[row, col].set_title(rf"$t={prof.time:g}$")
        axes[row, 0].set_ylabel(r"$z$")
        axes[row, 0].text(-0.3, 1.25, rf"\textit{{{'ab'[row]}}}) $\beta={beta:g},\ Pe=1000$",
                          transform=axes[row, 0].transAxes)
        for ax in axes[row]:
            ax.set_xticks([-0.2, 0.0, 0.2])
    fig.colorbar(line, cax=fig.add_axes([0.1, 0.08, 0.4, 0.025]), orientation="horizontal",
                 label=r"$\Gamma$")
    fig.colorbar(mesh, cax=fig.add_axes([0.58, 0.08, 0.4, 0.025]), orientation="horizontal",
                 label=r"$\lVert\boldsymbol{u}\rVert$")
    save(fig, args, "fig-Pe1000_snapshots")


if __name__ == "__main__":
    main()
