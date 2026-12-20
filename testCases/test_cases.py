"""Every committed case is valid, and the case validator names each defect."""

from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from coalescence_surfactants.cases import SCHEMA, case_problems, validate_case

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CASE = ROOT / "simulationCases" / "coalescence.json"
CASE_FOLDERS = ("simulationCases", "validationCases", "verificationCases", "modelComparisonCases",
                "papers")


def committed_cases() -> list[tuple[Path, dict]]:
    """Every ``pyoomph-case-v1`` file in the case-owning folders; other JSON is skipped."""
    cases = []
    for folder in CASE_FOLDERS:
        for path in sorted((ROOT / folder).rglob("*.json")):
            value = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(value, dict) and value.get("schema") == SCHEMA:
                cases.append((path, value))
    return cases


class CommittedCaseTests(unittest.TestCase):
    def test_default_case_is_committed(self) -> None:
        self.assertTrue(DEFAULT_CASE.is_file())

    def test_every_committed_case_is_valid(self) -> None:
        cases = committed_cases()
        self.assertTrue(cases)
        for path, case in cases:
            with self.subTest(case=str(path.relative_to(ROOT))):
                self.assertEqual(case_problems(case), [])


class ValidatorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.case = json.loads(DEFAULT_CASE.read_text(encoding="utf-8"))

    def test_each_defect_is_named(self) -> None:
        defects = {
            "schema": lambda c: c.update(schema="other"),
            "case_id": lambda c: c.update(case_id=""),
            "geometry.kind": lambda c: c["geometry"].update(kind="spherical"),
            "geometry.coordinates": lambda c: c["geometry"].update(
                coordinates=list(reversed(c["geometry"]["coordinates"]))),
            "geometry.frame": lambda c: c["geometry"].update(frame="rotating"),
            "geometry.kind ": lambda c: c["geometry"].update(kind="axisymmetric",
                                                              coordinates=["r", "z"]),
            "geometry.kind  ": lambda c: c["geometry"].update(kind=["planar"]),
            "geometry.frame ": lambda c: c["geometry"].update(frame="co-moving"),
            "nondimensionalization": lambda c: c.update(nondimensionalization={}),
            "physics.problem": lambda c: c["physics"].update(problem=""),
            "physics.beta": lambda c: c["physics"].update(beta=-0.1),
            "physics.Pe": lambda c: c["physics"].update(Pe=0),
            "physics.Gamma0": lambda c: c["physics"].update(Gamma0=1.5),
            "physics.theta_deg": lambda c: c["physics"].update(theta_deg=90),
            "physics.precursor_thickness": lambda c: c["physics"].update(precursor_thickness=0),
            "physics.beta * physics.Gamma0": lambda c: c["physics"].update(beta=2.0, Gamma0=0.8),
        }
        for name, spoil in defects.items():
            case = copy.deepcopy(self.case)
            spoil(case)
            with self.subTest(defect=name):
                problems = case_problems(case)
                self.assertTrue(any(name.strip() in problem for problem in problems), problems)
                with self.assertRaises(SystemExit):
                    validate_case(case)

    def test_infinite_peclet_is_accepted_only_as_the_string_inf(self) -> None:
        case = copy.deepcopy(self.case)
        case["physics"]["Pe"] = "inf"
        self.assertEqual(case_problems(case), [])
        for bad in ("Infinity", float("inf"), True, None):
            case["physics"]["Pe"] = bad
            with self.subTest(Pe=bad):
                self.assertTrue(any("physics.Pe" in p for p in case_problems(case)))

    def test_every_problem_is_reported_together(self) -> None:
        problems = case_problems({"schema": "other", "geometry": {}, "physics": {}})
        for field in ("schema", "case_id", "geometry.kind", "geometry.frame",
                      "nondimensionalization", "physics"):
            self.assertTrue(any(field in problem for problem in problems), (field, problems))

    def test_a_non_object_is_refused(self) -> None:
        self.assertEqual(case_problems([]), ["the case is not a JSON object"])


if __name__ == "__main__":
    unittest.main()
