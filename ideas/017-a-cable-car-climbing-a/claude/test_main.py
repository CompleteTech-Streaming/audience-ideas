import io
import re
import signal
import subprocess
import sys
from pathlib import Path

import main

SCRIPT = str(Path(__file__).with_name("main.py"))
ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def visible(line):
    return ANSI.sub("", line)


def test_once_prints_a_colour_picture_quickly():
    result = subprocess.run([sys.executable, SCRIPT, "--once"],
                            capture_output=True, text=True, timeout=2,
                            encoding="utf-8")
    lines = result.stdout.splitlines()
    assert result.returncode == 0
    assert len(lines) == 18
    assert all(len(visible(line)) == 60 for line in lines)
    assert all(line.endswith("\x1b[0m") for line in lines)
    assert "\x1b[38;2;" in result.stdout


def test_cabins_stay_on_the_cable_and_on_screen():
    for step in range(1000):
        for x, y, _ in main.cabin_positions(step * 0.1):
            assert main.CABLE_START[0] <= x <= main.CABLE_END[0]
            assert y == main.cable_y(x)
            assert 0 <= y and y + 8 < main.HEIGHT


def test_cabins_climb_then_start_again():
    start, later = main.cabin_positions(1)[0], main.cabin_positions(5)[0]
    assert later[0] > start[0] and later[1] < start[1]
    assert main.cabin_positions(main.TRIP_SECONDS + 1)[0] == start


def test_small_terminal_crops_the_picture():
    lines = main.frame(0, width=20, rows=5)
    assert len(lines) == 5
    assert all(len(visible(line)) == 20 for line in lines)


def test_ctrl_c_restores_the_terminal(monkeypatch):
    def interrupt(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", interrupt)
    out = io.StringIO()
    main.animate(out)
    assert out.getvalue().endswith("\x1b[?25h\x1b[?1049l")


def test_real_interrupt_exits_cleanly():
    process = subprocess.Popen([sys.executable, SCRIPT],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        process.stdout.read(100)  # it is animating now
        process.send_signal(signal.SIGINT)
        _, errors = process.communicate(timeout=3)
    finally:
        process.kill()
    assert process.returncode == 0
    assert errors == b""
