#!/usr/bin/env python3
"""Define every simulation behind the paper's figures and write its case files.

Running this script (re)writes ``cases/<run-id>.json`` and ``campaign.csv``. Each row of
``campaign.csv`` names the run, its physics, the run script that carries its numerical
options, and the figures or results it feeds. The case files and the CSV are committed;
this script documents how they were generated and checks that they are unchanged
(``--check``).
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GAMMA0 = 0.8
H_INF = 1e-4

# Surface Peclet numbers of the maximum-excursion sweep (theta = 20 deg), per beta.
XF_PE = [1, 2, 3, 5, 10, 20, 30, 50, 100, 150, 250, 350, 500, 750, 1000]
XF_PE_HIGH = [1500, 2250, 3200, 4500, 6800, 10000]
XF_SWEEP = {
    0.05: XF_PE,
    0.1: XF_PE + [1500, 2250],
    0.15: XF_PE + XF_PE_HIGH,
    0.2: XF_PE + XF_PE_HIGH,
    0.3: XF_PE + XF_PE_HIGH,
    0.4: XF_PE + XF_PE_HIGH,
    0.5: XF_PE + [2250, 3200, 4500, 6800, 10000],
}
# Stress-cancellation sweep (theta = 20 deg).
CHI_BETA = [0.05, 0.1, 0.125, 0.15, 0.175, 0.2, 0.25, 0.5]
# Stop time carried by each run script.
T_END = {"run_t20.sh": 20, "run_t100.sh": 100, "run_t250.sh": 250, "run_t500.sh": 500,
         "run_t1000.sh": 1000}
CHI_PE = [10, 25, 50, 100, 150, 200, 250, 300, 350, 400, 500, 600, 700, 800, 900, 1000]


def fmt(value: float | str) -> str:
    if value == "inf":
        return "inf"
    return str(int(value)) if float(value).is_integer() else f"{value:g}"


def run_id(beta: float, pe: float | str, theta: float, gamma0: float = GAMMA0,
           h_inf: float = H_INF) -> str:
    rid = f"b{fmt(beta)}-pe{fmt(pe)}-th{fmt(theta)}"
    if gamma0 != GAMMA0:
        rid += f"-g{fmt(gamma0)}"
    return rid if h_inf == H_INF else f"{rid}-hp{fmt(h_inf)}"


def case(beta: float, pe: float | str, theta: float, gamma0: float = GAMMA0,
         h_inf: float = H_INF) -> dict:
    return {
        "schema": "pyoomph-case-v1",
        "case_id": run_id(beta, pe, theta, gamma0, h_inf),
        "geometry": {"kind": "planar", "coordinates": ["x", "y"], "frame": "laboratory"},
        "nondimensionalization": {
            "length": "drop contact radius L",
            "time": "visco-capillary time L mu / sigma_0",
            "pressure": "sigma_0 / L",
            "surface_concentration": "reference coverage Gamma_ref",
            "surface_tension": "clean surface tension sigma_0",
        },
        "physics": {
            "problem": "sessile-drop-coalescence-insoluble-surfactant",
            "beta": beta,
            "Pe": pe if pe == "inf" else float(pe),
            "Gamma0": gamma0,
            "theta_deg": float(theta),
            "precursor_thickness": h_inf,
        },
    }


def campaign() -> dict[str, dict]:
    """Run id -> {case, script, uses}; a run serving several figures is listed once."""
    runs: dict[str, dict] = {}

    def add(beta, pe, theta, script, use, gamma0=GAMMA0, h_inf=H_INF):
        rid = run_id(beta, pe, theta, gamma0, h_inf)
        entry = runs.setdefault(rid, {"case": case(beta, pe, theta, gamma0, h_inf), "script": script,
                                      "uses": []})
        # A run needed by several figures runs once, to the latest stop time any of them needs.
        if T_END[script] > T_END[entry["script"]]:
            entry["script"] = script
        if use not in entry["uses"]:
            entry["uses"].append(use)

    for beta in (0.8, 0.5):
        for pe in (1, 10):
            add(beta, pe, 10, "run_t1000.sh", "fig-lowPe")
            add(beta, pe, 20, "run_t250.sh", "fig-lowPe")
    for beta, pes in XF_SWEEP.items():
        for pe in pes:
            add(beta, pe, 20, "run_t100.sh", "fig-xfVSPe")
    for beta in CHI_BETA:
        for pe in CHI_PE:
            add(beta, pe, 20, "run_t100.sh", "fig_chi_analysis")
    add(0.1, 1, 20, "run_t100.sh", "fig-earlyTime")
    add(0.1, 1, 20, "run_t100.sh", "fig-earlyTimeCollapse")
    add(0.1, 1, 20, "run_t100.sh", "fig-tbl")
    add(0.1, 1, 10, "run_t20.sh", "fig-earlyTimeCollapse")
    for beta in (0.1, 0.5):
        add(beta, 1000, 20, "run_t100.sh", "fig-Pe1000_snapshots")
        add(beta, 1000, 20, "run_t100.sh", "fig-Pe1000")
        add(beta, 1000, 20, "run_t100.sh", "fig-vorticity")
    add(0.1, 1e6, 20, "run_t100.sh", "fig-shock")
    # The travelling-wave figure is regenerated at h_inf = 1e-3, the precursor thickness of
    # its archived t = 0 profile; a check run at 1e-4 is listed beside it.
    add(0.5, "inf", 20, "run_t500.sh", "fig-travelling", h_inf=1e-3)
    add(0.5, "inf", 20, "run_t500.sh", "travelling-h_inf-check")
    for theta in (10, 20):
        add(0.0, 1, theta, "run_t20.sh", "clean-limit", gamma0=0.0)
    return runs


def render(runs: dict[str, dict]) -> tuple[dict[str, str], str]:
    files = {rid: json.dumps(entry["case"], indent=2) + "\n" for rid, entry in runs.items()}
    table = io.StringIO()
    writer = csv.writer(table, lineterminator="\n")
    writer.writerow(["run_id", "beta", "Pe", "Gamma0", "theta_deg", "precursor_thickness", "script",
                     "uses"])
    for rid, entry in sorted(runs.items()):
        ph = entry["case"]["physics"]
        writer.writerow([rid, ph["beta"], ph["Pe"], ph["Gamma0"], ph["theta_deg"],
                         ph["precursor_thickness"], entry["script"], ";".join(entry["uses"])])
    return files, table.getvalue()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail if the committed files differ")
    args = parser.parse_args()
    files, table = render(campaign())
    cases = HERE / "cases"
    stale = sorted(p.stem for p in cases.glob("*.json") if p.stem not in files)
    if args.check:
        differ = [rid for rid, text in files.items()
                  if not (cases / f"{rid}.json").is_file() or (cases / f"{rid}.json").read_text() != text]
        if (HERE / "campaign.csv").read_text() != table:
            differ.append("campaign.csv")
        if differ or stale:
            print("out of date: " + ", ".join(differ + stale), file=sys.stderr)
            return 1
        print(f"campaign up to date: {len(files)} runs")
        return 0
    cases.mkdir(exist_ok=True)
    for rid in stale:
        (cases / f"{rid}.json").unlink()
    for rid, text in files.items():
        (cases / f"{rid}.json").write_text(text)
    (HERE / "campaign.csv").write_text(table)
    print(f"wrote {len(files)} case files and campaign.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
