"""Shared helpers for the figure scripts: styling, reduced-data access and film rendering.

The figure scripts read only the curve-level files written by ``reduce_campaign.py``
(default ``data/rerun/``); run folders are checked there, not here.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

PAPER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PAPER.parents[1] / "src"))

from coalescence_surfactants.analysis import Profile, neck, reconstruct_flow  # noqa: E402,F401

GAMMA0 = 0.8
C_V_CLEAN = 0.818809 / 3  # Hernandez-Sanchez et al. (2012); 0.273 to three figures.


def arguments(description: str) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--data", type=Path, default=PAPER / "data" / "rerun",
                        help="folder written by reduce_campaign.py")
    parser.add_argument("--out", type=Path, default=PAPER / "output",
                        help="folder for the rendered PDF")
    return parser.parse_args()


def style() -> None:
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Computer Modern Roman"],
        "text.usetex": True,
        "text.latex.preamble": r"\usepackage{amsmath}",
        "font.size": 9,
        "axes.labelsize": 10,
        "legend.fontsize": 7,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "axes.linewidth": 0.8,
        "xtick.direction": "in",
        "ytick.direction": "in",
        "xtick.top": True,
        "ytick.right": True,
    })


def save(fig, args: argparse.Namespace, name: str) -> Path:
    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / f"{name}.pdf"
    fig.savefig(path, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    print(path)
    return path


def panel_label(ax, text: str) -> None:
    ax.text(-0.02, 1.04, rf"\textit{{{text}}})", transform=ax.transAxes, ha="right", va="bottom")


def campaign() -> dict[str, dict]:
    with (PAPER / "campaign.csv").open(newline="") as stream:
        return {row["run_id"]: row for row in csv.DictReader(stream)}


def table(args: argparse.Namespace, name: str) -> pd.DataFrame:
    path = args.data / name
    if not path.is_file():
        raise SystemExit(f"missing {path}; run reduce_campaign.py first")
    return pd.read_csv(path)


def profile(args: argparse.Namespace, figure: str, rid: str, time: float) -> Profile:
    """A reduced profile window as a :class:`Profile` whose time is the output's own."""
    name = f"profiles/{figure}/{rid}_t{time:g}.csv"
    path = args.data / name
    if not path.is_file():
        raise SystemExit(f"missing {path}; run reduce_campaign.py first")
    index = json.loads((args.data / "profiles" / "index.json").read_text())
    frame = pd.read_csv(path)
    column = lambda key: frame[key].to_numpy() if key in frame else None  # noqa: E731
    return Profile(float(index[name]["output_time"]), column("x"), column("h"), column("p"),
                   column("Gamma"))


def film(ax, prof: Profile, beta: float, *, umax: float, gmax: float, xlim, zmax: float,
         arrows: int = 12, cmap_u: str = "viridis", cmap_g: str = "hot_r"):
    """Draw the film: bulk coloured by |u|, arrows for (u, w), interface coloured by Gamma."""
    keep = (prof.x >= xlim[0] - 0.02) & (prof.x <= xlim[1] + 0.02)
    sub = Profile(prof.time, prof.x[keep], prof.h[keep], prof.p[keep],
                  None if prof.Gamma is None else prof.Gamma[keep])
    X, Z, u, w, _ = reconstruct_flow(sub, beta)
    speed = np.hypot(u, w)
    mesh = ax.pcolormesh(X, Z, speed, cmap=cmap_u, vmin=0.0, vmax=umax, shading="gouraud",
                         rasterized=True)
    columns = np.linspace(0, X.shape[1] - 1, arrows + 2)[1:-1].astype(int)
    rows = np.linspace(0, X.shape[0] - 1, 6)[1:-1].astype(int)
    ii, jj = np.meshgrid(rows, columns, indexing="ij")
    norm = np.maximum(speed[ii, jj], 1e-30)
    ax.quiver(X[ii, jj], Z[ii, jj], u[ii, jj] / norm, w[ii, jj] / norm, color="white",
              scale=40, width=0.004, headwidth=4, pivot="mid")
    from matplotlib.collections import LineCollection
    points = np.column_stack([sub.x, sub.h])
    segments = np.stack([points[:-1], points[1:]], axis=1)
    gamma = np.zeros(len(sub.x)) if sub.Gamma is None else sub.Gamma
    line = LineCollection(segments, cmap=cmap_g, norm=plt.Normalize(0.0, gmax), linewidth=2.0)
    line.set_array(0.5 * (gamma[:-1] + gamma[1:]))
    ax.add_collection(line)
    ax.set_xlim(*xlim)
    ax.set_ylim(0.0, zmax)
    ax.set_xlabel(r"$x$")
    return mesh, line
