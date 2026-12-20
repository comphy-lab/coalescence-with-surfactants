"""Diagnostics computed from the profile files a coalescence run writes.

A run folder holds ``domain/domain_NNNNNN.txt`` (optionally gzipped), one per output
time, with columns ``coordinate_x h p Gamma`` and ``@time=<t>`` in the header. All
quantities are dimensionless and in the laboratory frame: ``x = 0`` is the initial
contact point. Derivatives use second-order finite differences on the nodal values
(``numpy.gradient``), as in the published analysis. This module needs no pyoomph.

Definitions (paper notation):

* neck ``(x0, h0)``: the local minimum of ``h`` closest to ``x = 0`` among minima whose
  prominence exceeds 1% of the height range;
* surface velocity ``u_s = -(h^2/2) p_x - beta h Gamma_x``, split into its Laplace
  (first) and Marangoni (second) parts;
* Marangoni stress ``T = -beta Gamma_x``;
* cancellation ``chi = 1 - |int_B T dx| / int_B |T| dx`` over the bridge interval
  ``B = (-w, w)`` about ``x = 0``;
* reconstructed velocity ``u = (p_x/2) z (z - 2h) - beta Gamma_x z`` and vorticity
  ``omega = p_x (z - h) - beta Gamma_x`` for ``0 <= z <= h``.
"""

from __future__ import annotations

import gzip
import math
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.signal import find_peaks

TIME = re.compile(r"@time=([-+0-9.eE]+)")
PROFILE_GLOB = ("domain_*.txt", "domain_*.txt.gz")


@dataclass(frozen=True)
class Profile:
    """One output of a run, sorted by ``x``."""

    time: float
    x: np.ndarray
    h: np.ndarray
    p: np.ndarray
    Gamma: np.ndarray | None


def _open(path: Path):
    return gzip.open(path, "rt", encoding="utf-8") if path.suffix == ".gz" else path.open(encoding="utf-8")


def read_profile(path: Path) -> Profile:
    """Read one ``domain_NNNNNN.txt[.gz]`` file; duplicate nodes are dropped."""
    path = Path(path)
    with _open(path) as stream:
        header = stream.readline()
        data = pd.read_csv(stream, sep=r"\s+", header=None, engine="c", dtype=float).to_numpy()
    match = TIME.search(header)
    if match is None:
        raise ValueError(f"{path}: no @time= in header")
    x, order = np.unique(data[:, 0], return_index=True)
    data = data[order]
    gamma = data[:, 3] if data.shape[1] > 3 else None
    return Profile(float(match.group(1)), x, data[:, 1], data[:, 2], gamma)


def profile_files(run: Path) -> list[Path]:
    """Every profile file of a run, in output order."""
    folder = Path(run) / "domain"
    files = [f for pattern in PROFILE_GLOB for f in folder.glob(pattern)]
    if not files:
        raise FileNotFoundError(f"no profile files under {folder}")
    by_index: dict[int, Path] = {}
    for f in sorted(files, key=lambda f: f.name.endswith(".gz")):
        index = int(re.search(r"domain_(\d+)", f.name).group(1))
        if index not in by_index:
            by_index[index] = f
        elif not _same_profile(read_profile(by_index[index]), read_profile(f)):
            # An interrupted compression leaves both copies; they must hold one output.
            raise ValueError(f"{by_index[index]} and {f} hold different data for one output")
    return [by_index[i] for i in sorted(by_index)]


def _same_profile(a: Profile, b: Profile) -> bool:
    if a.time != b.time or (a.Gamma is None) != (b.Gamma is None):
        return False
    pairs = [(a.x, b.x), (a.h, b.h), (a.p, b.p)]
    if a.Gamma is not None:
        pairs.append((a.Gamma, b.Gamma))
    return all(np.array_equal(u, v) for u, v in pairs)


def profile_at(run: Path, time: float) -> Profile:
    """The output whose time is closest to ``time``, found by bisection on the file order."""
    files = profile_files(run)
    lo, hi = 0, len(files) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if _header_time(files[mid]) < time:
            lo = mid
        else:
            hi = mid
    best = min((lo, hi), key=lambda i: abs(_header_time(files[i]) - time))
    return read_profile(files[best])


def _header_time(path: Path) -> float:
    with _open(path) as stream:
        match = TIME.search(stream.readline())
    if match is None:
        raise ValueError(f"{path}: no @time= in header")
    return float(match.group(1))


def neck(x: np.ndarray, h: np.ndarray) -> tuple[float, float]:
    """Neck position and height: the prominent local minimum of ``h`` closest to ``x = 0``.

    Without a prominent minimum (before the bridge forms a minimum) the neck is taken at
    ``x = 0`` with the interpolated height.
    """
    prominence = 0.01 * (h.max() - h.min())
    minima, _ = find_peaks(-h, prominence=prominence)
    if len(minima) == 0:
        return 0.0, float(np.interp(0.0, x, h))
    best = minima[np.argmin(np.abs(x[minima]))]
    return float(x[best]), float(h[best])


