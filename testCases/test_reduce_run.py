"""Exclusive publication and retry-safe compression in postProcess/reduce_run.py."""

import gzip
import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("reduce_run", ROOT / "postProcess" / "reduce_run.py")
reduce_run = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(reduce_run)


class ReduceRunTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.run = Path(self.tmp.name)
        (self.run / "domain").mkdir()
        for i in range(3):
            (self.run / "domain" / f"domain_{i:06d}.txt").write_text(f"# @time={i}\n0 1 2 3\n")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_compression_replaces_each_file_with_a_verified_copy(self) -> None:
        self.assertEqual(reduce_run.compress(self.run), 3)
        files = sorted(p.name for p in (self.run / "domain").iterdir())
        self.assertEqual(files, [f"domain_{i:06d}.txt.gz" for i in range(3)])
        with gzip.open(self.run / "domain" / "domain_000001.txt.gz", "rt") as f:
            self.assertEqual(f.read(), "# @time=1\n0 1 2 3\n")

    def test_interrupted_compression_is_finished_without_rewriting(self) -> None:
        plain = self.run / "domain" / "domain_000000.txt"
        with gzip.open(plain.with_name(plain.name + ".gz"), "wb") as f:
            f.write(plain.read_bytes())
        self.assertEqual(reduce_run.compress(self.run), 3)
        self.assertFalse(plain.exists())

    def test_a_mismatched_existing_copy_keeps_the_original(self) -> None:
        plain = self.run / "domain" / "domain_000000.txt"
        with gzip.open(plain.with_name(plain.name + ".gz"), "wb") as f:
            f.write(b"other")
        with self.assertRaises(RuntimeError):
            reduce_run.compress(self.run)
        self.assertTrue(plain.exists())

    def test_publication_never_replaces(self) -> None:
        target = self.run / "series.csv"
        target.write_text("first\n")
        staged = reduce_run.staging(target)
        staged.write_text("second\n")
        with self.assertRaises(FileExistsError):
            reduce_run.publish(staged, target)
        self.assertEqual(target.read_text(), "first\n")
        self.assertFalse(staged.exists())


if __name__ == "__main__":
    unittest.main()
