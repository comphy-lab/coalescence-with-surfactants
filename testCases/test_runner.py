"""Runner contracts that need no solver run: refusal paths, the manifest and run scripts.

The runner refuses an invalid case, and an output folder that already holds anything,
for a fresh run and a restart alike, before it creates anything. It writes its manifest
before any other output and never replaces it. Every ``run_*.sh`` must parse against the
options of the runner it calls.
"""

from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "simulationCases" / "run_coalescence.py"
CASE = ROOT / "simulationCases" / "coalescence.json"
SCRIPT_FOLDERS = ("simulationCases", "validationCases", "verificationCases", "modelComparisonCases",
                  "papers")


def load(path: Path) -> types.ModuleType:
    spec = importlib.util.spec_from_file_location(f"runner_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def runner_calls(script: Path) -> list[tuple[str, list[str]]]:
    """Each ``run_*.py`` invocation in a shell script: the runner's file name and its arguments."""
    text = re.sub(r"\\\n", " ", script.read_text(encoding="utf-8"))
    calls = []
    for line in text.splitlines():
        tokens = shlex.split(line, comments=True)
        for index, token in enumerate(tokens):
            if re.fullmatch(r"run_[A-Za-z0-9_-]+\.py", Path(token).name):
                arguments = [item for item in tokens[index + 1:] if item not in {"$@", "${@}"}]
                calls.append((Path(token).name, arguments))
                break
    return calls


def resolve_runner(script: Path, name: str) -> Path:
    """The runner a script calls: beside the script, then in simulationCases/, then unique elsewhere."""
    for candidate in (script.parent / name, ROOT / "simulationCases" / name):
        if candidate.is_file():
            return candidate
    matches = [path for folder in SCRIPT_FOLDERS for path in (ROOT / folder).rglob(name)]
    if len(matches) != 1:
        raise AssertionError(f"{script.name}: cannot identify runner {name}: {matches}")
    return matches[0]


class RefusalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.runner = load(RUNNER)

    def refused(self, *argv: str) -> str:
        with self.assertRaises(SystemExit) as stop:
            self.runner.main(list(argv))
        return str(stop.exception)

    def parent_run(self, folder: Path, case: Path = CASE, **options) -> Path:
        """A finished run folder of ``case`` with one state file; ``options`` override the defaults."""
        folder.mkdir(parents=True)
        recorded = self.runner.recorded_options(self.runner.build_parser().parse_args([str(case), "--out", "x"]))
        recorded.update({f"--{k.replace('_', '-')}": v for k, v in options.items()})
        (folder / "run-manifest.json").write_text(
            json.dumps({"case_sha256": sha256(case), "options": recorded}), encoding="utf-8")
        state = folder / "state_0001.dump"
        state.write_bytes(b"state")
        return state

    def test_exit_status_is_zero_only_at_the_declared_stop(self) -> None:
        self.assertEqual(self.runner.exit_status({"status": "reached_stop"}), 0)
        for status in ("wall_limit", "step_limit", "newton_failure", "running", None):
            self.assertEqual(self.runner.exit_status({"status": status}), 1, status)

    def test_invalid_case_is_refused_before_any_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad, out = Path(tmp) / "bad.json", Path(tmp) / "out"
            bad.write_text(json.dumps({"schema": "other"}), encoding="utf-8")
            self.assertIn("invalid case", self.refused(str(bad), "--out", str(out)))
            self.assertFalse(out.exists())

    def test_invalid_option_is_refused_before_any_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            self.assertIn("--t-end", self.refused(str(CASE), "--out", str(out), "--t-end", "-1"))
            self.assertFalse(out.exists())

    def test_fresh_run_into_an_existing_run_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "run-manifest.json").write_text("{}", encoding="utf-8")
            self.assertIn("own new output folder", self.refused(str(CASE), "--out", str(out)))
            self.assertEqual(sorted(p.name for p in out.iterdir()), ["run-manifest.json"])

    def test_restart_into_an_existing_run_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state = self.parent_run(Path(tmp) / "parent")
            out = Path(tmp) / "continuation"
            out.mkdir()
            (out / "progress.jsonl").write_text("", encoding="utf-8")
            message = self.refused(str(CASE), "--out", str(out), "--restart-from", str(state))
            self.assertIn("own new output folder", message)
            self.assertEqual(sorted(p.name for p in out.iterdir()), ["progress.jsonl"])

    def test_restart_state_must_exist_and_belong_to_this_case(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "continuation"
            missing = Path(tmp) / "missing.dump"
            self.assertIn("does not exist", self.refused(str(CASE), "--out", str(out), "--restart-from", str(missing)))
            orphan = Path(tmp) / "orphan" / "state.dump"
            orphan.parent.mkdir()
            orphan.write_bytes(b"state")
            self.assertIn("cannot be checked", self.refused(str(CASE), "--out", str(out), "--restart-from", str(orphan)))
            other = Path(tmp) / "other.json"
            other.write_text(json.dumps({"case_id": "other"}), encoding="utf-8")
            foreign = self.parent_run(Path(tmp) / "foreign", case=other)
            self.assertIn("another case", self.refused(str(CASE), "--out", str(out), "--restart-from", str(foreign)))
            state = self.parent_run(Path(tmp) / "parent")
            nested = state.parent / "continuation"
            self.assertIn("not inside its parent", self.refused(str(CASE), "--out", str(nested), "--restart-from", str(state)))
            self.assertFalse(out.exists() or nested.exists())

    def test_restart_stop_time_is_checked_before_any_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(self.runner, "state_time", return_value=100.0):
            state = self.parent_run(Path(tmp) / "parent")
            out = Path(tmp) / "continuation"
            message = self.refused(str(CASE), "--out", str(out), "--restart-from", str(state),
                                   "--t-end", "50")
            self.assertIn("not after the restart state's time", message)
            self.assertFalse(out.exists())

    def test_restart_on_another_base_mesh_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(self.runner, "state_time", return_value=1.0):
            state = self.parent_run(Path(tmp) / "parent", N=2500)
            out = Path(tmp) / "continuation"
            message = self.refused(str(CASE), "--out", str(out), "--restart-from", str(state), "--check")
            self.assertIn("--N", message)
            self.assertFalse(out.exists())
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(self.runner.main([str(CASE), "--out", str(out), "--restart-from", str(state),
                                                   "--N", "2500", "--check"]), 0)

    def test_truncated_non_finite_or_newer_state_is_refused(self) -> None:
        try:
            from pyoomph.output.states import DumpFile
        except ImportError:
            self.skipTest("pyoomph not importable")
        with tempfile.TemporaryDirectory() as tmp:
            for name, time, footer, version in (("truncated", 10.0, False, "0.1.6"),
                                                ("nan", float("nan"), True, "0.1.6"),
                                                ("newer", 10.0, True, "0.1.7")):
                state = self.parent_run(Path(tmp) / name)
                dump = DumpFile(str(state), True)
                for text in ("pyoomph_dump", version, "global"):
                    dump.string_data(lambda text=text: text, lambda v: v)
                dump.float_data(lambda time=time: time, lambda v: v)
                if footer:
                    dump.write_footer("EOF_pyoomph")
                dump.close()
                out = Path(tmp) / f"{name}-continuation"
                message = self.refused(str(CASE), "--out", str(out), "--restart-from", str(state),
                                       "--t-end", "20", "--check")
                self.assertIn("not a readable pyoomph state", message)
                self.assertFalse(out.exists())

    def test_state_format_constants_match_installed_pyoomph(self) -> None:
        try:
            from pyoomph.generic.problem import Problem
        except ImportError:
            self.skipTest("pyoomph not importable")
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict("os.environ", {"TMPDIR": tmp}):
            reader = Problem()
        self.assertEqual((reader._dump_header, reader._dump_version),
                         (self.runner.STATE_HEADER, self.runner.STATE_FORMAT_MAX))

    def test_state_time_reads_without_writing_or_spawning(self) -> None:
        try:
            from pyoomph.output.states import DumpFile
        except ImportError:
            self.skipTest("pyoomph not importable")
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "state.dump"
            dump = DumpFile(str(state), True)
            for text in ("pyoomph_dump", "0.1.6", "global"):
                dump.string_data(lambda text=text: text, lambda v: v)
            dump.float_data(lambda: 3.5, lambda v: v)
            dump.write_footer("EOF_pyoomph")
            dump.close()
            events = []

            def hook(event, args):
                if event in ("subprocess.Popen", "os.system", "os.posix_spawn") or (
                        event == "open" and len(args) > 1 and isinstance(args[1], str)
                        and any(c in args[1] for c in "wax+")):
                    events.append((event, args[0]))

            sys.addaudithook(hook)
            before = len(events)
            self.assertEqual(self.runner.state_time(state), 3.5)
            self.assertEqual(events[before:], [])

    def test_abbreviated_options_are_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                self.runner.main([str(CASE), "--out", str(Path(tmp) / "out"),
                                  "--max-refinement-leve", "0", "--check"])

    def test_check_creates_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            with contextlib.redirect_stdout(io.StringIO()) as printed:
                self.assertEqual(self.runner.main([str(CASE), "--out", str(out), "--check"]), 0)
            self.assertEqual(json.loads(printed.getvalue())["check"], "passed")
            self.assertFalse(out.exists())

    def test_manifest_is_written_first_and_never_replaced(self) -> None:
        stand_in = types.ModuleType("pyoomph")
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.dict(sys.modules, {"pyoomph": stand_in}), \
                mock.patch.object(self.runner, "solve", side_effect=RuntimeError("solver stopped")):
            out = Path(tmp) / "out"
            with self.assertRaises(RuntimeError):
                self.runner.main([str(CASE), "--out", str(out)])
            self.assertEqual(sorted(p.name for p in out.iterdir()), ["progress.jsonl", "run-manifest.json"])
            manifest = json.loads((out / "run-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["case_sha256"], sha256(CASE))
            self.assertEqual(manifest["case_id"], json.loads(CASE.read_text(encoding="utf-8"))["case_id"])
            self.assertEqual(manifest["case_fields_used"], self.runner.CASE_FIELDS_USED)
            self.assertIn(str(CASE), manifest["argv"])
            self.assertEqual(manifest["options"]["--t-end"], 100.0)
            self.assertEqual(set(manifest["pyoomph"]), {"version", "url", "commit"})
            self.assertTrue(manifest["component_commit"])
            before = (out / "run-manifest.json").read_bytes()
            self.assertIn("own new output folder", self.refused(str(CASE), "--out", str(out)))
            self.assertEqual((out / "run-manifest.json").read_bytes(), before)


class RunScriptTests(unittest.TestCase):
    def test_every_run_script_parses_against_its_runner(self) -> None:
        scripts = sorted(path for folder in SCRIPT_FOLDERS for path in (ROOT / folder).rglob("run_*.sh"))
        if not scripts:
            self.skipTest("no run_*.sh scripts yet")
        for script in scripts:
            with self.subTest(script=str(script.relative_to(ROOT))):
                if shutil.which("bash"):
                    syntax = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True)
                    self.assertEqual(syntax.returncode, 0, syntax.stderr)
                calls = runner_calls(script)
                self.assertTrue(calls, "the script never calls a run_*.py runner")
                for name, arguments in calls:
                    runner = load(resolve_runner(script, name))
                    try:
                        args = runner.build_parser().parse_args(arguments)
                    except SystemExit:
                        self.fail(f"{script.name}: {name} rejects {arguments}")
                    case = str(args.case).replace("${here}", str(script.parent)).replace("$here", str(script.parent))
                    case = case.replace("${root}", str(ROOT)).replace("$root", str(ROOT))
                    if "$" not in case:
                        self.assertTrue(Path(case).is_file(), f"{script.name}: case {case} is missing")


if __name__ == "__main__":
    unittest.main()
