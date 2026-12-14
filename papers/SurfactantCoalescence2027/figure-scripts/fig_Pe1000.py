#!/usr/bin/env python3
"""Generated subset for figure 7: surface velocity, Gamma and Marangoni stress at t = 30, Pe = 1000, theta = 20 deg.

Left column beta = 0.1, right column beta = 0.5. (a,b) u_s and its Laplace,
-(h^2/2) p_x, and Marangoni, -beta h Gamma_x, parts; (c,d) Gamma; (e,f) T = -beta Gamma_x.
Every panel uses the t = 30 profiles in data/rerun/profiles/fig-Pe1000/.
"""

from _common import arguments, panel_label, plt, profile, save, style
from coalescence_surfactants.analysis import marangoni_stress, surface_velocity

CASES = [("b0.1-pe1000-th20", 0.1), ("b0.5-pe1000-th20", 0.5)]
TIME = 30.0


def main() -> None:
    args = arguments(__doc__.splitlines()[0])
    style()
    fig, axes = plt.subplots(3, 2, figsize=(5.3, 5.0), sharex=True)
    for col, (rid, beta) in enumerate(CASES):
        prof = profile(args, "fig-Pe1000", rid, TIME)
        u_lap, u_mar, u_s = surface_velocity(prof, beta)
        T = marangoni_stress(prof, beta)
        ax = axes[0, col]
        ax.axhline(0, color="0.6", lw=0.5)
        ax.plot(prof.x, u_s, color="#1b6f8a", lw=1.2, label=r"$u_s$")
        ax.plot(prof.x, u_lap, color="#ff9500", lw=1.2, label=r"$-h^2\partial_x p/2$")
        ax.plot(prof.x, u_mar, color="#9b4fd1", lw=1.2, label=r"$-\beta h\partial_x\Gamma$")
        axes[1, col].plot(prof.x, prof.Gamma, color="b", lw=1.2)
        axes[1, col].set_ylim(0, 1)
        ax = axes[2, col]
        ax.plot(prof.x, T, color="r", lw=1.2)
        ax.fill_between(prof.x, T, 0, where=T > 0, color="#5aa95a", alpha=0.45, lw=0)
        ax.fill_between(prof.x, T, 0, where=T < 0, color="#8a5aa9", alpha=0.45, lw=0)
        ax.set_xlabel(r"$x$")
        ax.set_xlim(-1, 1)
        axes[2, col].text(0.5, -0.45, rf"$\beta={beta:g},\ Pe=1000$", ha="center",
                          transform=axes[2, col].transAxes)
    for ax, ylabel in zip(axes[:, 0], (r"", r"$\Gamma$", r"$T$")):
        ax.set_ylabel(ylabel)
    for ax, letter in zip(axes.flat, "abcdef"):
        panel_label(ax, letter)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False, handlelength=1.5)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    save(fig, args, "fig-Pe1000")


if __name__ == "__main__":
    main()
