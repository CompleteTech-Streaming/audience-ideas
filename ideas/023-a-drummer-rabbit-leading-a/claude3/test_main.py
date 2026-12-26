import io
import re
import signal
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

import main

SCRIPT = str(Path(__file__).with_name("main.py"))
ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def test_frames_keep_their_size_and_use_narrow_characters():
    for tick in range(400):
        canvas = main.frame(tick)
        assert len(canvas) == main.HEIGHT <= 18
        for row in canvas:
            assert len(row) == main.WIDTH == 60
            for char, _, _ in row:
                assert len(char) == 1
                assert unicodedata.east_asian_width(char) not in "WF"


def test_art_and_colour_rows_line_up():
    for _, poses in main.PARADE:
        assert len(poses[0]) == len(poses[1])
        width = len(poses[0][0][0])
        for pose in poses:
            for art, colours in pose:
                assert len(art) == len(colours) == width
                for char, key in zip(art, colours):
                    assert char == " " or key in main.KEY


def test_toys_stay_apart_on_screen_with_the_rabbit_in_front():
    end = 0
    for left, poses in main.PARADE:
        assert left >= end
        end = left + len(poses[0][0][0])
    assert end <= main.WIDTH
    assert main.PARADE[-1][1] is main.RABBIT


def test_off_screen_drawing_is_ignored():
    canvas = main.blank()
    for x, y in [(-1, 0), (60, 0), (0, -1), (0, main.HEIGHT)]:
        main.put(canvas, x, y, "X", 1)
    assert canvas == main.blank()


def test_parade_moves():
    assert main.render(main.frame(0)) != main.render(main.frame(3))


def test_ctrl_c_restores_the_terminal(monkeypatch):
    def interrupt(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", interrupt)
    out = io.StringIO()
    main.animate(out)
    assert out.getvalue().endswith("\x1b[0m\x1b[?25h\x1b[?1049l")


def test_real_interrupt_exits_cleanly():
    process = subprocess.Popen([sys.executable, SCRIPT],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    process.stdout.read(100)  # the parade has started
    time.sleep(0.2)
    process.send_signal(signal.SIGINT)
    _, errors = process.communicate(timeout=5)
    assert process.returncode == 0 and errors == b""


def test_once_prints_one_picture():
    result = subprocess.run([sys.executable, SCRIPT, "--once"],
                            capture_output=True, text=True, timeout=2,
                            check=True)
    lines = ANSI.sub("", result.stdout).splitlines()
    assert len(lines) == main.HEIGHT
    assert all(len(line) == 60 for line in lines)
    assert "\x1b[38;5;" in result.stdout
