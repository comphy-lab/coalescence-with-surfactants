"""coalescence: run the sessile-drop coalescence solver for one case file into one new folder.

The case file supplies the physics; the options supply every numerical parameter and the
stop criterion, and the run manifest records both. The default case is
``simulationCases/coalescence.json``.

    python simulationCases/run_coalescence.py simulationCases/coalescence.json --out <folder> [options]

Before it creates anything, the runner refuses an invalid case or option and an output
folder that already holds anything, for a fresh run and a restart alike. A restart
(``--restart-from``) continues a state of the same case into its own new folder; the run
list joins it to its parent with ``continues``. ``run-manifest.json`` is written before any
other output and is never replaced. ``--check`` stops after these checks.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from coalescence_surfactants.cases import peclet, validate_case  # noqa: E402
from coalescence_surfactants.provenance import (  # noqa: E402
    MANIFEST, component_commit, create_run_manifest, pyoomph_revision)

RUNNER_SCHEMA = "pyoomph-runner-manifest-v1"
# Every case field this runner reads. Numerical parameters and the stop criterion come
# from the options, which the manifest records as argv and as parsed values (``options``).
CASE_FIELDS_USED = ["schema", "case_id", "geometry.kind", "physics.problem", "physics.beta",
                    "physics.Pe", "physics.Gamma0", "physics.theta_deg",
                    "physics.precursor_thickness"]
UNITS = "nondimensional, with the scales declared in the case's nondimensionalization"
SOLVER_LOG = "solver-stdout.log"
STOP_STATUSES = ("reached_stop",)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def exit_status(summary: dict) -> int:
    """0 only for a run that reached its declared stop; any other ending is a non-zero exit."""
    return 0 if summary.get("status") in STOP_STATUSES else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    parser.add_argument("case", type=Path, help="pyoomph-case-v1 case file")
    parser.add_argument("--out", type=Path, required=True,
                        help="new or empty output folder; never one that already holds a run")
    parser.add_argument("--restart-from", type=Path, default=None,
                        help="state written by an earlier run of the same case; continues into --out")
    parser.add_argument("--t-end", type=float, default=100.0, help="stop time")
    parser.add_argument("--outstep", type=float, default=0.1, help="output interval")
    parser.add_argument("--startstep", type=float, default=0.01, help="first time step")
    parser.add_argument("--maxstep", type=float, default=50.0, help="largest time step")
    parser.add_argument("--temporal-error", type=float, default=1.0,
                        help="temporal error tolerance of the adaptive BDF2 stepper")
    parser.add_argument("--Lx", type=float, default=6.0, help="domain length, [-Lx/2, Lx/2]")
    parser.add_argument("--N", type=int, default=5000, help="number of initial line elements")
    parser.add_argument("--max-refinement-level", type=int, default=6,
                        help="maximum refinement level of the spatial adaptivity")
    parser.add_argument("--vtu", action="store_true", help="also write VTU mesh output")
    parser.add_argument("--check", action="store_true",
                        help="validate the case, options and output folder, then exit without output")
    return parser


def option_problems(args: argparse.Namespace) -> list[str]:
    """Every invalid option; empty when all are valid."""
    problems = []
    if not math.isfinite(args.t_end) or args.t_end <= 0:
        problems.append("--t-end must be finite and positive")
    for name in ("outstep", "startstep", "maxstep", "temporal_error", "Lx"):
        value = getattr(args, name)
        if not math.isfinite(value) or value <= 0:
            problems.append(f"--{name.replace('_', '-')} must be finite and positive")
    if args.N < 1:
        problems.append("--N must be at least 1")
    if args.max_refinement_level < 0:
        problems.append("--max-refinement-level must be at least 0")
    return problems


def recorded_options(args: argparse.Namespace) -> dict:
    """The parsed values of every option, keyed by option name, as the run used them."""
    skip = {"case", "out", "check"}
    return {f"--{name.replace('_', '-')}": (str(value) if isinstance(value, Path) else value)
            for name, value in vars(args).items() if name not in skip}


def output_problems(out: Path) -> list[str]:
    """A run, fresh or restart, needs a new folder or an empty one."""
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        return [f"{out} already holds a run or other files; every run, including a restart, "
                "needs its own new output folder"]
    return []


def parent_run(state: Path) -> Path | None:
    """The nearest folder holding a run manifest, from the state's folder up two levels."""
    folder = state.resolve().parent
    for candidate in (folder, *list(folder.parents)[:2]):
        if (candidate / MANIFEST).is_file():
            return candidate
    return None


