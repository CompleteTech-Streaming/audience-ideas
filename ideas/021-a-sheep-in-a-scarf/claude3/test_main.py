import re
import signal
import subprocess
import sys
import time
import unittest
from pathlib import Path

import importlib.util

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("sheep_main", HERE / "main.py")
sheep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sheep)

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


class SheepTests(unittest.TestCase):
    def assert_fits(self, text):
        lines = ANSI.sub("", text).split("\n")
        self.assertLessEqual(len(lines), 18)
        for line in lines:
            self.assertLessEqual(len(line), 60)

    def test_art_and_paint_line_up(self):
        for art, paint in sheep.SHEEP:
            self.assertEqual(len(art), len(paint), art)
            for ch, key in zip(art, paint):
                self.assertIn(key, sheep.COLOURS)
                if ch != " ":
                    self.assertNotEqual(key, " ", art)

    def test_each_landing_is_counted_once(self):
        world = sheep.World(seed=1)
        world.flakes = [[5, sheep.GROUND - 1, "*"]]
        world.rng.random = lambda: 0.99  # no drifting, no new flakes
        world.step()
        world.step()
        self.assertEqual(world.count, 1)
        self.assertEqual(world.flakes, [])

    def test_words(self):
        world = sheep.World()
        self.assertIn("Ready", world.words())
        world.count = 1
        self.assertEqual(world.words(), "1 snowflake...")
        world.count = 2
        self.assertEqual(world.words(), "2 snowflakes...")

    def test_naps_at_goal_then_starts_again(self):
        world = sheep.World(seed=2)
        world.count = sheep.GOAL - 1
        world.land(0)
        world.land(0)
        self.assertEqual((world.count, world.nap), (100, sheep.NAP_TICKS))
        self.assert_fits(sheep.render(world))
        for _ in range(sheep.NAP_TICKS):
            world.step()
        self.assertEqual(world.nap, 0)
        self.assertLess(world.count, 10)

    def test_long_run_always_fits(self):
        world = sheep.World(seed=3)
        for _ in range(1500):
            world.step()
            self.assert_fits(sheep.render(world))
            self.assertLessEqual(max(world.drift), 3)

    def test_once(self):
        done = subprocess.run([sys.executable, str(HERE / "main.py"), "--once"],
                              capture_output=True, text=True, timeout=2)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("\x1b[", done.stdout)
        self.assertIn("snowflakes", done.stdout)
        self.assert_fits(done.stdout.rstrip("\n"))

    def test_ctrl_c_ends_cleanly(self):
        proc = subprocess.Popen([sys.executable, str(HERE / "main.py")],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            proc.stdout.read(1)  # the animation has started
            time.sleep(0.3)
            proc.send_signal(signal.SIGINT)
            out, err = proc.communicate(timeout=3)
        finally:
            if proc.poll() is None:
                proc.kill()
        self.assertEqual(proc.returncode, 0, err)
        self.assertEqual(err, b"")
        self.assertIn(b"\x1b[?1049l", out)


if __name__ == "__main__":
    unittest.main()
