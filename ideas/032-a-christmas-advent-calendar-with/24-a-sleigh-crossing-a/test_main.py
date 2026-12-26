import io
import re
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


class SleighTest(unittest.TestCase):
    def test_once_fits_and_is_coloured(self):
        done = subprocess.run([sys.executable, str(Path(main.__file__)), "--once"],
                              capture_output=True, encoding="utf-8", timeout=2)
        self.assertEqual(done.returncode, 0)
        lines = done.stdout.splitlines()
        self.assertEqual(len(lines), 18)
        for text in lines:
            self.assertEqual(len(ANSI.sub("", text)), 60)
            self.assertTrue(text.endswith("\x1b[0m"))
        self.assertIn("\x1b[38;2;", done.stdout)
        self.assertIn("door 24", ANSI.sub("", lines[0]))

    def test_frames_keep_their_size_across_a_whole_crossing(self):
        for tick in range(0, 300, 7):
            pixels = main.scene(tick)
            self.assertEqual(len(pixels), main.HEIGHT)
            self.assertTrue(all(len(row) == main.WIDTH for row in pixels))

    def test_team_enters_crosses_and_leaves(self):
        lefts = [main.sleigh_position(t)[0] for t in range(400)]
        self.assertLessEqual(min(lefts), -28)
        self.assertGreaterEqual(max(lefts), main.WIDTH - 1)

    def test_ctrl_c_restores_the_terminal(self):
        out = io.StringIO()
        with mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt):
            main.animate(out)
        self.assertTrue(out.getvalue().endswith("\x1b[0m\x1b[?25h\x1b[?1049l"))


if __name__ == "__main__":
    unittest.main()
