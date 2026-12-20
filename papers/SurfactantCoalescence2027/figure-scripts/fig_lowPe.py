#!/usr/bin/env python3
"""Low-Pe neck growth and drift, theta = 10 and 20 deg, beta = 0.5 and 0.8, Pe = 1 and 10 (figure 4).

(a) h0(t); (b) h0 / ((1 - beta Gamma0/2) theta^4) with the line c_v t; (c) x0(t);
(d) x0 / [c_v' beta Gamma0 Pe^(1/2) / (3 sqrt(pi))] with c_v' = 0.272 (1 - beta Gamma0/2)
theta^4, and the guide line C t^(3/2). C is the value of the estimator behind the quoted
prefactor (``results.fit_C_submitted_method``), which fits C to (t - t_0)^(3/2) with a
per-run time origin t_0 and the same normalisation as the plotted data; the line drawn
here is not shifted, so it is a guide carrying that prefactor, not the fitted curve itself.
"""

import numpy as np

from _common import C_V_CLEAN, GAMMA0, arguments, panel_label, plt, save, style, table
from results import fit_C_submitted_method, parameters, x0_scale

COLOURS = {(0.8, 1, 10): "#8fc1de", (0.8, 10, 10): "#2b6ca3", (0.5, 1, 10): "#8fd3b9",
           (0.5, 10, 10): "#2e9a68", (0.8, 1, 20): "#f9c08b", (0.8, 10, 20): "#ec7a2c",
           (0.5, 1, 20): "#f3a3a0", (0.5, 10, 20): "#d6383a"}


def main() -> None:
    args = arguments(__doc__.splitlines()[0])
    style()
    fig, axes = plt.subplots(2, 2, figsize=(5.3, 4.6))
    (ax_a, ax_b), (ax_c, ax_d) = axes
    neck = table(args, "lowpe_neck.csv")
    C = fit_C_submitted_method(neck)["C"]
    for rid, group in neck.groupby("run_id", sort=True):
        beta, pe, theta = parameters(rid)
        t, h0, x0 = (group[k].to_numpy() for k in ("t", "h0", "x0"))
        keep = t > 0
        t, h0, x0 = t[keep], h0[keep], x0[keep]
        colour = COLOURS[(beta, int(pe), int(theta))]
        label = rf"$\beta={beta:g},\ Pe={pe:g},\ \theta={theta:g}^\circ$"
        th4 = np.deg2rad(theta) ** 4
        ax_a.loglog(t, h0, color=colour, lw=1.4, label=label)
        ax_b.loglog(t, h0 / ((1 - beta * GAMMA0 / 2) * th4), color=colour, lw=1.4)
        pos = x0 > 0
        ax_c.loglog(t[pos], x0[pos], color=colour, lw=1.4)
        ax_d.loglog(t[pos], x0[pos] / x0_scale(beta, pe, theta, c_v=0.272), color=colour, lw=1.4)
    tt = np.logspace(-0.3, 3, 50)
    ax_a.loglog(tt[5:25], 8e-4 * tt[5:25] / tt[5], "k", lw=1.0, label=r"$h_0\propto t$")
    ax_b.loglog(tt, C_V_CLEAN * tt, "k", lw=1.0, label="Theory")
    ax_c.loglog(tt[3:20], 1e-2 * (tt[3:20] / tt[3]) ** 1.5, "k", lw=1.0,
                label=r"$x_0\propto t^{3/2}$")
    ax_d.loglog(tt[:35], C * tt[:35] ** 1.5, "k", lw=1.0,
                label=rf"guide $C\,t^{{3/2}}$, $C={C:.2f}$")
    ax_a.set(xlim=(0.3, 1e3), ylim=(1e-4, 3e-1), xlabel=r"$t$", ylabel=r"$h_0$")
    ax_b.set(xlim=(0.3, 1e3), ylim=(1e-1, 1e2), xlabel=r"$t$",
             ylabel=r"$h_0/[(1-\beta\Gamma_0/2)\theta^4]$")
    ax_c.set(xlim=(0.3, 1e3), ylim=(2e-3, 1), xlabel=r"$t$", ylabel=r"$x_0$")
    ax_d.set(xlim=(0.3, 1e3), ylim=(3e-1, 1e4), xlabel=r"$t$",
             ylabel=r"$x_0\big/\tfrac{0.272(1-\beta\Gamma_0/2)\theta^4\beta\Gamma_0 Pe^{1/2}}{3\sqrt{\pi}}$")
    for ax, letter in zip(axes.flat, "abcd"):
        ax.legend(loc="lower right", frameon=False, handlelength=1.5)
        panel_label(ax, letter)
    handles, labels = ax_a.get_legend_handles_labels()
    ax_a.legend(handles[-1:], labels[-1:], loc="lower right", frameon=False)
    fig.legend(handles[:-1], labels[:-1], loc="lower center", ncol=4, frameon=False,
               bbox_to_anchor=(0.5, -0.07), fontsize=6)
    fig.tight_layout()
    save(fig, args, "fig-lowPe")


if __name__ == "__main__":
    main()
