#!/usr/bin/env python3
"""Figure 5(b) from the selected geometric neck maxima in data/figure5b/peaks.csv."""

import argparse
import json
from pathlib import Path

import numpy as np
from matplotlib.path import Path as Curve
from matplotlib.patches import PathPatch
from matplotlib.ticker import LogLocator, NullFormatter

from _common import PAPER, plt
from excursions import PEAKS, read_peaks

COLORS = {
    0.5: (.698, .094, .169), 0.4: (.918, .369, .22), 0.3: (.992, .682, .38),
    0.2: (1, .969, .6), 0.15: (.647, .765, .886), 0.1: (.322, .553, .816),
    0.05: (.173, .412, .69),
}


SIDE = 240  # points


def draw(fig, rows):
    """Place the panel and the colour key in the original 240-point square."""
    side, span = SIDE, 138.915
    ax = fig.add_axes([43 / side, (side - span) / (2 * side), span / side, span / side])
    ax.set(xscale="log", yscale="log", xlim=(1, 1e4), ylim=(.01, 2))
    ax.set_box_aspect(1)
    ax.set_xticks([1, 10, 100, 1000, 10000], [""] + [rf"$10^{{{i}}}$" for i in range(1, 5)])
    ax.set_yticks([.01, .1, 1], [rf"$10^{{{i}}}$" for i in (-2, -1, 0)])
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_minor_locator(LogLocator(base=10, subs=np.arange(2, 10)))
        axis.set_minor_formatter(NullFormatter())
    ax.tick_params(which="both", direction="in", top=True, right=True, width=.64, color=".149", pad=3.1)
    ax.tick_params(which="major", length=2.085)
    ax.tick_params(which="minor", length=1.043)
    for region in json.loads(Path(__file__).with_name("figure5b-hatching.json").read_text()):
        points = region["points"]
        path = Curve(points, [Curve.MOVETO] + [Curve.CURVE4] * (len(points) - 1))
        ax.add_patch(PathPatch(path, edgecolor=region["rgb"], lw=.985, facecolor="none",
                               alpha=1., capstyle="round", joinstyle="round",
                               transform=ax.transAxes, zorder=0))
    ax.set_xlabel(r"$Pe$", fontsize=10, labelpad=4)
    ax.text(-.196, .493, r"$\dfrac{x_f}{\beta}$", transform=ax.transAxes,
            ha="center", va="center", fontsize=10)
    ax.text(-.278, .982, r"$b)$", transform=ax.transAxes, fontsize=10)
    ax.text(.106, .076, r"Low $Pe$", transform=ax.transAxes, fontsize=10)
    ax.text(.475, .076, r"High $Pe$", transform=ax.transAxes, fontsize=10)
    # Fixed endpoints of the slope-one guide, independent of the measurements.
    ax.plot([1, 9], [.0688, .6192], color="black", lw=.75, solid_capstyle="butt")
    ax.text(.045, .705, r"$\propto Pe$", transform=ax.transAxes, fontsize=8)
    for k, (beta, color) in enumerate(COLORS.items()):
        y = .84 - .111 * k
        ax.plot(1.11, y, "o", ms=6.76, mew=.72, mec="black", mfc=color,
                transform=ax.transAxes, clip_on=False)
        ax.text(1.175, y, rf"$\beta={beta:g}$", transform=ax.transAxes, va="center", fontsize=8)
    for beta, color in reversed(COLORS.items()):
        group = rows[rows.beta == beta]
        ax.scatter(group.Pe, group.x_f / beta, s=3.841**2, facecolors=[color],
                   edgecolors="black", lw=.64, zorder=4, clip_on=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=PEAKS.parent, help="directory containing peaks.csv")
    parser.add_argument("--out", type=Path, default=PAPER / "output")
    args = parser.parse_args()
    rows = read_peaks(args.data / PEAKS.name)
    with plt.rc_context({"text.usetex": True, "font.family": "serif",
                         "font.serif": ["Computer Modern Roman"],
                         "text.latex.preamble": r"\usepackage{lmodern}\usepackage{amsmath}",
                         "pdf.fonttype": 42, "axes.linewidth": .64,
                         "axes.edgecolor": ".149", "font.size": 8}):
        fig = plt.figure(figsize=(SIDE / 72, SIDE / 72))
        try:
            draw(fig, rows)
            args.out.mkdir(parents=True, exist_ok=True)
            target = args.out / "fig-xfVSPe.pdf"
            fig.savefig(target, facecolor="white", dpi=600)
            print(target)
        finally:
            plt.close(fig)


if __name__ == "__main__":
    main()
