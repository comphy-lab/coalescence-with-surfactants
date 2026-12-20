#!/usr/bin/env python3
"""Reduce the campaign's run folders to the curve-level data the figure scripts plot.

    python reduce_campaign.py <run-root> [--out data/rerun]

``<run-root>/<run-id>/`` must hold the run written by the ``run_t*.sh`` script that
``campaign.py`` assigns to that id. Every run is accepted only after its
``run-manifest.json`` matches the committed case in ``cases/`` (case id and SHA-256), a
clean component commit, the pyoomph commit pinned in ``pyproject.toml`` and exactly the
numerical options of its run script, it was a fresh run, and ``progress.jsonl`` reports
that the script's stop time was reached; it must hold the ``series.csv`` written by
``postProcess/reduce_run.py``. A profile snapshot is refused unless an output lies within
half an output step of the requested time. All runs must come from one component commit
and one pyoomph commit; ``revision.json`` records both beside the reduced data, with any
run left out by ``--exclude`` (only check runs, ``EXCLUDABLE_USES``) and the stated reason. The outputs
are small CSV files (see ``data/README.md``).
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))

from coalescence_surfactants.analysis import maximum_excursion, profile_at  # noqa: E402
from coalescence_surfactants.runs import (checked_manifest, pinned_pyoomph_commit,  # noqa: E402
                                          script_options)

PYOOMPH = pinned_pyoomph_commit(HERE.parents[1])

# Profile snapshots: figure -> [(run id, times, x window, columns)].
FULL = ("x", "h", "p", "Gamma")
PROFILES = {
    "fig-earlyTime": [("b0.1-pe1-th20", [0.1, 10.0], (-0.35, 0.35), FULL)],
    "fig-earlyTimeCollapse": [
        ("b0.1-pe1-th10", [float(t) for t in range(4, 16)], (-0.12, 0.12), ("x", "h")),
        ("b0.1-pe1-th20", [round(1.0 + 0.1 * i, 1) for i in range(11)], (-0.12, 0.12), ("x", "h")),
    ],
    "fig-tbl": [("b0.1-pe1-th20", [5.0, 10.0, 15.0, 20.0, 25.0], (-3.0, 3.0), ("x", "Gamma"))],
    "fig-Pe1000_snapshots": [("b0.1-pe1000-th20", [5.0, 10.0, 30.0], (-0.45, 0.45), FULL),
                             ("b0.5-pe1000-th20", [5.0, 20.0, 80.0], (-0.45, 0.45), FULL)],
    # Wider than the plotted |x| <= 1 so that the nodes bracketing x = +-1 are kept and the
    # cancellation chi over [-1, 1] can be computed from the export.
    # t = 30 is the time figure 7 is drawn at; t = 10 feeds the quoted-number snapshot.
    "fig-Pe1000": [("b0.1-pe1000-th20", [10.0, 30.0], (-1.05, 1.05), FULL),
                   ("b0.5-pe1000-th20", [10.0, 30.0], (-1.05, 1.05), FULL)],
    "fig-vorticity": [("b0.1-pe1000-th20", [30.0], (-0.35, 0.35), FULL),
                      ("b0.5-pe1000-th20", [30.0], (-0.35, 0.35), FULL)],
    "fig-shock": [("b0.1-pe1000000-th20", [10.0, 20.0], (-0.35, 0.35), FULL),
                  ("b0.1-pe1000000-th20", [100.0], (-0.3, 1.7), FULL)],
    "fig-travelling": [("b0.5-peinf-th20-hp0.001", [0.0, 40.0, 100.0], (-2.2, 2.2), ("x", "h", "Gamma"))],
}
# Runs whose full neck history is kept.
# Campaign uses that are checks beside a figure and supply no figure panel or quoted number;
# only a run whose every use is listed here may be left out with --exclude.
EXCLUDABLE_USES = {"travelling-h_inf-check"}
NECK_SERIES = {"fig-lowPe": "lowpe_neck.csv", "fig-travelling": "travelling_neck.csv",
               "travelling-h_inf-check": "travelling_neck.csv", "clean-limit": "clean_neck.csv"}


def campaign() -> dict[str, dict]:
    with (HERE / "campaign.csv").open(newline="") as stream:
        return {row["run_id"]: row for row in csv.DictReader(stream)}


def accepted(run_root: Path, rid: str, script: str) -> tuple[Path, dict]:
    run = run_root / rid
    try:
        manifest = checked_manifest(run, HERE / "cases" / f"{rid}.json", HERE / script, PYOOMPH)
    except ValueError as exc:
        raise SystemExit(f"refused: {exc}") from exc
    return run, manifest


def single_revision(manifests: dict[str, dict]) -> dict:
    """The one component and pyoomph commit shared by every run; refuse a mixed campaign."""
    revisions: dict[tuple[str, str], list[str]] = {}
    for rid, manifest in sorted(manifests.items()):
        key = (str(manifest["component_commit"]), str(manifest["pyoomph"]["commit"]))
        revisions.setdefault(key, []).append(rid)
    if len(revisions) != 1:
        detail = "; ".join(f"component {c[:12]}, pyoomph {p[:12]}: {len(r)} runs, e.g. {r[0]}"
                           for (c, p), r in revisions.items())
        raise SystemExit(f"refused: the runs come from more than one revision ({detail}); "
                         "rerun the odd ones from one commit")
    (component, pyoomph), = revisions
    return {"component_commit": component, "pyoomph_commit": pyoomph, "runs": len(manifests)}


def snapshot(run: Path, time: float, script: str):
    """The output nearest ``time``; refused unless within half an output step of it."""
    prof = profile_at(run, time)
    tolerance = 0.5 * float(script_options(HERE / script)["--outstep"]) + 1e-9
    if abs(prof.time - time) > tolerance:
        raise SystemExit(f"refused: {run.name} has no output within {tolerance:g} of t = {time:g} "
                         f"(nearest {prof.time:g})")
    return prof


def write_csv(path: Path, header: list[str], rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        for row in rows:
            writer.writerow([f"{v:.10g}" if isinstance(v, float) else v for v in row])


def series(run: Path) -> np.ndarray:
    """The run's ``series.csv`` (written by ``postProcess/reduce_run.py``): t, h0, x0, chi."""
    path = run / "series.csv"
    if not path.is_file():
        raise SystemExit(f"refused: {path} missing; run postProcess/reduce_run.py on the run first")
    return np.loadtxt(path, delimiter=",", skiprows=1, ndmin=2)[:, :4]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run_root", type=Path)
    parser.add_argument("--out", type=Path, default=HERE / "data" / "rerun")
    parser.add_argument("--exclude", action="append", default=[], metavar="RUN_ID=REASON",
                        help="leave out a check run (see EXCLUDABLE_USES), with the reason; "
                             "recorded in revision.json")
    args = parser.parse_args()
    runs = campaign()
    excluded = {}
    for item in args.exclude:
        rid, _, reason = item.partition("=")
        if rid not in runs or not reason.strip():
            print(f"refused: --exclude {item!r} must be RUN_ID=REASON for a campaign run", file=sys.stderr)
            return 1
        needed = [u for u in runs[rid]["uses"].split(";") if u not in EXCLUDABLE_USES]
        if needed or any(rid == spec[0] for specs in PROFILES.values() for spec in specs):
            print(f"refused: {rid} supplies {needed or 'a profile'}; only check runs "
                  f"({', '.join(sorted(EXCLUDABLE_USES))}) can be excluded", file=sys.stderr)
            return 1
        excluded[rid] = reason.strip()
    runs = {rid: row for rid, row in runs.items() if rid not in excluded}
    missing = [rid for rid in runs if not (args.run_root / rid).is_dir()]
    if missing:
        print(f"refused: {len(missing)} runs missing, e.g. {missing[:5]}", file=sys.stderr)
        return 1
    final = args.out
    if final.exists() and not is_replaceable_export(final):
        print(f"refused: {final} is neither empty nor a previous export (no revision.json)",
              file=sys.stderr)
        return 1
    final.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{final.name}-staging-", dir=final.parent))
    args.out = staging
    try:
        export(args, runs, excluded)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    publish(staging, final)
    return 0


