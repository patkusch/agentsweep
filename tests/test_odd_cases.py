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

    def test_one_damaged_record_does_not_stop_the_rest(self):
        self.old_file(".claude/debug/a.txt")
        self.run_cli("clean", "--yes")
        bad = self.home / core.TRASH / "20200101-000000"
        bad.mkdir()
        (bad / "manifest.json").write_text("{ half")
        code, out, _ = self.run_cli("trash")
        self.assertEqual(code, 0)
        self.assertIn("1 item(s)", out)
        self.assertIn("20200101-000000   its record is damaged", out)
        code, _, err = self.run_cli("restore", "20200101-000000")
        self.assertEqual(code, 2)
        self.assertIn("damaged", err)
        self.assertEqual(self.run_cli("empty-trash", "--older-than", "0", "--yes")[0], 0)
        self.assertTrue(bad.exists(), "what is in it is unknown, so it is left alone")
        self.assertEqual([r["stamp"] for r in core.list_trash(self.home)], ["20200101-000000"])

    @unittest.skipIf(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0), "needs folder permissions")
    def test_an_item_that_will_not_move_does_not_stop_the_rest(self):
        stuck = self.old_file(".claude/debug/a.txt")
        free = self.old_file(".claude/cache/b.txt")
        os.chmod(stuck.parent, 0o500)
        self.addCleanup(os.chmod, stuck.parent, 0o700)
        code, out, err = self.run_cli("clean", "--yes")
        self.assertEqual(code, 1)
        self.assertIn("Moved 1 item(s)", out)
        self.assertIn("agentsweep restore", out)
        self.assertIn("could not move .claude/debug/a.txt", err)
        self.assertTrue(stuck.exists())
        self.assertFalse(free.exists())

    def test_a_restore_names_what_is_no_longer_in_the_trash(self):
        self.old_file(".claude/debug/a.txt")
        self.old_file(".claude/cache/b.txt")
        self.run_cli("clean", "--yes")
        stamp = core.list_trash(self.home)[0]["stamp"]
        (self.home / core.TRASH / stamp / ".claude/debug/a.txt").unlink()
        code, out, _ = self.run_cli("restore", stamp)
        self.assertEqual(code, 1)
        self.assertIn("Put back 1 item(s)", out)
        self.assertIn("no longer in the trash: .claude/debug/a.txt", out)

    def test_a_home_folder_with_brackets_in_its_name(self):
        home = self.home / "pat [work]"
        self.old_file(".claude/debug/a.txt", home)
        self.assertEqual([i["rel"] for i in core.scan(home)], [".claude/debug/a.txt"])
