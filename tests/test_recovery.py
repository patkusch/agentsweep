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


if __name__ == "__main__":
    unittest.main()
