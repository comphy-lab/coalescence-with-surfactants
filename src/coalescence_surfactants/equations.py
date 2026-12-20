"""Long-wave equations for a thin film carrying an insoluble surfactant.

Dimensionless system solved for the film height ``h``, the pressure ``p`` and the
interfacial concentration ``Gamma`` (lengths scaled by the drop contact radius ``L``,
time by ``L mu / sigma_0``, pressure by ``sigma_0 / L``)::

    h_t     + d_x( -h^3/3 p_x - beta h^2/2 Gamma_x )                       = 0
    p       + d_x( (1 - beta Gamma) h_x )                                  = 0
    Gamma_t + d_x( -h^2/2 Gamma p_x - beta h Gamma Gamma_x - Gamma_x/Pe )  = 0

with the linear equation of state ``sigma = 1 - beta Gamma``. The weak forms below are
those of the published implementation; integration by parts leaves natural (zero-flux,
``h_x = 0``) conditions at the domain ends. ``Pe = inf`` removes surface diffusion
(pure advection of ``Gamma``).
"""

from __future__ import annotations

import math

from pyoomph import Equations
from pyoomph.expressions import grad, partial_t, var_and_test, weak


class LubricationEquations(Equations):
    """Film height, pressure and insoluble-surfactant transport on a line mesh.

    Args:
        beta: surfactant strength number, the fractional surface-tension reduction per
            unit coverage.
        Pe: surface Peclet number ``sigma_0 L / (mu D_s)``; ``math.inf`` drops the
            diffusive flux.
    """

    def __init__(self, beta: float, Pe: float):
        super().__init__()
        self.beta = beta
        self.Pe = Pe

    def define_fields(self) -> None:
        self.define_scalar_field("h", "C2")
        self.define_scalar_field("p", "C2")
        self.define_scalar_field("Gamma", "C2")

    def define_residuals(self) -> None:
        h, eta = var_and_test("h")
        p, q = var_and_test("p")
        Gamma, phi = var_and_test("Gamma")
        beta = self.beta
        self.add_residual(weak(partial_t(h), eta)
                          + weak(h**3 / 3 * grad(p) + beta * h**2 / 2 * grad(Gamma), grad(eta)))
        self.add_residual(weak(p, q) - weak((1 - beta * Gamma) * grad(h), grad(q)))
        flux = h**2 / 2 * Gamma * grad(p) + beta * h * Gamma * grad(Gamma)
        if not math.isinf(self.Pe):
            flux = flux + 1 / self.Pe * grad(Gamma)
        self.add_residual(weak(partial_t(Gamma), phi) + weak(flux, grad(phi)))
