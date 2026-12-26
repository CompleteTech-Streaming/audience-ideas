import io
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

import main

SCRIPT = str(Path(__file__).with_name("main.py"))
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


@pytest.mark.parametrize("t", [0, 0.35, 2.0, 61.7, 100000.0])
def test_picture_fits_the_terminal(t):
    lines = main.render(main.paint(t)).split("\n")
    assert len(lines) <= 18
    for text in lines:
        assert len(ANSI.sub("", text)) == 60
        assert text.endswith("\x1b[0m")


def test_colours_are_valid():
    for row in main.paint(5.0):
        for pixel in row:
            assert len(pixel) == 3 and all(0 <= c <= 255 for c in pixel)


@pytest.mark.parametrize("x,y", [(-1, 0), (0, -1), (60, 0), (0, 34)])
def test_drawing_off_the_edge_is_ignored(x, y):
    canvas = [[None] * main.WIDTH for _ in range(main.HEIGHT)]
    main.put(canvas, x, y, (1, 2, 3))
    assert all(pixel is None for row in canvas for pixel in row)


def test_every_boat_is_covered_in_lights_inside_the_picture():
    for boat in main.BOATS:
        _, lights = main.boat_pixels(boat, 0)
        assert len(lights) >= 15
        assert all(0 <= x < main.WIDTH and 0 <= y < main.HEIGHT for x, y in lights)


def test_lights_change_colour_over_time():
    before = main.boat_pixels(main.BOATS[0], 0)[1]
    after = main.boat_pixels(main.BOATS[0], 0.4)[1]
    assert before.keys() == after.keys() and before != after


def test_same_moment_gives_the_same_picture():
    assert main.paint(3.0) == main.paint(3.0)


def test_ctrl_c_restores_the_terminal():
    def interrupt(_):
        raise KeyboardInterrupt

    out = io.StringIO()
    main.animate(out, sleep=interrupt)
    assert out.getvalue().endswith("\x1b[0m\x1b[?25h\x1b[?1049l")


def test_once_prints_one_colour_picture_quickly():
    done = subprocess.run([sys.executable, SCRIPT, "--once"],
                          capture_output=True, encoding="utf-8", timeout=2)
    assert done.returncode == 0 and done.stderr == ""
    assert "\x1b[38;2;" in done.stdout and "\x1b[?1049h" not in done.stdout
    assert len(done.stdout.splitlines()) == main.ROWS


@pytest.mark.skipif(os.name != "posix", reason="needs POSIX signals")
def test_real_interrupt_ends_the_animation_cleanly():
    proc = subprocess.Popen([sys.executable, SCRIPT],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        assert proc.stdout.read(8) == b"\x1b[?1049h"      # it has started
        time.sleep(0.3)
        proc.send_signal(signal.SIGINT)
        out, err = proc.communicate(timeout=3)
    finally:
        proc.kill()
    assert proc.returncode == 0 and err == b""
    assert out.endswith(b"\x1b[?25h\x1b[?1049l")
