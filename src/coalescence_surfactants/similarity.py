"""Similarity profile of the early bridge between two clean sessile drops.

With ``x = theta X``, ``h = theta^2 H``, ``t = T / theta^2`` and the ansatz
``H = c_v T F(s)``, ``s = X / (c_v T)``, the clean lubrication equations with a uniform
surface tension ``sigma_bar`` reduce to::

    (F^3 F''')' = V (s F' - F),        V = 3 c_v / sigma_bar,

with ``F(0) = 1``, ``F'(0) = F'''(0) = 0`` at the symmetric neck and matching to the
unit-slope wedge far away. ``V = 0.818809`` is the eigenvalue reported by
Hernandez-Sanchez et al., Phys. Rev. Lett. 109, 184502 (2012); the neck then grows as
``h0 = c_v theta^4 t`` with ``c_v = V sigma_bar / 3`` (0.273 for ``sigma_bar = 1``).

This module takes ``V`` as given and shoots for the neck curvature ``F''(0)`` so that
``F'(s_max) = 1``. It does not determine ``V``: imposing ``F''(s_max) = 0`` as a second
condition at a finite ``s_max`` gives a ``V`` that drifts with ``s_max``, because the
far field approaches the wedge only algebraically. Collapsed profiles are plotted as
``h / (theta^4 t) = c_v F(s)`` against ``x / (theta^3 t) = c_v s``. Needs no pyoomph.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

V_HERNANDEZ_SANCHEZ_2012 = 0.818809


@dataclass(frozen=True)
class SimilarityProfile:
    V: float
    curvature: float
    s_max: float
    solution: object

    def c_v(self, sigma_bar: float = 1.0) -> float:
        return self.V * sigma_bar / 3

    def F(self, s: np.ndarray) -> np.ndarray:
        """``F(|s|)`` for ``|s| <= s_max``."""
        return self.solution.sol(np.abs(np.asarray(s, dtype=float)))[0]


def _rhs(s: float, y, V: float):
    F, F1, F2, F3 = y
    return [F1, F2, F3, (V * (s * F1 - F) - 3 * F**2 * F1 * F3) / F**3]


def _shoot(curvature: float, V: float, s_max: float):
    return solve_ivp(_rhs, (0.0, s_max), [1.0, 0.0, curvature, 0.0], args=(V,),
                     rtol=1e-11, atol=1e-13, dense_output=True, max_step=5e-3)


def profile(V: float = V_HERNANDEZ_SANCHEZ_2012, s_max: float = 10.0,
            bracket: tuple[float, float] = (0.2, 2.0)) -> SimilarityProfile:
    """Shoot ``F''(0)`` within ``bracket`` so that ``F'(s_max) = 1`` for the given ``V``."""

    def slope_defect(curvature: float) -> float:
        return _shoot(curvature, V, s_max).y[1, -1] - 1.0

    lo, hi = bracket
    if slope_defect(lo) * slope_defect(hi) > 0:
        raise RuntimeError(f"F''(0) bracket {bracket} does not straddle F'(s_max) = 1 for V = {V}")
    curvature = brentq(slope_defect, lo, hi, xtol=1e-12)
    sol = _shoot(curvature, V, s_max)
    if not sol.success:
        raise RuntimeError(f"similarity shoot failed to reach s_max = {s_max}: {sol.message}")
    return SimilarityProfile(V=V, curvature=float(curvature), s_max=s_max, solution=sol)
