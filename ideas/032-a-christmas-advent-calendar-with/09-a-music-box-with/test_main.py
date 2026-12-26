import os
import re
import subprocess
import sys
import unittest
from unittest import mock

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
HERE = os.path.dirname(os.path.abspath(__file__))


def plain(text):
    return ANSI.sub("", text)


class MusicBoxTest(unittest.TestCase):
    def test_once_prints_one_coloured_picture_that_fits(self):
        done = subprocess.run(
            [sys.executable, os.path.join(HERE, "main.py"), "--once"],
            capture_output=True, encoding="utf-8", timeout=2)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("\x1b[38;5;", done.stdout)
        lines = plain(done.stdout).splitlines()
        self.assertEqual(len(lines), main.H)
        self.assertTrue(all(len(line) <= main.W for line in lines))
        self.assertIn("door 9", lines[0])

    def test_every_tick_keeps_the_size(self):
        for tick in range(200):
            canvas = main.scene(tick)
            self.assertEqual(len(canvas), main.H)
            self.assertTrue(all(len(row) == main.W for row in canvas))
            self.assertTrue(all(len(c) == 1 for row in canvas for c, _ in row))

    def test_dancer_poses_line_up(self):
        for pose in main.TURN:
            self.assertEqual(len(pose), 8)
            self.assertEqual({len(row) for row in pose}, {11})

    def test_mirroring_twice_is_unchanged(self):
        for pose in main.TURN:
            self.assertEqual(main.mirror(main.mirror(pose)), pose)

    def test_dancer_turns_and_comes_round(self):
        def pose(tick):
            canvas = main.blank()
            main.dancer(canvas, tick)
            return "\n".join("".join(c for c, _ in row) for row in canvas)

        self.assertEqual(len({pose(t) for t in range(0, 16, 2)}), 8)
        self.assertEqual(pose(0), pose(16))

    def test_put_clips_at_every_edge(self):
        canvas = main.blank()
        main.put(canvas, -2, 0, "abcd", 1)
        main.put(canvas, main.W - 1, 1, "xy", 1)
        main.put(canvas, 0, -1, "no", 1)
        main.put(canvas, 0, main.H, "no", 1)
        self.assertEqual([canvas[0][0][0], canvas[0][1][0]], ["c", "d"])
        self.assertEqual(canvas[1][-1][0], "x")
        self.assertEqual(len(canvas[1]), main.W)

    def test_render_cuts_to_a_small_terminal(self):
        lines = plain(main.render(main.scene(3), 20, 5)).split("\n")
        self.assertEqual([len(line) for line in lines], [20] * 5)

    def test_ctrl_c_restores_the_terminal(self):
        out = mock.Mock()
        out.fileno.side_effect = OSError
        with mock.patch.object(main.sys, "stdout", out), \
                mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt):
            main.animate()
        last = out.write.call_args_list[-1].args[0]
        self.assertIn("\033[?25h", last)
        self.assertIn("\033[?1049l", last)


if __name__ == "__main__":
    unittest.main()
