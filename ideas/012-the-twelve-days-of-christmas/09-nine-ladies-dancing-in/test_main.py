import io
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

import main

SCRIPT = str(Path(__file__).with_name("main.py"))
ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")
RESTORE = "\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l"


def plain(tick):
    return [ANSI.sub("", line) for line in main.render(tick)]


class LadiesTest(unittest.TestCase):
    def test_every_pose_is_the_same_size(self):
        for name, rows in main.POSES.items():
            self.assertEqual([len(r) for r in rows], [5] * 6, name)
        self.assertTrue(set(main.DANCE) <= set(main.POSES))

    def test_every_frame_fits(self):
        for tick in range(400):
            lines = main.render(tick)
            self.assertEqual(len(lines), 18)
            for line in lines:
                self.assertEqual(len(ANSI.sub("", line)), 60)
                self.assertTrue(line.endswith("\x1b[0m"))

    def test_nine_ladies_stay_in_a_row(self):
        for tick in range(len(main.DANCE)):
            picture = plain(tick)
            heads = sum(row.count("o") for row in picture[6:13])
            self.assertEqual(heads, 9, tick)
            self.assertEqual(picture[15].split(), list("123456789"))

    def test_the_dance_travels_down_the_line(self):
        for tick in range(20):
            for lady in range(8):
                self.assertEqual(main.pose_of(lady, tick),
                                 main.pose_of(lady + 1, tick + 1))

    def test_ctrl_c_restores_the_terminal(self):
        out = io.StringIO()
        sleep = mock.Mock(side_effect=[None, None, KeyboardInterrupt])
        with mock.patch("shutil.get_terminal_size",
                        return_value=os.terminal_size((60, 18))):
            main.animate(out, sleep)
        self.assertEqual(out.getvalue().count("\x1b[H"), 3)
        self.assertTrue(out.getvalue().endswith(RESTORE))

    def test_small_window_gets_a_hint(self):
        out = io.StringIO()
        with mock.patch("shutil.get_terminal_size",
                        return_value=os.terminal_size((40, 10))):
            main.animate(out, mock.Mock(side_effect=KeyboardInterrupt))
        self.assertIn("make the window", out.getvalue())
        self.assertNotIn("LADIES", out.getvalue())

    def test_once_prints_one_picture_in_colour(self):
        done = subprocess.run([sys.executable, "-X", "utf8", SCRIPT, "--once"],
                              timeout=2, capture_output=True, encoding="utf-8")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(len(done.stdout.splitlines()), 18)
        self.assertIn("\x1b[0;1;38;5;", done.stdout)
        self.assertIn("NINE LADIES DANCING", done.stdout)


if __name__ == "__main__":
    unittest.main()
