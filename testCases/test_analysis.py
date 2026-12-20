"""Run-output diagnostics on small hand-built profiles (no pyoomph)."""

import gzip
import math
import tempfile
import unittest
from pathlib import Path

import numpy as np

from coalescence_surfactants.analysis import cancellation, maximum_excursion, neck, profile_files


class CancellationTest(unittest.TestCase):
    def test_interval_is_clipped_to_the_bridge_on_a_nonuniform_grid(self):
        # Nodes stop short of x = +-1 inside the interval; the end lobes must count.
        x = np.array([-1.5, -0.25, 0.25, 1.5])
        T = np.array([2.0, 1.0, 1.0, -6.0])
        chi, signed, unsigned = cancellation(x, T)
        # Compare with a fine sampling of the same piecewise-linear interpolant.
        xs = np.linspace(-1, 1, 200001)
        Tl = np.interp(xs, x, T)
        self.assertAlmostEqual(signed, np.trapezoid(Tl, xs), places=6)
        self.assertAlmostEqual(unsigned, np.trapezoid(np.abs(Tl), xs), places=6)
        self.assertGreater(chi, 0.0)

    def test_nodes_on_the_interval_ends(self):
        x = np.array([-1.0, -0.25, 0.25, 1.0])
        T = np.array([2.0, 1.0, 1.0, -6.0])
        chi, signed, unsigned = cancellation(x, T)
        self.assertAlmostEqual(signed, -0.25)
        self.assertAlmostEqual(chi, 1 - 0.25 / unsigned)

    def test_one_signed_stress_has_no_cancellation(self):
        x = np.linspace(-2, 2, 41)
        chi, _, _ = cancellation(x, np.exp(-x**2))
        self.assertAlmostEqual(chi, 0.0)

    def test_undefined_when_the_profile_does_not_span_the_bridge(self):
        x = np.linspace(-0.5, 0.5, 11)
        self.assertTrue(math.isnan(cancellation(x, np.ones_like(x))[0]))
        self.assertTrue(math.isnan(cancellation(np.linspace(-2, 2, 5), np.zeros(5))[0]))


class NeckTest(unittest.TestCase):
    def test_neck_is_the_minimum_nearest_the_origin(self):
        x = np.linspace(-3, 3, 6001)
        h = 0.2 - 0.15 * np.exp(-((x - 0.1) / 0.3) ** 2) + 0.01 * np.cos(9 * x) ** 2
        x0, h0 = neck(x, h)
        self.assertLess(abs(x0 - 0.1), 0.05)
        self.assertAlmostEqual(h0, float(np.interp(x0, x, h)))

    def test_maximum_excursion(self):
        t = np.arange(5.0)
        self.assertEqual(maximum_excursion(t, np.array([0, 0.1, 0.3, 0.2, 0.1])), (0.3, 2.0))


class ProfileFilesTest(unittest.TestCase):
    TEXT = "# @time=1.5\n0 1 2 3\n1 2 3 4\n"

    def _run(self, tmp: str, gz_text: str) -> Path:
        domain = Path(tmp) / "domain"
        domain.mkdir()
        (domain / "domain_000000.txt").write_text(self.TEXT)
        (domain / "domain_000001.txt").write_text(self.TEXT.replace("1.5", "2.5"))
        with gzip.open(domain / "domain_000000.txt.gz", "wt") as stream:
            stream.write(gz_text)
        return Path(tmp)

    def test_an_interrupted_compression_counts_one_output_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = profile_files(self._run(tmp, self.TEXT))
        self.assertEqual([f.name for f in files], ["domain_000000.txt", "domain_000001.txt"])

    def test_two_copies_that_differ_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                profile_files(self._run(tmp, self.TEXT.replace("0 1 2 3", "0 1 2 9")))


if __name__ == "__main__":
    unittest.main()
