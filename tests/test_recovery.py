"""Whatever is moved to the trash can be put back, even when something goes wrong."""
import contextlib
import io
import os
import shutil
import unittest
from pathlib import Path
from unittest import mock

from agentsweep import core
from test_agentsweep import Base


class Recovery(Base):
    def picked(self, kind="cache"):
        return core.select(core.scan(self.home), {kind})


    def test_two_clean_ups_in_the_same_second_can_both_be_restored(self):
        first, _ = core.move_to_trash(self.picked("cache"), self.home, now=1_700_000_000)
        second, _ = core.move_to_trash(self.picked("history"), self.home, now=1_700_000_000)
        self.assertNotEqual(first, second)
        self.assertEqual(len(core.list_trash(self.home)), 2)
        for stamp in (first, second):
            self.assertEqual(core.restore(self.home, stamp)[1], [])
        self.assertTrue((Path(self.home) / ".claude/debug").exists())
        self.assertTrue((Path(self.home) / ".claude/projects/-p/a.jsonl").exists())


    def test_a_clean_up_that_stops_half_way_can_still_be_restored(self):
        items = core.select(core.scan(self.home), {"cache", "history", "model"})
        self.assertGreater(len(items), 1)
        real, calls = shutil.move, []

        def stops_on_the_second(src, dst):
            calls.append(src)
            if len(calls) == 2:
                raise OSError("disk full")
            return real(src, dst)

        with mock.patch("agentsweep.core.shutil.move", stops_on_the_second), self.assertRaises(OSError):
            core.move_to_trash(items, self.home)
        self.assertFalse(os.path.exists(items[0]["path"]))
        (entry,) = core.list_trash(self.home)
        self.assertEqual(core.restore(self.home, entry["stamp"]), (1, []))
        self.assertTrue(os.path.exists(items[0]["path"]))


    @unittest.skipIf(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0), "needs a folder this user cannot open")
    def test_a_folder_that_cannot_be_opened_is_left_alone(self):
        shut = Path(self.home) / ".claude/debug/shut"
        shut.mkdir()
        (shut / "id_ed25519").write_text("secret")
        os.chmod(shut, 0)
        try:
            self.assertTrue(core.contains_protected(shut.parent))
        finally:
            os.chmod(shut, 0o700)


    def test_a_link_that_points_nowhere_is_not_replaced(self):
        stamp, moved = core.move_to_trash(self.picked(), self.home)
        back = Path(self.home) / moved[0]["rel"]
        back.symlink_to(Path(self.home) / "not-there")
        self.assertIn(moved[0]["rel"], core.restore(self.home, stamp)[1])
        self.assertTrue(back.is_symlink())


    def test_after_a_full_restore_the_trash_is_empty(self):
        stamp, _ = core.move_to_trash(self.picked(), self.home)
        core.restore(self.home, stamp)
        self.assertEqual(core.list_trash(self.home), [])

    def test_an_item_left_behind_stays_listed_and_can_be_restored_later(self):
        stamp, moved = core.move_to_trash(self.picked("history"), self.home)
        in_the_way = Path(self.home) / moved[0]["rel"]
        in_the_way.write_text("newer")
        core.restore(self.home, stamp)
        (entry,) = core.list_trash(self.home)
        self.assertEqual((entry["count"], entry["bytes"]), (1, moved[0]["bytes"]))
        in_the_way.unlink()
        self.assertEqual(core.restore(self.home, stamp), (1, []))


    def test_the_size_shown_is_what_really_moved(self):
        real = core.move_to_trash
        with mock.patch("agentsweep.cli.core.move_to_trash", lambda items, home, **kw: real(items[:1], home, **kw)):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.run_cli("clean", "--kind", "cache,model", "--older-than", "0", "--yes")
        (entry,) = core.list_trash(self.home)
        from agentsweep.cli import human
        self.assertIn(f"Moved 1 item(s), {human(entry['bytes'])}, to", out.getvalue())


if __name__ == "__main__":
    unittest.main()