def is_replaceable_export(folder: Path) -> bool:
    """An existing ``--out`` may be replaced only if it is empty or a previous export."""
    return folder.is_dir() and (not any(folder.iterdir()) or (folder / "revision.json").is_file())


def publish(staging: Path, final: Path) -> None:
    """Replace ``final`` by the complete ``staging`` folder as a whole, never file by file.

    The previous export moves to a fresh backup folder first and is restored if the final
    rename fails; it is deleted only once the new export is in place.
    """
    backup = None
    if final.exists():
        backup = Path(tempfile.mkdtemp(prefix=f".{final.name}-previous-", dir=final.parent))
        backup.rmdir()
        final.rename(backup)
    try:
        staging.rename(final)
    except BaseException:
        if backup is not None and not final.exists():
            backup.rename(final)
        shutil.rmtree(staging, ignore_errors=True)
        raise
    if backup is not None:
        shutil.rmtree(backup)


def export(args: argparse.Namespace, runs: dict, excluded: dict) -> None:
    """Write the complete reduced data set into the staging folder ``args.out``."""
    neck_rows: dict[str, list] = {name: [] for name in NECK_SERIES.values()}
    xf_rows, chi_rows, chi_t_rows = [], [], []
    checked = {rid: accepted(args.run_root, rid, row["script"]) for rid, row in sorted(runs.items())}
    revision = single_revision({rid: manifest for rid, (_, manifest) in checked.items()})
    revision["excluded"] = excluded
    for rid, row in sorted(runs.items()):
        run = checked[rid][0]
        beta, uses = float(row["beta"]), row["uses"].split(";")
        data = series(run)
        for use, name in NECK_SERIES.items():
            if use in uses:
                neck_rows[name] += [(rid, *r[:3]) for r in data]
        if "fig-xfVSPe" in uses:
            # x_f over t <= 100 for every sweep run, whatever its stop time.
            keep = data[:, 0] <= 100 + 1e-9
            xf, tf = maximum_excursion(data[keep, 0], data[keep, 2])
            xf_rows.append((rid, beta, row["Pe"], xf, tf))
        if "fig_chi_analysis" in uses:
            # chi_max over t <= 100 for every sweep run, whatever its stop time.
            window = data[data[:, 0] <= 100 + 1e-9]
            finite = np.isfinite(window[:, 3]).any()
            i = int(np.nanargmax(window[:, 3])) if finite else 0
            chi_max = float(window[i, 3]) if finite else float("nan")
            chi_rows.append((rid, beta, row["Pe"], chi_max, float(window[i, 0])))
            if beta == 0.1:
                chi_t_rows += [(row["Pe"], r[0], r[3]) for r in data]
        print(f"reduced {rid} ({len(data)} outputs)", file=sys.stderr)
    for name, rows in neck_rows.items():
        write_csv(args.out / name, ["run_id", "t", "h0", "x0"], rows)
    write_csv(args.out / "xf.csv", ["run_id", "beta", "Pe", "x_f", "t_f"], xf_rows)
    write_csv(args.out / "chi_max.csv", ["run_id", "beta", "Pe", "chi_max", "t_chi_max"], chi_rows)
    write_csv(args.out / "chi_beta0.1.csv", ["Pe", "t", "chi"], chi_t_rows)
    manifest = {}
    for figure, specs in PROFILES.items():
        for rid, times, (x_lo, x_hi), columns in specs:
            run = args.run_root / rid
            for time in times:
                prof = snapshot(run, time, runs[rid]["script"])
                inside = (prof.x >= x_lo) & (prof.x <= x_hi)
                values = {"x": prof.x, "h": prof.h, "p": prof.p, "Gamma": prof.Gamma}
                name = f"profiles/{figure}/{rid}_t{time:g}.csv"
                write_csv(args.out / name, list(columns),
                          zip(*(values[c][inside].astype(float) for c in columns)))
                manifest[name] = {"run_id": rid, "requested_time": time, "output_time": prof.time}
    (args.out / "revision.json").write_text(json.dumps(revision, indent=1, sort_keys=True) + "\n")
    (args.out / "profiles").mkdir(parents=True, exist_ok=True)
    (args.out / "profiles" / "index.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
