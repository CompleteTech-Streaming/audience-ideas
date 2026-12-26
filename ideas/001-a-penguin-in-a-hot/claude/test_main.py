import io
import os
import re
import time

import pytest

import importlib.util

spec = importlib.util.spec_from_file_location(
    "penguin_main", os.path.join(os.path.dirname(__file__), "main.py"))
main = importlib.util.module_from_spec(spec)
spec.loader.exec_module(main)

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_once_prints_one_coloured_picture_quickly(capsys):
    started = time.monotonic()
    main.main(["--once"])
    assert time.monotonic() - started < 2
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 22
    assert all(len(ANSI.sub("", line)) == 60 for line in lines)
    assert all("\x1b[38;2;" in line and line.endswith(main.RESET) for line in lines)


@pytest.mark.parametrize("t", [0, 1.7, 11, 33, 99.9, 3600, 1e6])
def test_every_frame_has_the_right_size_and_valid_colours(t):
    frame = main.render(t)
    assert len(frame) == main.HEIGHT
    for row in frame:
        assert len(row) == main.WIDTH
        for char, fg, bg in row:
            assert len(char) == 1
            assert all(0 <= c <= 255 for c in fg + bg)


def test_balloon_drifts_but_stays_on_screen():
    positions = [main.balloon_position(t / 4) for t in range(800)]
    assert len({x for x, _ in positions}) > 5
    assert all(13 <= x <= main.WIDTH - 14 and top >= 0 for x, top in positions)


def test_penguin_is_in_the_picture():
    colours = {c for row in main.render(3.0) for _, fg, bg in row for c in (fg, bg)}
    for key in "kwo":
        assert main.PENGUIN_COLOURS[key] in colours


def test_snow_falls_and_windows_flicker():
    assert main.snowflakes(0) != main.snowflakes(1)
    glows = set()
    for step in range(40):
        pixels = [[None] * main.WIDTH for _ in range(main.PIXELS)]
        main.draw_village(pixels, step / 2)
        glows.add(pixels[39][1])
    assert len(glows) == 2


@pytest.mark.parametrize("columns,lines", [(60, 24), (40, 10), (200, 80), (0, 0)])
def test_screen_fits_the_terminal(columns, lines):
    rows = ANSI.sub("", main.screen(2, columns, lines)).split("\n")
    assert len(rows) <= max(1, min(lines, main.HEIGHT))
    assert all(len(row) <= max(1, min(columns, main.WIDTH)) for row in rows)


def test_ctrl_c_ends_cleanly(monkeypatch):
    def interrupt(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", interrupt)
    out = io.StringIO()
    main.animate(out)
    assert out.getvalue().endswith(main.RESET + "\x1b[?25h\x1b[?1049l")
