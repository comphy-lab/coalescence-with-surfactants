#!/usr/bin/env python3
"""Write the neck and stress-cancellation history of one finished run.

    python postProcess/reduce_run.py <run-folder> <case-file> [--compress]

The run must pass the acceptance checks of ``coalescence_surfactants.runs`` against
``case-file`` (the committed case it was launched with). The script writes
``<run>/series.csv`` with one row per output: ``t, h0, x0, chi, I_T, I_absT`` (neck height
and position; cancellation ``chi`` of the Marangoni stress over ``|x| < 1`` with its
signed and unsigned integrals). ``series.csv`` is published exclusively and never
replaced. ``--compress`` then gzips every ``domain/domain_*.txt`` in place; the
analysis readers accept either form. Rerunning with ``--compress`` after an interruption
finishes the compression and leaves an existing ``series.csv`` untouched.
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from coalescence_surfactants.analysis import SERIES_COLUMNS, time_series  # noqa: E402
from coalescence_surfactants.runs import checked_manifest  # noqa: E402

SERIES = "series.csv"


def publish(staged: Path, target: Path) -> None:
    """Publish ``staged`` as ``target`` only if ``target`` does not exist, then drop ``staged``."""
    try:
        os.link(staged, target)
    finally:
        staged.unlink()


def staging(target: Path) -> Path:
    """A new, uniquely named empty file beside ``target``."""
    fd, name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".partial", dir=target.parent)
    os.close(fd)
    return Path(name)


def compress(run: Path) -> int:
    """Gzip each plain profile file; remove the original only once a verified copy exists."""
    count = 0
    for path in sorted((run / "domain").glob("domain_*.txt")):
        target = path.with_name(path.name + ".gz")
        plain = path.read_bytes()
        if not target.exists():
            staged = staging(target)
            with gzip.open(staged, "wb", compresslevel=6) as dst:
                dst.write(plain)
            try:
                publish(staged, target)
            except FileExistsError:
                pass  # another reducer published it first; verified below
        with gzip.open(target, "rb") as check:
            if check.read() != plain:
                raise RuntimeError(f"{target}: compressed copy differs from {path}")
        path.unlink()
        count += 1
    return count


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run", type=Path)
    parser.add_argument("case", type=Path)
    parser.add_argument("--compress", action="store_true", help="gzip the profile files afterwards")
    args = parser.parse_args(argv)
    try:
        checked_manifest(args.run, args.case)
    except ValueError as exc:
        raise SystemExit(f"refused: {exc}") from exc
    out = args.run / SERIES
    if out.exists() and not args.compress:
        raise SystemExit(f"refused: {out} exists; a run's series is written once")
    if out.exists():
        print(f"kept {out}; finishing compression")
    else:
        beta = float(json.loads(args.case.read_text(encoding="utf-8"))["physics"]["beta"])
        data = time_series(args.run, beta)
        staged = staging(out)
        np.savetxt(staged, data, delimiter=",", header=",".join(SERIES_COLUMNS), comments="",
                   fmt="%.10g")
        try:
            publish(staged, out)
        except FileExistsError as exc:
            raise SystemExit(f"refused: {out} was written by another reducer") from exc
        print(f"wrote {out} ({len(data)} outputs)")
    if args.compress:
        print(f"compressed {compress(args.run)} profile files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
