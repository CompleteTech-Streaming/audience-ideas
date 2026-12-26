import os
import re
import signal
import subprocess
import sys
import unicodedata
from pathlib import Path

import main

SCRIPT = str(Path(__file__).with_name("main.py"))
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_every_frame_of_a_full_loop_fits_the_screen():
    for tick in range(main.LOOP + 1):
        grid = main.render(tick)
        assert len(grid) == main.H == 18
        for row in grid:
            assert len(row) == main.W == 60
            for ch, fg, bg in row:
                assert len(ch) == 1 and ch.isprintable()
                assert unicodedata.east_asian_width(ch) not in ("W", "F")
                assert 0 <= fg <= 255 and 0 <= bg <= 255


def test_train_sprite_rows_line_up():
    assert len({len(row) for row in main.ENGINE}) == 1
    assert len({len(row) for row in main.CAR}) == 1
    assert len({len(row) for row in main.TRAIN}) == 1


def test_train_enters_crosses_and_loops():
    assert main.train_x(0) + main.LENGTH == 0          # just off the left
    assert main.train_x(main.LOOP - 1) == main.W - 1   # leaving on the right
    assert main.train_x(main.LOOP) == main.train_x(0)


def test_whole_train_is_in_the_still_picture():
    left = main.train_x(main.ONCE_TICK)
    assert left >= 0 and left + main.LENGTH <= main.W


def test_same_tick_gives_same_picture():
    assert main.render(7) == main.render(7)
    assert main.render(7) != main.render(8)


def test_once_prints_one_colour_picture_quickly():
    done = subprocess.run([sys.executable, SCRIPT, "--once"],
                          capture_output=True, timeout=2, check=True)
    text = done.stdout.decode()
    assert "\x1b[38;5;" in text
    lines = ANSI.sub("", text).splitlines()
    assert len(lines) == 18
    assert all(len(line) == 60 for line in lines)
    assert not done.stderr


def test_ctrl_c_ends_cleanly_and_restores_the_terminal():
    proc = subprocess.Popen([sys.executable, SCRIPT],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        first = os.read(proc.stdout.fileno(), 1)   # running, handler is set
        proc.send_signal(signal.SIGINT)
        out, err = proc.communicate(timeout=5)
    finally:
        proc.kill()
    assert proc.returncode == 0 and not err
    assert (first + out).endswith(b"\x1b[?25h\x1b[?1049l")
