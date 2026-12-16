import io
import json
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from apk_delta import compare, main


class DeltaTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.old = Path(folder.name) / "old.apk"
        self.new = self.old.with_name("new.apk")
        for path, size in [(self.old, 2), (self.new, 12)]:
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("classes.dex", b"x" * size)

    def test_identical(self):
        self.assertEqual(compare(self.old, self.old)["changes"], [])

    def test_add_remove_and_overhead(self):
        with zipfile.ZipFile(self.new, "a") as archive:
            archive.writestr("assets/a", b"abc")
        for a, b, status in [(self.old, self.new, "added"), (self.new, self.old, "removed")]:
            result = compare(a, b)
            self.assertEqual(result["changes"][1]["status"], status)
            self.assertEqual(result["delta"], result["overhead_delta"] +
                             sum(row["delta"] for row in result["changes"]))

    def test_budget_and_json(self):
        for budget, code in [(9, 1), (10, 0)]:
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main([str(self.old), str(self.new), "--json",
                                       "--max-growth", str(budget)]), code)
            self.assertEqual(json.loads(out.getvalue())["delta"], 10)

    def test_compressed(self):
        with zipfile.ZipFile(self.new, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("classes.dex", b"a" * 5000)
        self.assertLess(compare(self.old, self.new)["changes"][0]["delta"], 100)

    def test_invalid(self):
        self.new.write_bytes(b"invalid")
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            main([str(self.old), str(self.new)])
        self.assertEqual(error.exception.code, 2)

    def test_duplicate(self):
        with self.assertWarns(UserWarning), zipfile.ZipFile(self.new, "a") as archive:
            archive.writestr("classes.dex", b"")
        with self.assertRaises(ValueError):
            compare(self.old, self.new)
