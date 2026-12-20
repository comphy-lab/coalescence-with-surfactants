"""Each figure script, its catalogue row and the committed reduced data describe the same thing."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from contextlib import ExitStack
from unittest import mock

import matplotlib
import numpy as np

PAPER = Path(__file__).resolve().parents[1] / "papers" / "SurfactantCoalescence2027"
SCRIPTS = PAPER / "figure-scripts"
sys.path.insert(0, str(SCRIPTS))


def script(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    with mock.patch("matplotlib.use"):
        spec.loader.exec_module(module)
    return module


def run_main(module, **patches):
    """Capture Figure 7 without system TeX. Leave pre-existing figures open."""
    import matplotlib.pyplot as plt
    saved = []
    existing = set(plt.get_fignums())
    with ExitStack() as stack:
        stack.enter_context(matplotlib.rc_context({"text.usetex": False}))
        stack.enter_context(mock.patch.object(sys, "argv", [module.__name__]))
        stack.enter_context(mock.patch.object(module, "style", lambda: None))
        stack.enter_context(mock.patch.object(
            module, "save", lambda fig, args, name, **kw: saved.append((name, fig))))
        for attribute, value in patches.items():
            stack.enter_context(mock.patch.object(module, attribute, value))
        try:
            module.main()
        finally:
            for number in set(plt.get_fignums()) - existing:
                plt.close(number)
    return saved


def catalogue_row(figure: int) -> str:
    prefix = f"| {figure} |"
    rows = [line for line in (PAPER / "CATALOGUE.md").read_text().splitlines()
            if line.startswith(prefix)]
    if len(rows) != 1:
        raise AssertionError(f"expected one catalogue row for figure {figure}, found {len(rows)}")
    return rows[0]


class Figure5Test(unittest.TestCase):
    def test_selected_peaks_and_unfitted_guide(self):
        fig = script("fig_xfVSPe")
        self.assertIn("peaks.csv", catalogue_row(5))
        path = PAPER / "data" / "figure5b" / "peaks.csv"
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                         "b67bab410bbaa4aa6bb31d62500cbbd79de0cc8c2e28b842d192cecc6a02078d")
        rows = fig.read_peaks()
        self.assertEqual(rows.Lx.value_counts().to_dict(), {12: 120, 24: 16})
        self.assertEqual(sum(rows.peak_first > 100), 47)
        with matplotlib.rc_context({"text.usetex": False}):
            chart = fig.plt.figure()
            self.addCleanup(fig.plt.close, chart)
            fig.draw(chart, rows)
        ax, = chart.axes
        self.assertEqual((ax.get_xscale(), ax.get_yscale()), ("log", "log"))
        self.assertEqual(ax.get_xlim(), (1, 10000))
        self.assertEqual(len(ax.collections), 7)
        for points, (beta, group) in zip(ax.collections, rows.groupby("beta")):
            np.testing.assert_allclose(points.get_offsets(),
                                       np.column_stack([group.Pe, group.x_f / beta]))
        guide, = [line for line in ax.lines if len(line.get_xdata()) > 1]
        np.testing.assert_allclose(guide.get_ydata(), .0688 * guide.get_xdata())
        sample = rows[(rows.beta == .5) & (rows.Pe == 1)].iloc[0]
        self.assertAlmostEqual(sample.x_f / sample.beta, .174)

    def test_render_error_closes_only_the_panel(self):
        fig = script("fig_xfVSPe")
        caller = fig.plt.figure()
        self.addCleanup(fig.plt.close, caller)
        before = fig.plt.get_fignums()
        with mock.patch.object(sys, "argv", ["fig_xfVSPe"]), \
                mock.patch.object(fig.json, "loads", side_effect=ValueError("invalid hatching")):
            with self.assertRaisesRegex(ValueError, "invalid hatching"):
                fig.main()
        self.assertEqual(fig.plt.get_fignums(), before)

    def test_reject_invalid_or_incomplete_peak_table(self):
        fig = script("fig_xfVSPe")
        rows = fig.read_peaks()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "peaks.csv"
            for key, value in [("x_f", 0), ("x_f", np.nan), ("Pe", 2),
                               ("Lx", 6), ("field_after", rows.peak_last[0])]:
                with self.subTest(key=key, value=value):
                    bad = rows.copy()
                    bad.loc[0, key] = value
                    bad.to_csv(path, index=False)
                    with self.assertRaises(ValueError):
                        fig.read_peaks(path)
            rows.iloc[:-1].to_csv(path, index=False)
            with self.assertRaises(ValueError):
                fig.read_peaks(path)


class Figure7Test(unittest.TestCase):
    def test_script_catalogue_and_data_use_one_time(self) -> None:
        fig = script("fig_Pe1000")
        label = f"t = {fig.TIME:g}"
        self.assertIn(label, fig.__doc__.splitlines()[0])
        self.assertIn(label, catalogue_row(7).split("|")[2])
        index = json.loads((PAPER / "data" / "rerun" / "profiles" / "index.json").read_text())
        for rid, _beta in fig.CASES:
            entry = index[f"profiles/fig-Pe1000/{rid}_t{fig.TIME:g}.csv"]
            self.assertEqual(entry["run_id"], rid)
            self.assertEqual(entry["output_time"], fig.TIME)

    def test_main_loads_both_profiles_at_t_30(self) -> None:
        fig = script("fig_Pe1000")
        calls = []
        profile = fig.profile
        def capture(args, figure, rid, time):
            self.assertFalse(matplotlib.rcParams["text.usetex"])
            calls.append((figure, rid, time))
            return profile(args, figure, rid, time)

        with matplotlib.rc_context({"text.usetex": True}):
            saved = run_main(fig, profile=capture)
            self.assertTrue(matplotlib.rcParams["text.usetex"])
        self.assertEqual(calls, [("fig-Pe1000", "b0.1-pe1000-th20", 30.0),
                                 ("fig-Pe1000", "b0.5-pe1000-th20", 30.0)])
        (name, chart), = saved
        self.assertEqual(name, "fig-Pe1000")
        for col, (rid, beta) in enumerate(fig.CASES):
            path = PAPER / "data/rerun/profiles/fig-Pe1000" / f"{rid}_t30.csv"
            x, h, p, gamma = np.loadtxt(path, delimiter=",", skiprows=1).T
            stress = -beta * np.gradient(gamma, x)
            laplace = -.5 * h**2 * np.gradient(p, x)
            a, c, e = chart.axes[col::2]
            self.assertEqual([line.get_linestyle() for line in a.lines[1:]], ["--", "-.", "-"])
            for line, expected in [(a.lines[1], laplace), (a.lines[2], h * stress),
                                   (a.lines[3], laplace + h * stress),
                                   (c.lines[0], gamma), (e.lines[1], stress)]:
                np.testing.assert_array_equal(line.get_xdata(), x)
                np.testing.assert_allclose(line.get_ydata(), expected, atol=1e-11)

    def test_caller_survives_an_error_after_figure_creation(self):
        import matplotlib.pyplot as plt
        caller = plt.figure()
        self.addCleanup(plt.close, caller)
        existing = set(plt.get_fignums())
        backend = matplotlib.get_backend()
        fig = script("fig_Pe1000")

        def fail(*args):
            self.assertGreater(set(plt.get_fignums()), existing)
            raise RuntimeError("profile unavailable")

        with self.assertRaisesRegex(RuntimeError, "profile unavailable"):
            run_main(fig, profile=fail)
        self.assertEqual(matplotlib.get_backend(), backend)
        self.assertEqual(set(plt.get_fignums()), existing)


if __name__ == "__main__":
    unittest.main()
