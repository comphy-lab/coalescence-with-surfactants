#!/usr/bin/env python3
"""Check that the figure style can render here: run before starting the campaign.

The figures use matplotlib's ``text.usetex``, which calls the system ``latex`` with
``amsmath`` and Computer Modern Type 1 fonts. This renders one labelled axis to PDF in a
temporary folder and exits nonzero, naming the failure, if that does not work.
"""

import shutil
import sys
import tempfile
from pathlib import Path

from _common import plt, style


def main() -> int:
    if shutil.which("latex") is None:
        print("render check failed: no 'latex' executable on PATH", file=sys.stderr)
        return 1
    style()
    plt.rcParams["text.latex.preamble"] += r"\usepackage{lmodern}"
    fig, ax = plt.subplots(figsize=(2, 2))
    ax.plot([0, 1], [0, 1])
    ax.set_xlabel(r"$\tfrac{c_v\beta\Gamma_0 Pe^{1/2}\theta^4}{3\sqrt{\pi}}$")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            fig.savefig(Path(tmp) / "check.pdf")
    except Exception as exc:  # matplotlib reports LaTeX failures as RuntimeError and others
        print(f"render check failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    finally:
        plt.close(fig)
    print("render check passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
