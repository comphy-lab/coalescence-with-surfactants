#!/usr/bin/env python3
"""Generated subset for figure 11: normalised vorticity omega/omega_max at t = 30, Pe = 1000, theta = 20 deg.

omega = p_x (z - h) - beta Gamma_x from the lubrication velocity; omega_max = max |omega|
over the plotted window of each case separately.
"""

import numpy as np

from _common import arguments, panel_label, plt, profile, reconstruct_flow, save, style
from coalescence_surfactants.analysis import Profile

CASES = [("b0.1-pe1000-th20", 0.1), ("b0.5-pe1000-th20", 0.5)]
XLIM = (-0.3, 0.3)


def main() -> None:
    args = arguments(__doc__.splitlines()[0])
    style()
    fig, axes = plt.subplots(1, 2, figsize=(5.3, 2.3), sharey=True)
    for ax, (rid, beta), letter in zip(axes, CASES, "ab"):
        prof = profile(args, "fig-vorticity", rid, 30.0)
        keep = (prof.x >= XLIM[0]) & (prof.x <= XLIM[1])
        sub = Profile(prof.time, prof.x[keep], prof.h[keep], prof.p[keep], prof.Gamma[keep])
        X, Z, _, _, omega = reconstruct_flow(sub, beta, nz=120)
        image = ax.pcolormesh(X, Z, omega / np.abs(omega).max(), cmap="RdBu", vmin=-1, vmax=1,
                              shading="gouraud", rasterized=True)
        ax.plot(sub.x, sub.h, color="0.5", lw=0.6)
        ax.set(xlim=XLIM, ylim=(0, 0.12), xlabel=r"$x$",
               title=rf"$\beta={beta:g}\quad Pe=1000$")
        panel_label(ax, letter)
    axes[0].set_ylabel(r"$z$")
    bar = fig.colorbar(image, ax=axes, ticks=[-1, 1])
    bar.set_label(r"$\omega/\omega_{\max}$")
    save(fig, args, "fig-vorticity")


if __name__ == "__main__":
    main()
