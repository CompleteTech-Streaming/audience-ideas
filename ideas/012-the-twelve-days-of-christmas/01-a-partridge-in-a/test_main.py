import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import main

SCRIPT = str(Path(__file__).with_name("main.py"))
ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def test_every_frame_fits_the_terminal():
    for frame in range(0, 600, 7):
        rows = main.render(frame)
        assert len(rows) == 18
        assert all(len(row) == 60 for row in rows)


def test_snow_stays_in_the_sky_area_as_it_wraps():
    for frame in range(400):
        for x, y, _ in main.snowflakes(frame):
            assert 0 <= x < 60 and 0 <= y < 14


def test_sprite_is_even_and_fully_coloured():
    assert len({len(row) for row in main.PARTRIDGE}) == 1
    assert set("".join(main.PARTRIDGE)) - {"."} <= set(main.FEATHERS)
    x, y = main.EYE
    assert main.PARTRIDGE[y][x] == "k"


def test_partridge_blinks():
    assert main.is_blinking(24) and not main.is_blinking(8)
    assert main.render(24) != main.render(8)


def test_once_prints_one_coloured_picture_quickly():
    done = subprocess.run([sys.executable, SCRIPT, "--once"],
                          capture_output=True, text=True, timeout=2)
    assert done.returncode == 0 and done.stderr == ""
    assert "\x1b[38;5;" in done.stdout
    lines = ANSI.sub("", done.stdout).splitlines()
    assert len(lines) == 18
    assert all(len(line) == 60 for line in lines)
    assert "A partridge in a pear tree" in lines[-1]


def test_ctrl_c_ends_cleanly():
    running = subprocess.Popen([sys.executable, SCRIPT],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        assert running.stdout.read(8)  # the animation has started
        time.sleep(0.2)
        running.send_signal(signal.SIGINT)
        out, err = running.communicate(timeout=3)
    finally:
        running.kill()
    assert running.returncode == 0 and err == b""
    assert out.endswith(b"\x1b[?25h\x1b[?1049l")
