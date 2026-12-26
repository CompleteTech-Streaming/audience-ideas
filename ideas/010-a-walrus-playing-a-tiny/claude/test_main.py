import io
import os
import re
import signal
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

import main

SCRIPT = str(Path(__file__).with_name("main.py"))
ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")
RESTORE = "\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l"


def interrupt_after(frames):
    count = [0]

    def sleep(_):
        count[0] += 1
        if count[0] >= frames:
            raise KeyboardInterrupt
    return sleep


class WalrusTest(unittest.TestCase):
    def test_every_frame_fits_and_resets_colour(self):
        for t in range(500):
            lines = main.render(t)
            self.assertEqual(len(lines), 18)
            for line in lines:
                self.assertEqual(len(ANSI.sub("", line)), 60)
                self.assertTrue(line.endswith("\x1b[0m"))

    def test_notes_float_and_stay_on_screen(self):
        for t in range(200):
            for x, y, glyph, _ in main.notes(t):
                self.assertTrue(0 <= x < 60 and 0 <= y < 17)
                self.assertIn(glyph, "♪♫")
        self.assertNotEqual(main.notes(0), main.notes(4))

    def test_flippers_take_turns(self):
        first, second = main.paint(0), main.paint(2)
        keys = lambda px: [row[30:41] for row in px[21:27]]
        self.assertNotEqual(keys(first), keys(second))

    def test_ctrl_c_restores_the_terminal(self):
        out = io.StringIO()
        with mock.patch("shutil.get_terminal_size",
                        return_value=os.terminal_size((60, 18))):
            main.animate(out, interrupt_after(3))
        text = out.getvalue()
        self.assertTrue(text.endswith(RESTORE))
        self.assertEqual(text.count("\x1b[H"), 3)

    def test_small_window_gets_a_hint_not_a_mess(self):
        out = io.StringIO()
        with mock.patch("shutil.get_terminal_size",
                        return_value=os.terminal_size((40, 10))):
            main.animate(out, interrupt_after(1))
        self.assertIn("Needs 60x18", out.getvalue())
        self.assertNotIn("▀", out.getvalue())

    def test_once_prints_one_picture_quickly(self):
        done = subprocess.run([sys.executable, "-X", "utf8", SCRIPT, "--once"], timeout=2,
                              capture_output=True, encoding="utf-8")
        self.assertEqual(done.returncode, 0)
        lines = done.stdout.rstrip("\n").split("\n")
        self.assertEqual(len(lines), 18)
        self.assertIn("\x1b[38;5;", lines[0])
        self.assertIn("Walrus Nocturne", ANSI.sub("", lines[-1]))

    def test_real_interrupt_ends_cleanly(self):
        child = subprocess.Popen([sys.executable, "-X", "utf8", "-u", SCRIPT],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            child.stdout.read(1)          # it is running
            child.send_signal(signal.SIGINT)
            out, err = child.communicate(timeout=5)
        finally:
            child.kill()
        self.assertEqual(child.returncode, 0)
        self.assertEqual(err, b"")
        self.assertTrue(out.endswith(RESTORE.encode()))


if __name__ == "__main__":
    unittest.main()
