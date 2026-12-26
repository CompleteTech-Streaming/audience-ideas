import io
import os
import re
import signal
import subprocess
import sys
import time
import unittest
from unittest import mock

import main

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


class SimTests(unittest.TestCase):
    def test_each_landed_flake_is_counted_once(self):
        sim = main.Sim(seed=1)
        sim.flakes = [[3, main.GROUND - 1, "*", 0], [9, main.GROUND - 1, "*", 0]]
        for _ in range(8):
            sim.step()
        self.assertEqual(sim.count, 2)

    def test_sheep_falls_asleep_then_starts_over(self):
        sim = main.Sim(seed=2)
        while not sim.asleep:
            sim.step()
        self.assertEqual(sim.count, main.SLEEPY)
        for _ in range(main.NAP - 1):
            sim.step()
            self.assertEqual(sim.count, main.SLEEPY)   # no counting in dreams
        sim.flakes = []
        sim.step()
        self.assertFalse(sim.asleep)
        self.assertEqual(sim.count, 0)
        self.assertEqual(sim.snow, [0] * main.W)

    def test_every_frame_fits_the_screen(self):
        sim = main.Sim(seed=3)
        for _ in range(600):
            grid = main.render(sim)
            self.assertEqual(len(grid), main.H)
            self.assertTrue(all(len(row) == main.W for row in grid))
            self.assertTrue(all(len(ch) == 1 for row in grid for ch, _ in row))
            sim.step()

    def test_tally(self):
        self.assertEqual(main.tally(0), [])
        self.assertEqual(main.tally(7), ["╫╫╫╫", "||"])
        self.assertEqual(len(main.tally(main.SLEEPY)), 6)   # fills the sign

    def test_sheep_rows_and_colours_line_up(self):
        for chars, colours in main.SHEEP:
            self.assertEqual(len(chars), len(colours))


class ProgramTests(unittest.TestCase):
    def test_once_prints_one_colour_picture(self):
        done = subprocess.run([sys.executable, SCRIPT, "--once"],
                              capture_output=True, text=True, timeout=2)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("\x1b[38;5;", done.stdout)
        lines = ANSI.sub("", done.stdout).splitlines()
        self.assertEqual(len(lines), main.H)
        self.assertTrue(all(len(line) == main.W for line in lines))
        self.assertIn("counted: 23", lines[0])

    def test_small_terminal_gets_a_hint(self):
        out = io.StringIO()
        out.fileno = lambda: 1
        with mock.patch("os.get_terminal_size", return_value=(40, 10)):
            main.animate(out, delay=0, frames=1)
        self.assertIn("60x18", out.getvalue())

    def test_ctrl_c_ends_cleanly(self):
        proc = subprocess.Popen([sys.executable, SCRIPT],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            first = proc.stdout.read(20)     # the animation has started
            time.sleep(0.3)
            proc.send_signal(signal.SIGINT)
            rest, errors = proc.communicate(timeout=3)
        finally:
            if proc.poll() is None:
                proc.kill()
        self.assertEqual(proc.returncode, 0, errors)
        self.assertEqual(errors, b"")
        self.assertTrue((first + rest).endswith(b"\x1b[?25h\x1b[?1049l"))


if __name__ == "__main__":
    unittest.main()
