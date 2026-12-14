"""Two touching sessile drops, one coated with insoluble surfactant.

Each drop is a spherical cap of contact radius ``L = 1`` and contact angle ``theta``;
the caps touch at ``x = 0`` across a precursor film of thickness ``h_inf``. The left drop
and its film carry ``Gamma = Gamma0``, the right drop is clean; the step is smoothed
over ``h_inf`` with ``tanh(x / h_inf)``. The domain ``[-Lx/2, Lx/2]`` holds ``N`` uniform
quadratic line elements, refined on the height field up to ``max_refinement_level``
levels; time stepping is BDF2 with temporal error control (pyoomph defaults).
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass

from pyoomph import (InitialCondition, LineMesh, MeshFileOutput, Problem,
                     SpatialErrorEstimator, TextFileOutput, var)
from pyoomph.expressions import maximum, tanh

from .equations import LubricationEquations


@dataclass(frozen=True)
class Physics:
    """Physical parameters of one case (dimensionless)."""

    beta: float
    Pe: float
    Gamma0: float
    theta_deg: float
    precursor_thickness: float


@dataclass(frozen=True)
class Numerics:
    """Discretisation parameters, taken from the runner options."""

    Lx: float = 6.0
    N: int = 5000
    max_refinement_level: int = 6
    vtu: bool = False


class DropletCoalescence(Problem):
    """Asymmetric coalescence of a surfactant-laden and a clean sessile drop."""

    def __init__(self, physics: Physics, numerics: Numerics, progress=None):
        super().__init__()
        self.quiet()
        self.physics = physics
        self.numerics = numerics
        self.L = 1.0
        self.theta = physics.theta_deg * math.pi / 180
        self.R = self.L / math.sin(self.theta)
        self.H = self.R - self.L / math.tan(self.theta)
        self.max_refinement_level = numerics.max_refinement_level
        self._progress = progress
        self._step_count = 0

    def actions_after_newton_solve(self) -> None:
        self._step_count += 1
        if self._progress is not None and self._step_count % 100 == 0:
            self._progress(self._step_count, float(self.get_current_time()))

    def define_problem(self) -> None:
        ph, nu = self.physics, self.numerics
        self.add_mesh(LineMesh(minimum=-nu.Lx / 2, size=nu.Lx, N=nu.N))
        x = var("coordinate_x")
        x_center = (2 * self.R * self.H - self.H**2) ** 0.5
        arg1 = maximum(0, self.R**2 - (x + x_center) ** 2)
        arg2 = maximum(0, self.R**2 - (x - x_center) ** 2)
        h1 = -self.R + self.H + arg1**0.5
        h2 = -self.R + self.H + arg2**0.5
        h_init = maximum(maximum(h1, h2), ph.precursor_thickness)
        gamma_init = ph.Gamma0 * (0.5 - 0.5 * tanh(x / ph.precursor_thickness))

        eqs = LubricationEquations(beta=ph.beta, Pe=ph.Pe)
        if nu.vtu:
            eqs += MeshFileOutput()
        eqs += InitialCondition(Gamma=gamma_init)
        eqs += InitialCondition(h=h_init)
        eqs += SpatialErrorEstimator(h=1)
        eqs += TextFileOutput()
        self.add_equations(eqs @ "domain")


def stderr_progress(step: int, time: float) -> None:
    sys.stderr.write(f"\rstep {step} t = {time:.3f}")
    sys.stderr.flush()
