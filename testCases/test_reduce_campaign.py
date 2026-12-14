"""The campaign reducer accepts only runs from one component and one pyoomph commit."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "reduce_campaign", ROOT / "papers" / "SurfactantCoalescence2027" / "reduce_campaign.py")
reduce_campaign = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(reduce_campaign)


def manifest(component: str, pyoomph: str = "p1") -> dict:
    return {"component_commit": component, "pyoomph": {"commit": pyoomph}}


class SingleRevisionTests(unittest.TestCase):
    def test_one_revision_is_recorded(self) -> None:
        revision = reduce_campaign.single_revision({"a": manifest("c1"), "b": manifest("c1")})
        self.assertEqual(revision, {"component_commit": "c1", "pyoomph_commit": "p1", "runs": 2})

    def test_mixed_component_or_pyoomph_commits_are_refused(self) -> None:
        for runs in ({"a": manifest("c1"), "b": manifest("c2")},
                     {"a": manifest("c1"), "b": manifest("c1", "p2")}):
            with self.assertRaises(SystemExit) as stop:
                reduce_campaign.single_revision(runs)
            self.assertIn("more than one revision", str(stop.exception))


class ExcludeTests(unittest.TestCase):
    def run_main(self, *argv: str) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(sys, "argv", ["reduce_campaign.py", tmp, *argv]), \
                contextlib.redirect_stderr(io.StringIO()) as err:
            return reduce_campaign.main(), err.getvalue()

    def test_a_run_feeding_a_figure_cannot_be_excluded(self) -> None:
        code, err = self.run_main("--exclude", "b0.5-peinf-th20-hp0.001=does not start")
        self.assertEqual(code, 1)
        self.assertIn("only check runs", err)

    def test_exclusion_needs_a_known_run_and_a_reason(self) -> None:
        for item in ("b0.5-peinf-th20", "no-such-run=reason"):
            code, err = self.run_main("--exclude", item)
            self.assertEqual(code, 1)
            self.assertIn("must be RUN_ID=REASON", err)

    def test_a_run_supplying_a_quoted_result_cannot_be_excluded(self) -> None:
        code, err = self.run_main("--exclude", "b0-pe1-th10-g0=no reason")
        self.assertEqual(code, 1)
        self.assertIn("only check runs", err)

    def test_a_check_run_supplying_a_profile_cannot_be_excluded(self) -> None:
        profiles = {"fig-check": [("b0.5-peinf-th20", (1.0,))]}
        with mock.patch.object(reduce_campaign, "PROFILES", profiles), \
                mock.patch.object(reduce_campaign, "accepted") as accepted:
            code, err = self.run_main("--exclude", "b0.5-peinf-th20=does not start")
        self.assertEqual(code, 1)
        self.assertIn("a profile", err)
        accepted.assert_not_called()

    def test_an_excluded_check_run_is_left_out_and_recorded(self) -> None:
        import json

        import numpy as np
        runs = {"b0.5-peinf-th20": {"run_id": "b0.5-peinf-th20", "beta": "0.5", "Pe": "inf",
                                    "script": "run_t500.sh", "uses": "travelling-h_inf-check"},
                "kept": {"run_id": "kept", "beta": "0", "Pe": "1", "script": "run_t20.sh",
                         "uses": "clean-limit"}}
        checked = []

        def accepted(root, rid, script):
            checked.append(rid)
            return root / rid, {"component_commit": "c1", "pyoomph": {"commit": "p1"}}

        series = np.array([[0.0, 0.1, 0.0, 0.0], [1.0, 0.2, 0.01, 0.0]])
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as out, \
                mock.patch.object(reduce_campaign, "campaign", return_value=runs), \
                mock.patch.object(reduce_campaign, "accepted", side_effect=accepted), \
                mock.patch.object(reduce_campaign, "series", return_value=series), \
                mock.patch.object(reduce_campaign, "PROFILES", {}), \
                contextlib.redirect_stderr(io.StringIO()):
            (Path(tmp) / "kept").mkdir()
            with mock.patch.object(sys, "argv", ["reduce_campaign.py", tmp, "--out", out,
                                                 "--exclude", "b0.5-peinf-th20=does not start"]):
                self.assertEqual(reduce_campaign.main(), 0)
            revision = json.loads((Path(out) / "revision.json").read_text(encoding="utf-8"))
        self.assertEqual(checked, ["kept"])
        self.assertEqual(revision["excluded"], {"b0.5-peinf-th20": "does not start"})
        self.assertEqual(revision["runs"], 1)

    KEPT = {"kept": {"run_id": "kept", "beta": "0", "Pe": "1", "script": "run_t20.sh",
                     "uses": "clean-limit"}}

    @staticmethod
    def _accepted(root, rid, script):
        return root / rid, {"component_commit": "c1", "pyoomph": {"commit": "p1"}}

    def _reduce(self, tmp: str, out: Path, *, series=None, profiles=None, snapshot=None):
        import numpy as np
        if series is None:
            series = {"return_value": np.array([[0.0, 0.1, 0.0, 0.0], [1.0, 0.2, 0.01, 0.0]])}
        patches = [mock.patch.object(reduce_campaign, "campaign", return_value=self.KEPT),
                   mock.patch.object(reduce_campaign, "accepted", side_effect=self._accepted),
                   mock.patch.object(reduce_campaign, "series", **series),
                   mock.patch.object(reduce_campaign, "PROFILES", profiles or {}),
                   mock.patch.object(sys, "argv", ["reduce_campaign.py", tmp, "--out", str(out)])]
        if snapshot is not None:
            patches.append(mock.patch.object(reduce_campaign, "snapshot", **snapshot))
        with contextlib.ExitStack() as stack, contextlib.redirect_stderr(io.StringIO()):
            for patch in patches:
                stack.enter_context(patch)
            (Path(tmp) / "kept").mkdir(exist_ok=True)
            return reduce_campaign.main()

    @staticmethod
    def _previous_export(parent: str) -> Path:
        out = Path(parent) / "rerun"
        out.mkdir()
        (out / "revision.json").write_text("{}\n")
        (out / "xf.csv").write_text("previous\n")
        return out

    def test_a_failure_before_any_write_leaves_the_previous_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as parent:
            out = self._previous_export(parent)
            with self.assertRaises(SystemExit):
                self._reduce(tmp, out, series={"side_effect": SystemExit("refused")})
            self.assertEqual((out / "xf.csv").read_text(), "previous\n")
            self.assertEqual(sorted(p.name for p in Path(parent).iterdir()), ["rerun"])

    def test_a_failure_after_staged_writes_leaves_the_previous_export(self) -> None:
        profiles = {"fig": [("kept", (1.0,), (-1.0, 1.0), ("x", "h"))]}
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as parent:
            out = self._previous_export(parent)
            with self.assertRaises(SystemExit):
                self._reduce(tmp, out, profiles=profiles,
                             snapshot={"side_effect": SystemExit("refused: no output")})
            self.assertEqual((out / "xf.csv").read_text(), "previous\n")
            self.assertEqual(sorted(p.name for p in Path(parent).iterdir()), ["rerun"])

    def test_a_failed_final_rename_restores_the_previous_export(self) -> None:
        real_rename = Path.rename

        def rename(self_path, target):
            if self_path.name.startswith(".rerun-staging-"):
                raise OSError("simulated failure")
            return real_rename(self_path, target)

        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as parent:
            out = self._previous_export(parent)
            with mock.patch.object(Path, "rename", rename), self.assertRaises(OSError):
                self._reduce(tmp, out)
            self.assertEqual((out / "xf.csv").read_text(), "previous\n")
            self.assertEqual(sorted(p.name for p in Path(parent).iterdir()), ["rerun"])

    def test_a_complete_reduction_replaces_the_previous_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as parent:
            out = self._previous_export(parent)
            (out / "stale.csv").write_text("stale\n")
            self.assertEqual(self._reduce(tmp, out), 0)
            self.assertFalse((out / "stale.csv").exists())
            self.assertNotEqual((out / "xf.csv").read_text(), "previous\n")
            self.assertEqual(sorted(p.name for p in Path(parent).iterdir()), ["rerun"])

    def test_a_folder_that_is_not_an_export_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as parent:
            out = Path(parent) / "data"
            (out / "published").mkdir(parents=True)
            (out / "published" / "keep.csv").write_text("archive\n")
            self.assertEqual(self._reduce(tmp, out), 1)
            self.assertEqual((out / "published" / "keep.csv").read_text(), "archive\n")
            self.assertEqual(sorted(p.name for p in Path(parent).iterdir()), ["data"])

    def test_without_exclusion_the_failed_check_run_is_required(self) -> None:
        runs = {"b0.5-peinf-th20": {"script": "run_t500.sh", "uses": "travelling-h_inf-check"}}
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(reduce_campaign, "campaign", return_value=runs), \
                mock.patch.object(sys, "argv", ["reduce_campaign.py", tmp]), \
                contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(reduce_campaign.main(), 1)
        self.assertIn("b0.5-peinf-th20", err.getvalue())


if __name__ == "__main__":
    unittest.main()
