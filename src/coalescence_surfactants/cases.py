"""Validation of ``pyoomph-case-v1`` case files before a run.

A case supplies the physics of one simulation; every numerical parameter and the stop
criterion come from the runner's options, which the run manifest records. Every runner
validates the whole case before it creates any output, and the validator names every
problem, so a malformed case fails before a run starts rather than part-way.
"""

from __future__ import annotations

import math
import re
from typing import Any

SCHEMA = "pyoomph-case-v1"
CASE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}")
COORDINATES = {"planar": ["x", "y"]}


def _number(value: Any) -> bool:
    """A finite int or float; booleans and integers too large for a float are not numbers here."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _positive(value: Any) -> bool:
    return _number(value) and value > 0


PROBLEM = "sessile-drop-coalescence-insoluble-surfactant"


def peclet(value: Any) -> float | None:
    """The surface Peclet number as a float: a positive number, or ``"inf"`` for no diffusion."""
    if value == "inf":
        return math.inf
    return float(value) if _positive(value) else None


def physics_problems(physics: dict) -> list[str]:
    """Every way ``physics`` departs from what the coalescence runner reads.

    Fields: ``problem``; ``beta`` (surfactant strength number, >= 0); ``Pe`` (surface
    Peclet number, > 0, or ``"inf"``); ``Gamma0`` (initial coverage of the left drop,
    0..1); ``theta_deg`` (contact angle, 0..90 degrees); ``precursor_thickness``
    (``h_inf / L``, > 0). The equation of state needs ``beta * Gamma0 < 1``.
    """
    problems = []
    if physics.get("problem") != PROBLEM:
        problems.append(f"physics.problem must be {PROBLEM!r}")
    beta = physics.get("beta")
    if not _number(beta) or beta < 0:
        problems.append("physics.beta must be a finite number >= 0")
    if peclet(physics.get("Pe")) is None:
        problems.append("physics.Pe must be a finite positive number or \"inf\"")
    gamma0 = physics.get("Gamma0")
    if not _number(gamma0) or not 0 <= gamma0 <= 1:
        problems.append("physics.Gamma0 must be a number in [0, 1]")
    theta = physics.get("theta_deg")
    if not _number(theta) or not 0 < theta < 90:
        problems.append("physics.theta_deg must be a number in (0, 90)")
    if not _positive(physics.get("precursor_thickness")):
        problems.append("physics.precursor_thickness must be a finite positive number")
    if _number(beta) and _number(gamma0) and beta * gamma0 >= 1:
        problems.append("physics.beta * physics.Gamma0 must be below 1 (sigma = 1 - beta Gamma > 0)")
    return problems


def case_problems(case: Any) -> list[str]:
    """Every way ``case`` departs from the schema the runners support; empty when it is valid."""
    if not isinstance(case, dict):
        return ["the case is not a JSON object"]
    problems = []
    if case.get("schema") != SCHEMA:
        problems.append(f"schema must be {SCHEMA!r}")
    case_id = case.get("case_id")
    if not isinstance(case_id, str) or not CASE_ID.fullmatch(case_id):
        problems.append("case_id must be 1-80 letters, digits, '.', '_' or '-', starting with a letter or digit")
    geometry = case.get("geometry")
    if not isinstance(geometry, dict):
        problems.append("geometry must be an object")
    else:
        # The solver builds a Cartesian line mesh in the laboratory frame only.
        if geometry.get("kind") != "planar":
            problems.append("geometry.kind must be 'planar' (the solver is planar only)")
        if geometry.get("coordinates") != COORDINATES["planar"]:
            problems.append(f"geometry.coordinates must be {COORDINATES['planar']}")
        if geometry.get("frame") != "laboratory":
            problems.append("geometry.frame must be 'laboratory' (the solver has no moving frame)")
    scales = case.get("nondimensionalization")
    if not isinstance(scales, dict) or not scales:
        problems.append("nondimensionalization must be a non-empty object")
    physics = case.get("physics")
    if not isinstance(physics, dict) or not physics:
        problems.append("physics must be a non-empty object")
    else:
        problems.extend(physics_problems(physics))
    return problems


def validate_case(case: Any) -> None:
    """Refuse a case that :func:`case_problems` rejects, naming every problem."""
    problems = case_problems(case)
    if problems:
        raise SystemExit("invalid case: " + "; ".join(problems))
