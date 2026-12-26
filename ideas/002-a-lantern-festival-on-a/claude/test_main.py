import contextlib
import io
import os
import re
import runpy
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

import main

ANSI = re.compile(r"\x1b\[[?0-9;]*[a-zA-Z]")


def plain(line):
    return ANSI.sub("", line)


class FestivalTest(unittest.TestCase):
    def test_every_frame_is_exactly_the_screen_size(self):
        for step in range(600):
            lines = main.render(step * 0.37).lines()
            self.assertEqual(len(lines), main.HEIGHT)
            for line in lines:
                self.assertEqual(len(plain(line)), main.WIDTH)

    def test_put_clips_at_every_edge(self):
        canvas = main.Canvas()
        for x, y in ((-2, 0), (58, 0), (0, -1), (0, main.HEIGHT), (99, 99)):
            canvas.put(x, y, "abcd", 1)
        top = plain(canvas.lines()[0])
        self.assertEqual((top[:2], top[-2:], len(top)), ("cd", "ab", 60))

    def test_lanterns_rise_then_start_again(self):
        rows = [main.lanterns(step * 0.5)[0][1] for step in range(200)]
        self.assertTrue(all(-4 <= row < main.SHORE for row in rows))
        self.assertTrue(any(b < a for a, b in zip(rows, rows[1:])))
        self.assertTrue(any(b > a for a, b in zip(rows, rows[1:])))

    def test_once_prints_one_colour_picture_quickly(self):
        out = io.StringIO()
        script = str(Path(__file__).with_name("main.py"))
        start = time.monotonic()
        with mock.patch.object(sys, "argv", [script, "--once"]), \
                contextlib.redirect_stdout(out):
            runpy.run_path(script, run_name="__main__")
        self.assertLess(time.monotonic() - start, 2)
        lines = out.getvalue().splitlines()
        self.assertEqual(len(lines), 18)
        self.assertTrue(all(len(plain(line)) <= 60 for line in lines))
        self.assertIn("\x1b[38;5;", out.getvalue())
        self.assertIn("Lantern Festival", plain(out.getvalue()))

    def test_ctrl_c_restores_the_terminal(self):
        out = io.StringIO()
        main.animate(out, mock.Mock(side_effect=KeyboardInterrupt))
        self.assertTrue(out.getvalue().endswith("\x1b[?25h\x1b[?1049l"))

    def test_small_terminal_is_clipped_without_scrolling(self):
        out = io.StringIO()
        with mock.patch("shutil.get_terminal_size",
                        return_value=os.terminal_size((30, 8))):
            main.animate(out, mock.Mock(side_effect=KeyboardInterrupt))
        frame = out.getvalue().split("\x1b[H")[1].split("\x1b[J")[0]
        self.assertEqual([len(plain(row)) for row in frame.split("\n")],
                         [30] * 8)


if __name__ == "__main__":
    unittest.main()