# Header and newest state-file format the pinned pyoomph reads (Problem._dump_header and
# Problem._dump_version). Constructing a Problem to read them would run pyoomph's compiler
# probe, which writes files, so they are constants here; testCases/test_runner.py checks
# them against the installed pyoomph.
STATE_HEADER = "pyoomph_dump"
STATE_FORMAT_MAX = "0.1.6"


def state_time(state: Path) -> float:
    """The simulation time stored in a pyoomph state file, read from its header only."""
    try:
        from pyoomph.output.states import DumpFile
    except ImportError as exc:
        raise SystemExit("refused: reading the restart state's time needs pyoomph; use the pinned "
                         "environment (pyproject.toml, uv.lock)") from exc
    supported_header, supported_version = STATE_HEADER, STATE_FORMAT_MAX
    dump = DumpFile(str(state), False)
    try:
        # pyoomph's load_state refuses a file without this footer (a truncated write).
        if not dump.check_footer("EOF_pyoomph"):
            raise ValueError("no EOF_pyoomph footer; the file is truncated or not a state")
        # Header order as in pyoomph's Problem._define_state_header: header, version,
        # sharding (from format 0.1.1), then the current time.
        header = dump.string_data(lambda: "", lambda s: s)
        if header != supported_header:
            raise ValueError(f"header {header!r} is not {supported_header!r}")
        dump.version = dump.string_data(lambda: "", lambda s: s)
        # The same test as the loader's assert_leq on the version string.
        if not dump.version <= supported_version:
            raise ValueError(f"format {dump.version!r} is newer than {supported_version!r}, "
                             "the newest the installed pyoomph reads")
        if dump.version_at_least(0, 1, 1):
            sharding = dump.string_data(lambda: "", lambda s: s)
            if sharding != "global":
                raise ValueError(f"sharding {sharding!r} cannot be read")
        time = float(dump.float_data(lambda: 0.0, lambda t: t))
        if not math.isfinite(time):
            raise ValueError(f"stored time {time} is not finite")
        return time
    except Exception as exc:
        raise SystemExit(f"refused: restart state {state} is not a readable pyoomph state: {exc}") from exc
    finally:
        dump.close()


MESH_OPTIONS = ("--Lx", "--N", "--max-refinement-level")


def mesh_problems(parent_options: object, args: argparse.Namespace) -> list[str]:
    """Base-mesh options that differ from the parent run's: the state only loads onto its own mesh."""
    if not isinstance(parent_options, dict):
        return ["the parent run records no parsed options, so its mesh cannot be checked"]
    ours = recorded_options(args)
    return [f"{name} is {ours[name]!r} but the parent run used {parent_options.get(name)!r}"
            for name in MESH_OPTIONS if parent_options.get(name) != ours[name]]


def check_restart(state: Path, out: Path, case_sha256: str, args: argparse.Namespace) -> dict:
    """Refuse a state that is missing, unattributable, of another case, on another base mesh,
    unreadable, or at or after ``--t-end``."""
    t_end = args.t_end
    if not state.is_file():
        raise SystemExit(f"refused: restart state {state} does not exist")
    parent = parent_run(state)
    if parent is None:
        raise SystemExit(f"refused: restart state {state} cannot be checked: no {MANIFEST} in its run folder")
    record = json.loads((parent / MANIFEST).read_text(encoding="utf-8"))
    if record.get("case_sha256") != case_sha256:
        raise SystemExit(f"refused: restart state {state} belongs to another case (case_sha256 differs)")
    if out.resolve().is_relative_to(parent):
        raise SystemExit("refused: a restart writes to its own folder, not inside its parent run")
    problems = mesh_problems(record.get("options"), args)
    if problems:
        raise SystemExit("refused: restart on another base mesh: " + "; ".join(problems))
    time = state_time(state)
    if time >= t_end * (1 - 1e-9):
        raise SystemExit(f"refused: --t-end {t_end:g} is not after the restart state's time {time:g}")
    return {"path": str(state.resolve()), "sha256": sha256(state), "time": time,
            "parent_manifest": {"path": str(parent / MANIFEST), "sha256": sha256(parent / MANIFEST)}}


