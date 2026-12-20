"""Checks applied to a run folder before its output feeds a table or figure.

A run folder is accepted only if its ``run-manifest.json`` is a runner manifest for the
expected case, was produced from a committed (not dirty, not unknown) component and
records the pyoomph commit, and its ``progress.jsonl`` reports that the declared stop
was reached. Given the run script that should have produced it, the run must also carry
exactly that script's numerical options, be a fresh run (no restart) and have reached
the script's stop time; given the pinned pyoomph commit, it must have used it. This
module needs no pyoomph.
"""

from __future__ import annotations

import hashlib
import json
import re
import tomllib
from pathlib import Path

RUNNER_SCHEMA = "pyoomph-runner-manifest-v1"


OPTION = re.compile(r"(--[A-Za-z][A-Za-z-]*)[ =]([^\s\\]+)")


def script_options(script: Path) -> dict[str, str]:
    """The ``--option value`` pairs a ``run_*.sh`` script passes to the runner, minus ``--out``."""
    options = dict(OPTION.findall(Path(script).read_text(encoding="utf-8")))
    options.pop("--out", None)
    return options


def pinned_pyoomph_commit(root: Path) -> str:
    """The pyoomph revision pinned in ``<root>/pyproject.toml``."""
    with (Path(root) / "pyproject.toml").open("rb") as stream:
        return tomllib.load(stream)["tool"]["uv"]["sources"]["pyoomph"]["rev"]


def _same(a: str, b: str) -> bool:
    try:
        return float(a) == float(b)
    except ValueError:
        return a == b


def _option_problems(manifest: dict, expected: dict[str, str]) -> list[str]:
    """Compare the runner's recorded parsed options (not raw argv) with the script's."""
    given = manifest.get("options")
    if not isinstance(given, dict):
        return ["the manifest records no parsed options"]
    problems = [f"{name} is {given.get(name)!r}, not {value!r}"
                for name, value in expected.items()
                if name not in given or not _same(str(given[name]), value)]
    if given.get("--restart-from") is not None or manifest.get("restart_from") is not None:
        problems.append("the run is a restart, not a fresh run")
    return problems


def checked_manifest(run: Path, case_file: Path, script: Path | None = None,
                     pyoomph_commit: str | None = None) -> dict:
    """Return the run manifest of ``run`` after the acceptance checks; raise ``ValueError``.

    ``case_file`` is the committed case the run must have used: its ``case_id`` and its
    SHA-256 must equal those recorded in the manifest. ``script`` is the run script whose
    options the run must carry; ``pyoomph_commit`` the pyoomph revision it must record.
    """
    case_file = Path(case_file)
    case_id = json.loads(case_file.read_text(encoding="utf-8"))["case_id"]
    case_sha256 = hashlib.sha256(case_file.read_bytes()).hexdigest()
    run = Path(run)
    path = run / "run-manifest.json"
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"{run}: unreadable run manifest: {exc}") from exc
    problems = []
    if manifest.get("schema") != RUNNER_SCHEMA:
        problems.append(f"schema is not {RUNNER_SCHEMA}")
    if manifest.get("case_id") != case_id:
        problems.append(f"case_id {manifest.get('case_id')!r} is not {case_id!r}")
    if manifest.get("case_sha256") != case_sha256:
        problems.append(f"case file differs from {case_file.name} (case_sha256)")
    commit = str(manifest.get("component_commit", "unknown"))
    if commit == "unknown" or commit.endswith("-dirty"):
        problems.append(f"component commit {commit!r} is not a clean commit")
    recorded = (manifest.get("pyoomph") or {}).get("commit")
    if not recorded:
        problems.append("no pyoomph commit recorded")
    elif pyoomph_commit is not None and recorded != pyoomph_commit:
        problems.append(f"pyoomph commit {recorded} is not the pinned {pyoomph_commit}")
    end = _end_event(run / "progress.jsonl")
    if end.get("status") != "reached_stop":
        problems.append("progress.jsonl does not report the declared stop")
    if script is not None:
        expected = script_options(script)
        problems.extend(_option_problems(manifest, expected))
        t_end = float(expected.get("--t-end", "nan"))
        if not float(end.get("final_time", float("nan"))) >= t_end * (1 - 1e-9):
            problems.append(f"final time {end.get('final_time')} is before {t_end:g}")
    if problems:
        raise ValueError(f"{run}: " + "; ".join(problems))
    return manifest


def _end_event(progress: Path) -> dict:
    """The last ``end`` event of ``progress.jsonl``; empty when there is none."""
    try:
        lines = progress.read_text(encoding="utf-8").splitlines()
    except OSError:
        return {}
    for line in reversed(lines):
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict) and event.get("event") == "end":
            return event
    return {}
