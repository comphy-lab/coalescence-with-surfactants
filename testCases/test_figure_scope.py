"""Each figure script, its catalogue row and the committed reduced data describe the same thing."""

from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

PAPER = Path(__file__).resolve().parents[1] / "papers" / "SurfactantCoalescence2027"
SCRIPTS = PAPER / "figure-scripts"
sys.path.insert(0, str(SCRIPTS))


def script(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_main(module, **patches) -> list:
    """Run a figure script's main() with the default arguments; return the saved figures."""
    saved = []
    with mock.patch.object(sys, "argv", [module.__name__]), \
            mock.patch.object(module, "save", lambda fig, args, name: saved.append((name, fig))):
        for attribute, value in patches.items():
            setattr(module, attribute, value)
        module.main()
    return saved


def catalogue_row(figure: int) -> str:
    prefix = f"| {figure} |"
    rows = [line for line in (PAPER / "CATALOGUE.md").read_text().splitlines()
            if line.startswith(prefix)]
    if len(rows) != 1:
        raise AssertionError(f"expected one catalogue row for figure {figure}, found {len(rows)}")
    return rows[0]


class Figure5Test(unittest.TestCase):
    def test_the_panel_plots_the_rerun_table_with_a_fit_to_it(self) -> None:
        import pandas as pd
        fig = script("fig_xfVSPe")
        self.assertIn("data/rerun/xf.csv", fig.__doc__.splitlines()[0])
        self.assertNotIn("table(args, \"xf_vs_Pe", (SCRIPTS / "fig_xfVSPe.py").read_text())
        row = catalogue_row(5)
        self.assertIn("`xf.csv`", row)
        self.assertIn("not plotted", row)
        xf = pd.read_csv(PAPER / "data" / "rerun" / "xf.csv")
        fit = fig.low_pe_fit(xf)
        low = xf[(xf["Pe"] >= 1) & (xf["Pe"] <= 10)]
        self.assertEqual(fit["points"], len(low))
        self.assertGreater(fit["points"], 2)
        self.assertEqual(fit["pe_range"], [1.0, 10.0])

    def test_main_draws_the_fit_to_the_rerun_table(self) -> None:
        import pandas as pd
        fig = script("fig_xfVSPe")
        read = []
        table = fig.table
        saved = run_main(fig, table=lambda args, name: read.append(name) or table(args, name))
        self.assertEqual(read, ["xf.csv"])
        self.assertEqual([name for name, _ in saved], ["fig-xfVSPe"])
        fit = fig.low_pe_fit(pd.read_csv(PAPER / "data" / "rerun" / "xf.csv"))
        lines = [line for line in saved[0][1].axes[0].get_lines()
                 if line.get_label().startswith("fit")]
        self.assertEqual(len(lines), 1)
        pe, y = lines[0].get_data()
        self.assertEqual((pe.min(), pe.max()), (1.0, 10.0))
        np.testing.assert_allclose(y, np.exp(fit["intercept"]) * pe ** fit["slope"])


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
        saved = run_main(fig, profile=lambda args, figure, rid, time:
                         calls.append((figure, rid, time)) or profile(args, figure, rid, time))
        self.assertEqual(calls, [("fig-Pe1000", rid, 30.0) for rid, _beta in fig.CASES])
        self.assertEqual([name for name, _ in saved], ["fig-Pe1000"])


if __name__ == "__main__":
    unittest.main()