def surface_velocity(prof: Profile, beta: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """``(u_laplace, u_marangoni, u_s)`` along the interface."""
    p_x = np.gradient(prof.p, prof.x)
    u_lap = -prof.h**2 / 2 * p_x
    if prof.Gamma is None or beta == 0:
        u_mar = np.zeros_like(u_lap)
    else:
        u_mar = -beta * prof.h * np.gradient(prof.Gamma, prof.x)
    return u_lap, u_mar, u_lap + u_mar


def marangoni_stress(prof: Profile, beta: float) -> np.ndarray:
    """``T = -beta dGamma/dx``."""
    if prof.Gamma is None:
        return np.zeros_like(prof.x)
    return -beta * np.gradient(prof.Gamma, prof.x)


def _clipped(x: np.ndarray, T: np.ndarray, half_width: float) -> tuple[np.ndarray, np.ndarray]:
    """Piecewise-linear ``T`` on ``[-half_width, half_width]``, with nodes added at both
    ends and at every sign change, so trapezoidal sums of ``T`` and ``|T|`` are exact."""
    inside = np.abs(x) < half_width
    xs = np.concatenate(([-half_width], x[inside], [half_width]))
    Ts = np.concatenate(([np.interp(-half_width, x, T)], T[inside], [np.interp(half_width, x, T)]))
    crossing = np.flatnonzero(Ts[:-1] * Ts[1:] < 0)
    roots = xs[crossing] - Ts[crossing] * (xs[crossing + 1] - xs[crossing]) / (Ts[crossing + 1] - Ts[crossing])
    return np.insert(xs, crossing + 1, roots), np.insert(Ts, crossing + 1, 0.0)


def cancellation(x: np.ndarray, T: np.ndarray, half_width: float = 1.0) -> tuple[float, float, float]:
    """``(chi, I_T, I_|T|)`` over ``[-half_width, half_width]`` for the piecewise-linear
    interpolant of ``T`` on the nodes; ``chi`` is NaN when ``I_|T| = 0`` or the profile does
    not span the interval."""
    if x[0] > -half_width or x[-1] < half_width:
        return math.nan, math.nan, math.nan
    xs, Ts = _clipped(x, T, half_width)
    signed = float(np.trapezoid(Ts, xs))
    unsigned = float(np.trapezoid(np.abs(Ts), xs))
    chi = 1 - abs(signed) / unsigned if unsigned > 0 else math.nan
    return chi, signed, unsigned


def reconstruct_flow(prof: Profile, beta: float, nz: int = 80):
    """Leading-order velocity and vorticity in the film.

    Returns ``(X, Z, u, w, omega)`` on an ``nz``-point column below the interface at each
    node; ``w`` follows from continuity with ``w(x, 0) = 0``.
    """
    p_x = np.gradient(prof.p, prof.x)
    g_x = np.zeros_like(p_x) if prof.Gamma is None else np.gradient(prof.Gamma, prof.x)
    s = np.linspace(0.0, 1.0, nz)[:, None]
    Z = s * prof.h[None, :]
    X = np.broadcast_to(prof.x[None, :], Z.shape)
    u = p_x / 2 * Z * (Z - 2 * prof.h) - beta * g_x * Z
    # Continuity: w(x, z) = -d/dx int_0^z u dz' at fixed z, differentiated analytically.
    p_xx = np.gradient(p_x, prof.x)
    g_xx = np.gradient(g_x, prof.x)
    h_x = np.gradient(prof.h, prof.x)
    w = -(p_xx / 2 * (Z**3 / 3 - prof.h * Z**2) - p_x * h_x * Z**2 / 2 - beta * g_xx * Z**2 / 2)
    omega = p_x * (Z - prof.h) - beta * g_x
    return X, Z, u, w, omega


SERIES_COLUMNS = ("t", "h0", "x0", "chi", "I_T", "I_absT")


def time_series(run: Path, beta: float, half_width: float = 1.0) -> np.ndarray:
    """Per-output ``[t, h0, x0, chi, I_T, I_|T|]`` (``SERIES_COLUMNS``) for a whole run."""
    rows = []
    for path in profile_files(run):
        prof = read_profile(path)
        x0, h0 = neck(prof.x, prof.h)
        chi, signed, unsigned = cancellation(prof.x, marangoni_stress(prof, beta), half_width)
        rows.append((prof.time, h0, x0, chi, signed, unsigned))
    return np.array(rows)


FRONT_GAMMA = 1e-3


def front_position(prof: Profile, threshold: float = FRONT_GAMMA) -> float:
    """Leading edge of the surfactant patch: the first node right of the neck where
    ``Gamma < threshold``; NaN when ``Gamma`` stays above it."""
    x0, _ = neck(prof.x, prof.h)
    beyond = (prof.x > x0) & (prof.Gamma < threshold)
    return float(prof.x[np.argmax(beyond)]) if beyond.any() else math.nan


def maximum_gradient(prof: Profile, half_width: float = 1.0) -> float:
    """``max |dGamma/dx|`` over ``|x| <= half_width``."""
    inside = np.abs(prof.x) <= half_width
    return float(np.max(np.abs(np.gradient(prof.Gamma, prof.x))[inside]))


def maximum_excursion(t: np.ndarray, x0: np.ndarray) -> tuple[float, float]:
    """``(x_f, t_f)``: the largest neck displacement and the time it is reached."""
    i = int(np.nanargmax(x0))
    return float(x0[i]), float(t[i])