def solve(args: argparse.Namespace, case: dict, restart: dict | None) -> dict:
    """Build the coalescence problem from the case and options and run it into ``args.out``.

    pyoomph writes ``domain/domain_NNNNNN.txt`` (columns ``coordinate_x h p Gamma``, time in
    the header) and ``_states/`` at every output; the solver's own console output goes to
    ``solver-stdout.log``. Returns ``{"status": "reached_stop"}`` when ``--t-end`` is reached.
    """
    import os

    from coalescence_surfactants.problem import DropletCoalescence, Numerics, Physics, stderr_progress

    ph = case["physics"]
    physics = Physics(beta=float(ph["beta"]), Pe=peclet(ph["Pe"]), Gamma0=float(ph["Gamma0"]),
                      theta_deg=float(ph["theta_deg"]),
                      precursor_thickness=float(ph["precursor_thickness"]))
    numerics = Numerics(Lx=args.Lx, N=args.N, max_refinement_level=args.max_refinement_level,
                        vtu=args.vtu)
    log = (args.out / SOLVER_LOG).open("a", encoding="utf-8")
    sys.stdout.flush()
    saved_stdout = os.dup(1)
    os.dup2(log.fileno(), 1)
    try:
        with DropletCoalescence(physics, numerics, progress=stderr_progress) as problem:
            problem.set_output_directory(str(args.out))
            start_time = 0.0
            if restart is not None:
                problem.load_state(restart["path"])
                start_time = float(problem.get_current_time())
            problem.run(args.t_end, outstep=args.outstep, startstep=args.startstep,
                        maxstep=args.maxstep, temporal_error=args.temporal_error, spatial_adapt=1)
            final_time = float(problem.get_current_time())
    finally:
        sys.stdout.flush()
        os.dup2(saved_stdout, 1)
        os.close(saved_stdout)
        log.close()
    reached = final_time >= args.t_end * (1 - 1e-9) and final_time > start_time
    return {"status": "reached_stop" if reached else "stopped_early", "final_time": final_time}


def main(argv: list[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    args = build_parser().parse_args(raw)
    case_path = args.case.resolve()
    try:
        case = json.loads(case_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"refused: cannot read case {args.case}: {exc}") from exc
    validate_case(case)
    problems = option_problems(args) + output_problems(args.out)
    if problems:
        raise SystemExit("refused: " + "; ".join(problems))
    case_sha256 = sha256(case_path)
    restart = None
    if args.restart_from is not None:
        restart = check_restart(args.restart_from, args.out, case_sha256, args)
    if args.check:
        print(json.dumps({"check": "passed", "case_id": case["case_id"], "case_sha256": case_sha256}))
        return 0
    try:
        import pyoomph
    except ImportError as exc:
        raise SystemExit("refused: pyoomph is not importable; use the pinned environment "
                         "(pyproject.toml, uv.lock)") from exc

    args.out.mkdir(parents=True, exist_ok=True)
    commit = component_commit(ROOT)
    manifest = {
        "schema": RUNNER_SCHEMA,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "case_file": str(case_path),
        "case_sha256": case_sha256,
        "case_id": case["case_id"],
        "case_fields_used": CASE_FIELDS_USED,
        "units": UNITS,
        "argv": [str(Path(__file__).resolve()), *raw],
        "options": recorded_options(args),
        "runner": {"path": str(Path(__file__).resolve()), "sha256": sha256(Path(__file__).resolve())},
        "component_commit": commit,
        "pyoomph": pyoomph_revision(),
        "pyoomph_module": getattr(pyoomph, "__file__", None),
    }
    if restart is not None:
        manifest["restart_from"] = restart
    try:
        create_run_manifest(args.out, manifest)
    except FileExistsError as exc:
        raise SystemExit(f"refused: {args.out / MANIFEST} exists; a run manifest is never replaced") from exc
    with (args.out / "progress.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps({"event": "start", "case_id": case["case_id"], "component_commit": commit}) + "\n")
    summary = solve(args, case, restart)
    with (args.out / "progress.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps({"event": "end", **summary}) + "\n")
    return exit_status(summary)


if __name__ == "__main__":
    raise SystemExit(main())
