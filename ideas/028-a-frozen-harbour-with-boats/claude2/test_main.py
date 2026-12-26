import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import main

SCRIPT = str(Path(__file__).with_name("main.py"))
ANSI = re.compile(r"\033\[[0-9;?]*[a-zA-Z]")


def test_every_frame_fits():
    for tick in range(0, 400, 7):
        lines = ANSI.sub("", main.render(tick)).split("\n")
        assert len(lines) == 18
        assert all(len(line) == 60 for line in lines)


def test_off_screen_drawing_is_ignored():
    grid = main.picture()
    before = [row[:] for row in grid]
    for x, y in ((-1, 0), (60, 0), (0, -1), (0, 18)):
        main.put(grid, x, y, "X", 1)
    assert grid == before


def test_rope_joins_both_ends():
    for end in (2, 30):
        cells = main.rope(10, 3, end, 12)
        assert cells[0] == (10, 3) and cells[-1] == (end, 12)
        assert len(cells) == max(abs(end - 10), 9) + 1
        assert all(abs(a - c) <= 1 for (a, _), (c, _) in zip(cells, cells[1:]))
    assert main.rope(5, 5, 5, 5) == [(5, 5)]


def test_snow_stays_on_screen_and_moves():
    for tick in range(0, 500, 13):
        assert all(0 <= x < 60 and 0 <= y < 18 for x, y in main.snow(tick))
    assert main.snow(0) != main.snow(12)


def test_lights_change():
    assert main.light_colour(0, 0) != main.light_colour(0, 3)
    assert main.render(0) != main.render(3)


def test_once_is_quick_and_colourful():
    done = subprocess.run([sys.executable, SCRIPT, "--once"],
                          capture_output=True, encoding="utf-8", timeout=2)
    assert done.returncode == 0 and done.stderr == ""
    assert "\033[38;5;" in done.stdout
    assert len(done.stdout.rstrip("\n").split("\n")) == 18


def test_ctrl_c_ends_cleanly():
    proc = subprocess.Popen([sys.executable, SCRIPT],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        proc.stdout.read(100)  # wait until it is drawing
        time.sleep(0.2)
        proc.send_signal(signal.SIGINT)
        out, err = proc.communicate(timeout=3)
    finally:
        proc.kill()
    assert proc.returncode == 0 and err == b""
    assert out.endswith(b"\033[?25h\033[?1049l")
