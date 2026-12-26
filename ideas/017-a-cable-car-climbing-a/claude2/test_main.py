import contextlib
import io
import re
import time
import unittest
from unittest import mock

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")
TIMES = [n * 0.7 for n in range(200)]


class CableCarTest(unittest.TestCase):
    def test_picture_fits_the_terminal(self):
        for t in TIMES[::10]:
            lines = main.render(t)
            self.assertEqual(len(lines), 18)
            for line in lines:
                self.assertEqual(len(ANSI.sub("", line)), 60)
                self.assertTrue(line.endswith("\x1b[0m"))

    def test_colours_are_valid(self):
        for t in TIMES[::10]:
            for row in main.scene(t):
                for colour in row:
                    self.assertTrue(all(0 <= c <= 255 for c in colour), colour)

    def test_ride_goes_from_station_to_station(self):
        self.assertEqual(main.ride(0), 0)
        self.assertEqual(main.ride(main.CYCLE), 1)
        self.assertEqual(main.ride(2 * main.CYCLE), 0)
        climb = [main.ride(main.CYCLE * n / 100) for n in range(101)]
        self.assertEqual(climb, sorted(climb))

    def test_cabins_stay_on_the_cable_and_on_screen(self):
        for t in TIMES:
            for x, y in main.cabin_positions(t):
                self.assertEqual(y, round(main.cable_y(x)))
                self.assertTrue(3 <= x <= main.W - 4)
                self.assertTrue(0 <= y <= main.H - len(main.CABIN))

    def test_once_prints_one_quick_picture(self):
        out = io.StringIO()
        start = time.monotonic()
        with contextlib.redirect_stdout(out):
            main.main(["--once"])
        self.assertLess(time.monotonic() - start, 2)
        self.assertEqual(out.getvalue().count("\n"), 18)
        self.assertIn("\x1b[38;2;", out.getvalue())

    def test_ctrl_c_restores_the_terminal(self):
        out = io.StringIO()
        with mock.patch("time.sleep", side_effect=KeyboardInterrupt):
            main.animate(out)
        self.assertTrue(out.getvalue().endswith("\x1b[0m\x1b[?25h\x1b[?1049l"))


if __name__ == "__main__":
    unittest.main()
