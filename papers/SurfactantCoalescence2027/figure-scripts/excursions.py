"""Bracketed rightward displacements for figure 5(b), in contact-radius units."""

from pathlib import Path

import numpy as np
import pandas as pd

from _common import PAPER, campaign

PEAKS = PAPER / "data" / "figure5b" / "peaks.csv"


def read_peaks(path: Path = PEAKS) -> pd.DataFrame:
    rows = pd.read_csv(path)
    expected = {(float(r["beta"]), float(r["Pe"])) for r in campaign().values()
                if "fig-xfVSPe" in r["uses"].split(";")}
    if len(rows) != 136 or set(zip(rows.beta, rows.Pe)) != expected or len(expected) != 136:
        raise ValueError("Expected each of the 136 figure 5(b) pairs exactly once")
    numeric = rows[["x_f", "Lx", "N", "dx_peak", "peak_first", "peak_last",
                    "field_before", "field_after", "trusted_end"]]
    wide = rows.beta.isin([0.1, 0.5]) & (rows.Pe <= 50)
    valid = (np.isfinite(numeric).all(axis=1)
             & (rows.Lx == np.where(wide, 24, 12))
             & (rows.N > 0) & (rows.N % 1 == 0)
             & (rows.dx_peak > 0) & (rows.x_f >= 10 * rows.dx_peak)
             & (rows.x_f / rows.beta).between(0.01, 2)
             & (rows.field_before >= 0) & (rows.field_before < rows.peak_first)
             & (rows.peak_first <= rows.peak_last) & (rows.peak_last < rows.field_after)
             & (rows.field_after <= rows.trusted_end + 1e-7))
    if not valid.all():
        raise ValueError(f"Invalid or unbracketed excursion in {path} at rows "
                         f"{rows.index[~valid].tolist()}")
    return rows
