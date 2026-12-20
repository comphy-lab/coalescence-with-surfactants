#!/usr/bin/env python3
"""Figure 7: surface velocity, Gamma and Marangoni stress at t = 30, Pe = 1000, theta = 20 deg.

Left column beta = 0.1, right column beta = 0.5. In (a,b), the solid line shows u_s,
the dashed line its Laplace contribution -(h^2/2) p_x and the dash-dotted line
its Marangoni contribution -beta h Gamma_x. (c,d) Gamma. (e,f) T = -beta Gamma_x.
Every panel uses the t = 30 profiles in data/rerun/profiles/fig-Pe1000/.
"""

from _common import arguments, plt, profile, save, style
from coalescence_surfactants.analysis import marangoni_stress, surface_velocity

CASES = [("b0.1-pe1000-th20", 0.1), ("b0.5-pe1000-th20", 0.5)]
TIME = 30.0


def main() -> None:
    args = arguments(__doc__.splitlines()[0])
    style()
    plt.rcParams.update({"axes.linewidth": .75, "xtick.labelsize": 9, "ytick.labelsize": 9})
    fig, axes = plt.subplots(3, 2, figsize=(5.3, 4.25), sharex=True)
    fig.subplots_adjust(left=.105, right=.982, bottom=.11, top=.92, wspace=.3, hspace=.28)
    try:
        for col, (rid, beta) in enumerate(CASES):
            prof = profile(args, "fig-Pe1000", rid, TIME)
            if prof.time != TIME:
                raise ValueError(f"Expected t={TIME} for {rid}, got {prof.time}")
            laplace, slip, total = surface_velocity(prof, beta)
            stress = marangoni_stress(prof, beta)
            a, c, e = axes[:, col]
            a.set_title(rf"$\beta={beta}$", fontsize=10)
            a.axhline(0, c=".6", lw=.55)
            a.plot(prof.x, laplace, "--", color="#cc6100", lw=1.2)
            a.plot(prof.x, slip, "-.", color="#892aa9", lw=1.2)
            a.plot(prof.x, total, "-", color="#006480", lw=1.2)
            c.plot(prof.x, prof.Gamma, color="#134896", lw=1.2)
            c.set(ylim=(-.02, .86), yticks=[0, .2, .4, .6, .8])
            e.axhline(0, c=".5", lw=.55)
            e.plot(prof.x, stress, c="#ab1829", lw=1.1)
            for mask, color in [(stress >= 0, "#b3d9af"), (stress < 0, "#d2b4d8")]:
                e.fill_between(prof.x, stress, 0, where=mask, color=color, lw=0)
            e.set(xlabel="$x$", xlim=(-1, 1), xticks=[-1, -.5, 0, .5, 1])
            for ax, letter in zip(axes[:, col], "bdf" if col else "ace"):
                ax.text(-.21, 1.012, f"({letter})", transform=ax.transAxes, va="bottom", fontsize=10)
        for ax, label in zip(axes[:, 0], ["$u_s$", r"$\Gamma$", "$T$"]):
            ax.set_ylabel(label, labelpad=1)
        axes[0, 0].set(ylim=(-.016, .019), yticks=[-.01, 0, .01])
        axes[0, 1].set(ylim=(-.019, .036), yticks=[-.01, 0, .01, .02, .03])
        axes[2, 0].set(ylim=(-.05, .21), yticks=[-.05, 0, .05, .1, .15, .2])
        axes[2, 1].set(ylim=(-.04, .65), yticks=[0, .2, .4, .6])
        save(fig, args, "fig-Pe1000", pad=.035)
    finally:
        plt.close(fig)


if __name__ == "__main__":
    main()
