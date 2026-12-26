import io
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import main

MAIN = str(Path(__file__).with_name("main.py"))
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def plain(text):
    return ANSI.sub("", text).split("\n")


def test_once_prints_one_colour_picture_quickly():
    done = subprocess.run([sys.executable, MAIN, "--once"],
                          capture_output=True, text=True, timeout=2)
    assert done.returncode == 0
    assert "\x1b[38;2;" in done.stdout
    lines = plain(done.stdout.rstrip("\n"))
    assert len(lines) == 18
    assert all(len(line) == 60 for line in lines)


def test_colour_is_reset_at_the_end_of_every_line():
    assert all(line.endswith("\x1b[0m") for line in main.render(1.0).split("\n"))


def test_small_terminals_are_cropped_not_wrapped():
    for width, rows in ((40, 10), (1, 1), (0, 0), (200, 90)):
        lines = plain(main.render(3.0, width, rows))
        assert len(lines) == max(1, min(rows, 18))
        assert all(len(line) == max(1, min(width, 60)) for line in lines)


def test_boat_stays_on_screen_and_afloat():
    offsets = main.boat_pixels()
    for step in range(3000):
        cx, base = main.boat_position(step * 0.1)
        assert all(0 <= cx + dx < 60 and 0 <= base + dy < 36 for dx, dy in offsets)
        assert base > main.HORIZON


def test_stars_fall_then_splash_in_the_sea():
    for i in range(main.STARS):
        falls = splashes = 0
        previous = main.star_state(i, 0.0)
        for step in range(1, 400):
            x, y, age = main.star_state(i, step * 0.05)
            if age is None and previous[2] is None:
                assert y >= previous[1]
                falls += 1
            elif age is not None:
                assert main.HORIZON < y < main.HEIGHT
                splashes += 1
            previous = (x, y, age)
        assert falls and splashes


def test_picture_moves_and_is_repeatable():
    assert main.frame(2.0) == main.frame(2.0)
    assert main.frame(2.0) != main.frame(2.5)


def test_stars_never_cover_the_boat():
    for step in range(100):
        t = step * 0.17
        cx, base = main.boat_position(t)
        cells = main.frame(t)
        for dx, dy in main.boat_pixels():
            char = cells[(base + dy) // 2][cx + dx][0]
            assert char in (" ", "▀")


def test_ctrl_c_ends_cleanly():
    proc = subprocess.Popen([sys.executable, "-u", MAIN], stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    try:
        proc.stdout.read(100)           # the animation has started
        proc.send_signal(signal.SIGINT)
        out, err = proc.communicate(timeout=5)
    finally:
        proc.kill()
    assert proc.returncode == 0
    assert not err
    assert out.endswith(b"\x1b[0m\x1b[?25h\n")


def test_cursor_returns_when_interrupted(monkeypatch):
    def interrupt(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(time, "sleep", interrupt)
    out = io.StringIO()
    main.animate(out)
    assert out.getvalue().endswith("\x1b[?25h\n")
