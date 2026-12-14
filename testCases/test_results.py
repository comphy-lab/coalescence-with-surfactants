"""Snapshot diagnostics of the paper's quoted-number script."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

import numpy as np

SCRIPTS = Path(__file__).resolve().parents[1] / "papers" / "SurfactantCoalescence2027" / "figure-scripts"
sys.path.insert(0, str(SCRIPTS))
SPEC = importlib.util.spec_from_file_location("results", SCRIPTS / "results.py")
results = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(results)


class SignChangesTest(unittest.TestCase):
    def test_crossing_between_samples_is_interpolated(self) -> None:
        x = np.array([0.0, 1.0, 2.0])
        self.assertEqual(results.sign_changes(x, np.array([1.0, -1.0, -2.0])), [0.5])

    def test_crossing_at_an_exact_zero_sample(self) -> None:
        x = np.array([0.0, 1.0, 2.0])
        self.assertEqual(results.sign_changes(x, np.array([1.0, 0.0, -1.0])), [1.0])

    def test_zero_plateau_between_opposite_signs_is_one_crossing(self) -> None:
        x = np.arange(5.0)
        self.assertEqual(results.sign_changes(x, np.array([1.0, 0.0, 0.0, 0.0, -1.0])), [2.0])

    def test_no_crossing_is_reported_across_a_nonfinite_gap(self) -> None:
        x = np.arange(3.0)
        self.assertEqual(results.sign_changes(x, np.array([1.0, np.nan, 2.0])), [])
        self.assertEqual(results.sign_changes(x, np.array([1.0, np.nan, -1.0])), [])
        x = np.arange(4.0)
        self.assertEqual(results.sign_changes(x, np.array([np.nan, 1.0, -1.0, np.inf])), [1.5])

    def test_touching_zero_without_a_sign_change_is_not_a_crossing(self) -> None:
        x = np.arange(4.0)
        self.assertEqual(results.sign_changes(x, np.array([1.0, 0.0, 0.0, 2.0])), [])


if __name__ == "__main__":
    unittest.main()
