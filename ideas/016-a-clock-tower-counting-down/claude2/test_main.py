import io
import re
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


class ClockTests(unittest.TestCase):
    def test_timeline_counts_down_celebrates_and_loops(self):
        self.assertEqual(main.timeline(0), (main.FAST_FROM, None))
        self.assertEqual(main.timeline(main.FAST_TIME), (main.FINAL, None))
        self.assertEqual(main.timeline(main.FAST_TIME + main.FINAL), (0, 0))
        self.assertEqual(main.timeline(main.CYCLE), (main.FAST_FROM, None))
        lefts = [main.timeline(i / 10)[0] for i in range(int(main.CYCLE * 10))]
        self.assertEqual(lefts, sorted(lefts, reverse=True))

    def test_digital_time(self):
        self.assertEqual(main.clock_text(300), "23:55:00")
        self.assertEqual(main.clock_text(0.2), "23:59:59")
        self.assertEqual(main.clock_text(0), "00:00:00")

    def test_captions(self):
        self.assertEqual(main.caption(300), "5 minutes to midnight")
        self.assertEqual(main.caption(60), "1 minute to midnight")
        self.assertEqual(main.caption(59), "59 seconds to midnight")
        self.assertEqual(main.caption(0.5), ">>>  1  <<<")
        self.assertIn("midnight", main.caption(0))

    def test_hands(self):
        self.assertEqual(main.hand_angles(0), (0, 0))
        self.assertAlmostEqual(main.hand_angles(15 * 60)[1], 0.75)
        for i in range(60):
            for x, y in main.hand_cells(i / 60, 2.6):
                half = main.FACE[y - 5]
                self.assertLessEqual(abs(x - main.CX), half)

    def test_every_scene_fits_the_screen(self):
        for i in range(0, int(main.CYCLE * 10), 3):
            left, since = main.timeline(i / 10)
            lines = main.scene(left, i, since).plain().split("\n")
            self.assertEqual(len(lines), main.HEIGHT)
            self.assertTrue(all(len(line) == main.WIDTH for line in lines))

    def test_ctrl_c_restores_the_terminal(self):
        out = io.StringIO()
        with mock.patch("main.time.sleep", side_effect=KeyboardInterrupt):
            main.run(out)
        self.assertTrue(out.getvalue().endswith("\x1b[?25h\x1b[?1049l"))

    def test_once(self):
        result = subprocess.run(
            [sys.executable, str(Path(main.__file__)), "--once"],
            capture_output=True, text=True, timeout=2, check=True)
        lines = ANSI.sub("", result.stdout).splitlines()
        self.assertIn("\x1b[38;5;", result.stdout)
        self.assertLessEqual(len(lines), 18)
        self.assertTrue(all(len(line) <= 60 for line in lines))
        self.assertIn("23:55:00", lines[-1])


if __name__ == "__main__":
    unittest.main()
