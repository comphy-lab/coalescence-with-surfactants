"""Each figure script, its catalogue row and the committed reduced data describe the same thing."""

from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path

PAPER = Path(__file__).resolve().parents[1] / "papers" / "SurfactantCoalescence2027"
SCRIPTS = PAPER / "figure-scripts"
sys.path.insert(0, str(SCRIPTS))


def script(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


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


if __name__ == "__main__":
    unittest.main()
