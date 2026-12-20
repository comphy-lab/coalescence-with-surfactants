"""Snapshot diagnostics of the paper's quoted-number script."""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

from unittest import mock

import numpy as np

SCRIPTS = Path(__file__).resolve().parents[1] / "papers" / "SurfactantCoalescence2027" / "figure-scripts"
sys.path.insert(0, str(SCRIPTS))
SPEC = importlib.util.spec_from_file_location("results", SCRIPTS / "results.py")
results = importlib.util.module_from_spec(SPEC)
with mock.patch("matplotlib.use"):
    SPEC.loader.exec_module(results)


class FigureDataTest(unittest.TestCase):
    def test_results_use_selected_excursions_and_both_snapshot_times(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(
                sys, "argv", ["results.py", "--out", tmp]):
            results.main()
            output = json.loads((Path(tmp) / "results.json").read_text())
        self.assertEqual(output["xf"]["source"], "figure5b/peaks.csv")
        self.assertEqual(output["xf"]["points"], 136)
        self.assertNotIn("low_pe_fit", output["xf"])
        self.assertEqual(output["beta_c"]["from_xf"], [.1, .15])
        for t in (10, 30):
            snapshots = output[f"snapshot_t{t}"]
            self.assertEqual([row["time"] for row in snapshots], [t, t])
            self.assertAlmostEqual(snapshots[0]["chi"], output["chi_beta0.1_pe1000"][f"chi_at_t{t}"])
        self.assertAlmostEqual(output["snapshot_t30"][0]["u_s_zeros"][0], .47, places=2)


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
