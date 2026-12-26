import io
import re
import time
from pathlib import Path
import runpy

import pytest

game = runpy.run_path(str(Path(__file__).with_name("main.py")))
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def visible(line):
    return ANSI.sub("", line)


def test_once_prints_a_full_colour_picture_quickly(capsys):
    start = time.monotonic()
    game["main"](["--once"])
    assert time.monotonic() - start < 2
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 18
    assert all(len(visible(line)) == 60 for line in lines)
    assert all("\x1b[38;2;" in line and line.endswith("\x1b[0m") for line in lines)


@pytest.mark.parametrize("width, rows", [(60, 18), (40, 10), (200, 80), (1, 1)])
def test_render_is_clipped_to_the_terminal(width, rows):
    lines = game["render"](game["paint"](3.0), width, rows)
    assert len(lines) == min(rows, 18)
    assert all(len(visible(line)) == min(width, 60) for line in lines)


def test_colours_stay_valid_over_a_long_run():
    for step in range(0, 600, 7):
        canvas = game["paint"](step * 0.5)
        assert len(canvas) == 36 and all(len(row) == 60 for row in canvas)
        assert all(0 <= value <= 255 for row in canvas for pixel in row for value in pixel)


def test_put_ignores_pixels_off_the_canvas():
    canvas = [[(0, 0, 0)] * 60 for _ in range(36)]
    for x, y in ((-1, 0), (60, 0), (0, -1), (0, 36)):
        game["put"](canvas, x, y, (255, 255, 255))
    assert all(pixel == (0, 0, 0) for row in canvas for pixel in row)


def test_every_star_falls_then_splashes_on_the_sea():
    for star in game["STARS"]:
        assert game["HORIZON"] < star["land"] < 36
        states = [game["star_state"](star, i * 0.05) for i in range(400)]
        assert {kind for kind, _, _ in states} == {"fall", "splash"}
        assert all(value <= star["land"] for kind, _, value in states if kind == "fall")


def test_boat_sails_right_and_comes_back():
    now = game["ONCE_TIME"]
    assert game["boat_position"](now)[0] == 29
    assert game["boat_position"](now + 5)[0] == 39
    assert game["boat_position"](now + 45)[0] == 29


def test_ctrl_c_restores_the_terminal(monkeypatch):
    def interrupt(seconds):
        raise KeyboardInterrupt

    monkeypatch.setattr(time, "sleep", interrupt)
    out = io.StringIO()
    game["animate"](out)
    assert out.getvalue().endswith("\x1b[0m\x1b[?25h\x1b[?1049l")
