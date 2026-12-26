import io
import re
import subprocess
import sys
import time
import unittest
from pathlib import Path

import main

HERE = Path(__file__).resolve().parent
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
MOMENTS = (0.0, 0.3, 1.0, 4.8, 17.5, 1000.25)


class SceneTest(unittest.TestCase):
    def test_once_prints_colour_picture_quickly(self):
        start = time.monotonic()
        done = subprocess.run(
            [sys.executable, str(HERE / "main.py"), "--once"],
            capture_output=True, encoding="utf-8", timeout=5)
        self.assertLess(time.monotonic() - start, 2)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("\x1b[38;2;", done.stdout)
        lines = done.stdout.splitlines()
        self.assertEqual(len(lines), 18)
        for line in lines:
            self.assertEqual(len(ANSI.sub("", line)), 60)
            self.assertTrue(line.endswith("\x1b[0m"))

    def test_every_colour_is_valid_over_time(self):
        for t in MOMENTS:
            pixels = main.scene(t)
            self.assertEqual((len(pixels), len(pixels[0])), (36, 60))
            for row in pixels:
                for colour in row:
                    self.assertTrue(all(0 <= c <= 255 for c in colour))

    def test_flames_flicker_within_bounds(self):
        values = [main.flicker(i / 20, 2.1) for i in range(400)]
        self.assertTrue(all(-1 <= v <= 1 for v in values))
        self.assertGreater(max(values) - min(values), 1)

    def test_cat_blinks_sometimes(self):
        x, y = main.EYES[0]
        self.assertFalse(main.blinking(1.0))
        self.assertTrue(main.blinking(4.8))
        self.assertNotEqual(main.scene(1.0)[y][x], main.scene(4.8)[y][x])

    def test_tail_stays_inside_the_window(self):
        for i in range(100):
            for x, y in main.tail_points(i / 10):
                self.assertTrue(main.inside_glass(round(x), round(y)))

    def test_ctrl_c_restores_the_terminal(self):
        def interrupt(_):
            raise KeyboardInterrupt

        out = io.StringIO()
        main.animate(out, sleep=interrupt)
        self.assertTrue(out.getvalue().endswith(
            "\x1b[0m\x1b[?25h\x1b[?1049l"))


if __name__ == "__main__":
    unittest.main()
