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
ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def test_once_prints_one_colour_picture_quickly():
    done = subprocess.run([sys.executable, SCRIPT, "--once"],
                          capture_output=True, text=True, timeout=2)
    assert done.returncode == 0
    assert "\x1b[38;5;" in done.stdout
    lines = ANSI.sub("", done.stdout).splitlines()
    assert len(lines) <= 18
    assert max(map(len, lines)) <= 60
    for name, *_ in main.PLAYERS:
        assert name in lines[-1]


def test_every_frame_keeps_its_size():
    for frame in range(300):
        grid = main.render(frame)
        assert len(grid) == main.HEIGHT
        assert all(len(row) == main.WIDTH for row in grid)


def test_art_and_paint_line_up():
    for art, paint in main.HEAD + main.BODY:
        assert len(art) == len(paint) <= main.FOX_WIDTH


def test_drawing_off_the_picture_is_ignored():
    grid = main.blank()
    for x, y in ((-1, 0), (0, -1), (60, 0), (0, 18)):
        main.put(grid, x, y, "x", 1)
    assert grid == main.blank()


def test_picture_moves():
    assert main.render(0) != main.render(4)


def test_ctrl_c_restores_the_terminal(monkeypatch):
    def interrupt(_):
        raise KeyboardInterrupt
    monkeypatch.setattr(main.time, "sleep", interrupt)
    out = io.StringIO()
    main.animate(out)
    assert out.getvalue().endswith("\x1b[?25h\x1b[?1049l")


@pytest.mark.skipif(os.name != "posix", reason="needs POSIX signals")
def test_real_interrupt_exits_cleanly():
    child = subprocess.Popen([sys.executable, SCRIPT], stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE)
    child.stdout.read(20)  # it is running
    time.sleep(0.2)
    child.send_signal(signal.SIGINT)
    _, errors = child.communicate(timeout=5)
    assert child.returncode == 0
    assert errors == b""
