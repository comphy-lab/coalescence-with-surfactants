"""Run acceptance: ``checked_manifest`` compares the runner's parsed options with the run script."""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from coalescence_surfactants.runs import checked_manifest, script_options

SCRIPT = """#!/usr/bin/env bash
python "$root/simulationCases/run_coalescence.py" "$case" --out "$1" \\
    --t-end 100 --outstep 0.1 --Lx 6 --N 5000 --max-refinement-level 6
"""


class CheckedManifestTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.case = self.tmp / "case.json"
        self.case.write_text(json.dumps({"case_id": "c"}), encoding="utf-8")
        self.script = self.tmp / "run_t100.sh"
        self.script.write_text(SCRIPT, encoding="utf-8")
        self.run = self.tmp / "run"
        self.run.mkdir()
        (self.run / "progress.jsonl").write_text(
            json.dumps({"event": "end", "status": "reached_stop", "final_time": 100.0}) + "\n",
            encoding="utf-8")

    def write(self, **changes) -> None:
        options = {"--t-end": 100.0, "--outstep": 0.1, "--Lx": 6.0, "--N": 5000,
                   "--max-refinement-level": 6, "--restart-from": None}
        manifest = {"schema": "pyoomph-runner-manifest-v1", "case_id": "c",
                    "case_sha256": hashlib.sha256(self.case.read_bytes()).hexdigest(),
                    "component_commit": "abc", "pyoomph": {"commit": "p"}, "options": options}
        for key, value in changes.items():
            if key.startswith("--"):
                options[key] = value
            else:
                manifest[key] = value
        (self.run / "run-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    def problems(self) -> str:
        try:
            checked_manifest(self.run, self.case, self.script, "p")
        except ValueError as exc:
            return str(exc)
        return ""

    def test_script_options_exclude_out(self) -> None:
        self.assertEqual(script_options(self.script)["--N"], "5000")
        self.assertNotIn("--out", script_options(self.script))

    def test_matching_run_is_accepted(self) -> None:
        self.write()
        self.assertEqual(self.problems(), "")

    def test_parsed_value_differing_from_script_is_refused(self) -> None:
        self.write(**{"--max-refinement-level": 0})
        self.assertIn("--max-refinement-level", self.problems())

    def test_restart_is_refused_from_options_or_metadata(self) -> None:
        self.write(**{"--restart-from": "state.dump"})
        self.assertIn("restart", self.problems())
        self.write(restart_from={"path": "state.dump"})
        self.assertIn("restart", self.problems())

    def test_missing_parsed_options_are_refused(self) -> None:
        self.write(options=None)
        self.assertIn("no parsed options", self.problems())


if __name__ == "__main__":
    unittest.main()
