#!/usr/bin/env python3
"""Quantitative results quoted in the text, computed from reduced data.

    python results.py [--data data/rerun] [--out output]     # the rerun -> results.json
    python results.py --published [--out output]             # data/published -> results-published.json

``--published`` applies the same estimators to the data behind the submitted figures
(``data/published/``), so that each estimator can be checked against the quoted value
before it is applied to the rerun. Keys of the output:

* ``c_v_clean``: V/3 with V = 0.818809 from Hernandez-Sanchez et al. (2012), taken as
  given, not recomputed.
* ``clean_limit``, ``neck_growth``: fitted slope of h0/theta^4 against t on ``H0_WINDOW``
  for the beta = 0 runs and the eight low-Pe runs, beside the prediction
  c_v (1 - beta Gamma0/2).
* ``x0_prefactor_submitted_method``: the estimator behind the quoted C (the removed
  ``fit_prefactor.py``): x0 is divided by c_v' beta Gamma0 Pe^(1/2) / (3 sqrt(pi)), with
  c_v' = 0.272 (1 - beta Gamma0/2) theta^4; each run is cut at a hand-chosen time
  (``LEGACY_END``); samples whose local log-log slope (7-point regression) lies within
  0.5 of 3/2 are kept if there are at least 10; each run's time origin is shifted to its
  first kept sample t_0, samples with t > 50 are dropped, and C = exp(mean(log(x0/x_a) -
  1.5 log(t - t_0))) over all runs pooled.
* ``x0_prefactor_fixed_window``: C from the same expression with c_v = V/3, no time shift,
  pooled over 1 <= t <= 10.
* ``xf``: the least-squares fit of log(x_f/beta) against log Pe to every point with
  1 <= Pe <= 10, all beta pooled (``low_pe_fit``: slope, intercept, points); and for each beta
  whether x_f falls in a sustained way above Pe = 50: x_f at the largest Pe is more than
  ``DOWNTURN`` below the largest x_f for Pe >= 50.
* ``chi``: for each beta, ``cancelling`` when chi_max >= ``CHI_ONE_SIGNED`` at some Pe,
  ``one_signed`` when every chi_max is defined and below it, otherwise ``undetermined``.
* ``beta_c``: the bracket from each criterion, [largest beta of the first class,
  smallest larger beta of the second].
* ``reduced_marangoni_c``: the reduced Marangoni number of Karpitschka et al.,
  3 beta Gamma0 / (2 (1 - beta Gamma0/2) theta^2), at theta = 20 deg for each end of the
  x_f bracket of beta_c.
* ``collapse_residual``: for the low-Pe runs, h0 / (c_v (1 - beta Gamma0/2) theta^4 t) - 1 on
  ``COLLAPSE_WINDOW``, with c_v = V/3: per run the largest and median magnitude and the
  fraction of samples within ``COLLAPSE_TOLERANCE``.
* ``chi_beta0.1_pe1000``: chi(t) for beta = 0.1, Pe = 1000 at t = 10 (the time of the
  snapshot for which the text quotes chi), and its maximum over t <= 100 with the time of
  the maximum, beside the quoted value.
* ``snapshot_t10`` (rerun only): for beta = 0.1 and 0.5 at Pe = 1000, t = 10, the zeros of
  u_s, the interior maxima of Gamma and the sign changes of T within |x| < 1, and chi.

Undefined values (for example chi of a profile that does not span [-1, 1]) are written as
JSON null.
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from _common import C_V_CLEAN, GAMMA0, PAPER, arguments, campaign, profile, table
from coalescence_surfactants.analysis import cancellation, marangoni_stress, surface_velocity

H0_WINDOW = (0.5, 5.0)
X0_WINDOW = (1.0, 10.0)
XF_LOW_PE = (1.0, 10.0)
DOWNTURN = 0.10
CHI_ONE_SIGNED = 0.01
COLLAPSE_WINDOW = (0.3, 30.0)
COLLAPSE_TOLERANCE = 0.10
THETA_SWEEP_DEG = 20.0
CHI_QUOTED_T10 = 0.18
# Last time used per low-Pe run by the submitted estimator (its plot_config end indices).
LEGACY_END = {"b0.8-pe1-th10": 300.0, "b0.8-pe10-th10": 300.0, "b0.5-pe1-th10": 300.0,
              "b0.5-pe10-th10": 300.0, "b0.8-pe1-th20": 42.0, "b0.8-pe10-th20": 55.0,
              "b0.5-pe1-th20": 30.0, "b0.5-pe10-th20": 45.0}
# data/published/lowPe/min_h_values_<k>.txt -> run id; outputs every 0.1 from t = 0.
PUBLISHED_LOWPE = ["b0.8-pe1-th10", "b0.8-pe10-th10", "b0.5-pe1-th10", "b0.5-pe10-th10",
                   "b0.8-pe1-th20", "b0.8-pe10-th20", "b0.5-pe1-th20", "b0.5-pe10-th20"]


def parameters(rid: str) -> tuple[float, float, float]:
    row = campaign()[rid]
    return float(row["beta"]), float(row["Pe"]), float(row["theta_deg"])


def x0_scale(beta: float, pe: float, theta_deg: float, c_v: float = C_V_CLEAN) -> float:
    return (c_v * (1 - beta * GAMMA0 / 2) * beta * GAMMA0 * np.sqrt(pe)
            * np.deg2rad(theta_deg) ** 4 / (3 * np.sqrt(np.pi)))


def _local_slope(t: np.ndarray, y: np.ndarray, window: int = 7) -> np.ndarray:
    lt, ly, half = np.log(t), np.log(y), window // 2
    slopes = np.full(len(t), np.nan)
    for i in range(half, len(t) - half):
        slopes[i] = np.polyfit(lt[i - half:i + half + 1], ly[i - half:i + half + 1], 1)[0]
    return slopes


def fit_C_submitted_method(neck: pd.DataFrame) -> dict:
    logs, t0s = [], {}
    for rid, group in neck.groupby("run_id", sort=True):
        beta, pe, theta = parameters(rid)
        t, x0 = group["t"].to_numpy(), group["x0"].to_numpy()
        keep = (t > 0) & (t < LEGACY_END[rid])
        t, y = t[keep], x0[keep] / x0_scale(beta, pe, theta, c_v=0.272)
        positive = y > 0
        t, y = t[positive], y[positive]
        valid = np.abs(_local_slope(t, y) - 1.5) < 0.5
        if valid.sum() < 10:
            t0s[rid] = None
            continue
        tv, yv = t[valid], y[valid]
        t0 = float(tv.min())
        t0s[rid] = t0
        cut = tv <= min(tv.max(), 50.0)
        shifted = tv[cut] - t0
        pos = shifted > 0
        logs.append(np.log(yv[cut][pos]) - 1.5 * np.log(shifted[pos]))
    pooled = np.concatenate(logs)
    return {"C": float(np.exp(pooled.mean())), "points": int(pooled.size), "t0": t0s,
            "runs_without_valid_samples": [r for r, v in t0s.items() if v is None]}


def fit_C_fixed_window(neck: pd.DataFrame) -> dict:
    logs, per_run = [], {}
    for rid, group in neck.groupby("run_id", sort=True):
        beta, pe, theta = parameters(rid)
        t, x0 = group["t"].to_numpy(), group["x0"].to_numpy()
        keep = (t >= X0_WINDOW[0]) & (t <= X0_WINDOW[1]) & (x0 > 0)
        values = np.log(x0[keep] / (x0_scale(beta, pe, theta) * t[keep] ** 1.5))
        per_run[rid] = float(np.exp(values.mean())) if values.size else None
        logs.append(values)
    pooled = np.concatenate(logs)
    return {"C": float(np.exp(pooled.mean())), "window": X0_WINDOW, "points": int(pooled.size),
            "log_residual_rms": float(pooled.std()), "per_run": per_run}


def growth_slopes(neck: pd.DataFrame) -> list[dict]:
    rows = []
    for rid, group in neck.groupby("run_id", sort=True):
        beta, _pe, theta = parameters(rid)
        t, h0 = group["t"].to_numpy(), group["h0"].to_numpy()
        keep = (t >= H0_WINDOW[0]) & (t <= H0_WINDOW[1])
        slope = float(np.polyfit(t[keep], h0[keep] / np.deg2rad(theta) ** 4, 1)[0])
        rows.append({"run_id": rid, "fitted_slope": slope,
                     "prediction": C_V_CLEAN * (1 - beta * GAMMA0 / 2)})
    return rows


def collapse_residual(neck: pd.DataFrame) -> dict:
    per_run = {}
    for rid, group in neck.groupby("run_id", sort=True):
        beta, _pe, theta = parameters(rid)
        t, h0 = group["t"].to_numpy(), group["h0"].to_numpy()
        keep = (t >= COLLAPSE_WINDOW[0]) & (t <= COLLAPSE_WINDOW[1])
        prediction = C_V_CLEAN * (1 - beta * GAMMA0 / 2) * np.deg2rad(theta) ** 4 * t[keep]
        r = np.abs(h0[keep] / prediction - 1)
        per_run[rid] = {"max": float(r.max()), "median": float(np.median(r)),
                        "fraction_within": float(np.mean(r <= COLLAPSE_TOLERANCE)),
                        "points": int(r.size)}
    return {"window": COLLAPSE_WINDOW, "tolerance": COLLAPSE_TOLERANCE, "per_run": per_run}


def reduced_marangoni(beta: float | None, theta_deg: float = THETA_SWEEP_DEG) -> float | None:
    if beta is None:
        return None
    return 3 * beta * GAMMA0 / (2 * (1 - beta * GAMMA0 / 2) * np.deg2rad(theta_deg) ** 2)


def chi_quoted_check(t: np.ndarray, chi: np.ndarray) -> dict:
    keep = t <= 100 + 1e-9
    t, chi = t[keep], chi[keep]
    i10 = int(np.argmin(np.abs(t - 10.0)))
    imax = int(np.nanargmax(chi))
    return {"quoted": CHI_QUOTED_T10, "t_nearest_10": float(t[i10]), "chi_at_t10": float(chi[i10]),
            "chi_max": float(chi[imax]), "t_chi_max": float(t[imax])}


def jsonable(value):
    """``value`` with every non-finite float replaced by None, for strict JSON."""
    if isinstance(value, dict):
        return {str(k): jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(v) for v in value]
    if isinstance(value, (float, np.floating)):
        return float(value) if np.isfinite(value) else None
    if isinstance(value, np.integer):
        return int(value)
    return value


def bracket(lower: list[float], upper: list[float]) -> list[float | None]:
    low = max(lower, default=None)
    high = min((b for b in upper if low is None or b > low), default=None)
    return [low, high]


def low_pe_fit(xf: pd.DataFrame) -> dict:
    """Least-squares fit log(x_f/beta) = intercept + slope log(Pe) to every point with
    XF_LOW_PE[0] <= Pe <= XF_LOW_PE[1], all beta pooled (natural logarithms).

    Raises ValueError, naming the runs, when an x_f in the range is not positive and
    finite, and when fewer than two points lie in the range.
    """
    low = xf[(xf["Pe"] >= XF_LOW_PE[0]) & (xf["Pe"] <= XF_LOW_PE[1])]
    bad = low[~(np.isfinite(low["x_f"]) & (low["x_f"] > 0))]
    if len(bad):
        raise ValueError("low-Pe fit undefined: x_f is not positive for "
                         + ", ".join(bad["run_id"].astype(str)))
    if len(low) < 2:
        raise ValueError(f"low-Pe fit undefined: {len(low)} point(s) in {list(XF_LOW_PE)}")
    slope, intercept = np.polyfit(np.log(low["Pe"]), np.log(low["x_f"] / low["beta"]), 1)
    return {"slope": float(slope), "intercept": float(intercept), "points": int(len(low)),
            "pe_range": list(XF_LOW_PE)}


def xf_results(xf: pd.DataFrame) -> dict:
    fit = low_pe_fit(xf)
    falling, rising = [], []
    for beta, group in xf.groupby("beta"):
        high = group[group["Pe"] >= 50].sort_values("Pe")["x_f"].to_numpy()
        (falling if high[-1] < (1 - DOWNTURN) * high.max() else rising).append(float(beta))
    return {"low_pe_fit": fit, "low_pe_slope": fit["slope"], "low_pe_points": fit["points"],
            "downturn": DOWNTURN,
            "falling_beta": falling, "rising_beta": rising}


def chi_results(chi: pd.DataFrame) -> dict:
    classes = {"cancelling": [], "one_signed": [], "undetermined": []}
    for beta, group in chi.groupby("beta"):
        values = group["chi_max"].to_numpy(dtype=float)
        if (values[np.isfinite(values)] >= CHI_ONE_SIGNED).any():
            classes["cancelling"].append(float(beta))
        elif np.isfinite(values).all():
            classes["one_signed"].append(float(beta))
        else:
            classes["undetermined"].append(float(beta))
    return {"threshold": CHI_ONE_SIGNED, **classes,
            "chi_max_by_beta": {float(b): float(g["chi_max"].max()) for b, g in chi.groupby("beta")}}


def sign_changes(x: np.ndarray, y: np.ndarray) -> list[float]:
    """Positions where ``y`` changes sign: interpolated between opposite-signed neighbours,
    or the midpoint of a run of exact zeros between samples of opposite sign. A nonfinite
    sample is a gap: no crossing is reported across it."""
    finite = np.isfinite(y)
    signs = np.sign(np.where(finite, y, 0.0))
    nonzero = np.flatnonzero(signs)
    out = []
    for a, b in zip(nonzero[:-1], nonzero[1:]):
        if signs[a] == signs[b] or not finite[a:b + 1].all():
            continue
        if b == a + 1:
            out.append(float(x[a] - y[a] * (x[b] - x[a]) / (y[b] - y[a])))
        else:
            out.append(float(0.5 * (x[a + 1] + x[b - 1])))
    return out


def snapshot(args) -> list[dict]:
    rows = []
    for rid, beta in (("b0.1-pe1000-th20", 0.1), ("b0.5-pe1000-th20", 0.5)):
        prof = profile(args, "fig-Pe1000", rid, 10.0)
        inside = np.abs(prof.x) < 1
        _, _, u_s = surface_velocity(prof, beta)
        T = marangoni_stress(prof, beta)
        g = prof.Gamma[inside]
        maxima = [float(prof.x[inside][k]) for k in range(1, len(g) - 1)
                  if g[k] > g[k - 1] and g[k] >= g[k + 1]]
        rows.append({"run_id": rid, "time": prof.time,
                     "u_s_zeros": sign_changes(prof.x[inside], u_s[inside]),
                     "Gamma_interior_maxima": maxima,
                     "T_sign_changes": sign_changes(prof.x[inside], T[inside]),
                     "chi": cancellation(prof.x, T)[0]})
    return rows


def published_tables() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    root = PAPER / "data" / "published"
    frames = []
    for k, rid in enumerate(PUBLISHED_LOWPE, start=1):
        data = pd.read_csv(root / "lowPe" / f"min_h_values_{k}.txt", sep="\t")
        frames.append(pd.DataFrame({"run_id": rid, "t": 0.1 * np.arange(len(data)),
                                    "h0": data["Min_h"], "x0": data["Min_x"]}))
    xf = pd.read_csv(root / "xf_vs_Pe.csv").rename(columns={"Ma": "beta"})
    chi = pd.read_csv(root / "chi_max.csv").rename(columns={"chiMax": "chi_max"})
    trace = np.loadtxt(root / "chi-beta0.1" / "chi_Pe_1000.txt", comments="#", ndmin=2)
    chi_t = pd.DataFrame({"Pe": 1000.0, "t": trace[:, 0], "chi": trace[:, 1]})
    return pd.concat(frames), xf, chi, chi_t


def main() -> None:
    import sys
    published = "--published" in sys.argv
    if published:
        sys.argv.remove("--published")
    args = arguments(__doc__.splitlines()[0])
    if published:
        neck, xf_table, chi_table, chi_t = published_tables()
    else:
        neck, xf_table, chi_table, chi_t = (table(args, "lowpe_neck.csv"), table(args, "xf.csv"),
                                            table(args, "chi_max.csv"), table(args, "chi_beta0.1.csv"))
    xf, chi = xf_results(xf_table), chi_results(chi_table)
    beta_c_xf = bracket(xf["falling_beta"], xf["rising_beta"])
    pe1000 = chi_t[chi_t["Pe"] == 1000].sort_values("t")
    result = {
        "source": "published" if published else "rerun",
        "c_v_clean": C_V_CLEAN,
        "neck_growth": growth_slopes(neck),
        "x0_prefactor_submitted_method": fit_C_submitted_method(neck),
        "x0_prefactor_fixed_window": fit_C_fixed_window(neck),
        "xf": xf,
        "chi": chi,
        "beta_c": {"from_xf": beta_c_xf,
                   "from_chi": bracket(chi["cancelling"], chi["one_signed"])},
        "reduced_marangoni_c": {"theta_deg": THETA_SWEEP_DEG,
                                "from_xf": [reduced_marangoni(b) for b in beta_c_xf]},
        "collapse_residual": collapse_residual(neck),
        "chi_beta0.1_pe1000": chi_quoted_check(pe1000["t"].to_numpy(dtype=float),
                                               pe1000["chi"].to_numpy(dtype=float)),
    }
    if not published:
        result["clean_limit"] = growth_slopes(table(args, "clean_neck.csv"))
        result["snapshot_t10"] = snapshot(args)
    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / ("results-published.json" if published else "results.json")
    path.write_text(json.dumps(jsonable(result), indent=1, allow_nan=False) + "\n")
    print(path)


if __name__ == "__main__":
    main()
