"""Mistyped options, damaged records and files that will not move."""
import contextlib
import io
import json
import os
import tempfile
import time
import unittest
from pathlib import Path

from agentsweep import core
from agentsweep.cli import main


class OddCases(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "home"
        self.home.mkdir()

    def old_file(self, rel, home=None):
        path = (home or self.home) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x" * 100)
        os.utime(path, (time.time() - 40 * 86400,) * 2)
        return path

    def run_cli(self, *args, home=None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = main(["--home", str(home or self.home), *args])
            except SystemExit as e:
                code = e.code
        return code, out.getvalue(), err.getvalue()

    def test_a_negative_number_of_days_is_refused(self):
        self.old_file(".claude/debug/a.txt")
        self.run_cli("clean", "--yes")
        for args in (("empty-trash", "--older-than", "-1", "--yes"), ("clean", "--older-than", "-30")):
            code, _, err = self.run_cli(*args)
            self.assertEqual(code, 2, args)
            self.assertIn("0 or more", err)
        self.assertEqual(len(core.list_trash(self.home)), 1)

    def test_an_unknown_tool_is_named(self):
        self.old_file(".claude/debug/a.txt")
        code, out, err = self.run_cli("clean", "--tool", "cluade")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("No tool called cluade", err)
        self.assertIn("Claude Code", err)
