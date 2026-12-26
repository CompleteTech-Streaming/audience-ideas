"""Tests for the night watch mouse. None of them runs the endless animation."""

from __future__ import annotations

import io
import re
import subprocess
import sys
from pathlib import Path

import main

HERE = Path(__file__).resolve().parent
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def strip(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_canvas_is_60_by_18():
    canvas = main.build_canvas(0)
    assert len(canvas.chars) == main.HEIGHT == 18
    assert all(len(row) == main.WIDTH == 60 for row in canvas.chars)


def test_every_frame_fits_the_terminal():
    for tick in range(0, 400, 7):
        lines = main.render(main.build_canvas(tick)).split("\n")
        assert len(lines) == 18, tick
        assert all(len(strip(line)) == 60 for line in lines), tick


def test_mouse_and_lantern_stay_on_screen():
    for tick in range(0, 2000, 5):
        x, facing = main.mouse_position(tick)
        assert 1 <= x <= 46, tick
        assert facing in (1, -1)
        lx, ly = main.lantern_position(tick)
        assert 0 <= lx < main.WIDTH and 0 <= ly < main.HEIGHT, tick


def test_mouse_turns_round_at_each_end():
    assert main.mouse_position(0) == (1, 1)
    x, facing = main.mouse_position(main.SPAN * 3)
    assert facing == -1
    assert x == 46


def test_flame_flickers_between_frames():
    assert main.render(main.build_canvas(0)) != main.render(main.build_canvas(1))


def test_lantern_lights_nearby_and_dims_far_away():
    tick = 0
    canvas = main.build_canvas(tick)
    lx, ly = main.lantern_position(tick)
    # the wall cell right of the lantern pool is dimmed, the lantern itself stays bright
    assert canvas.chars[ly][lx] == "▣"
    assert canvas.codes[ly][lx] != main.DIM
    assert canvas.codes[0][58] == main.DIM


def test_caption_fits_on_the_last_row():
    canvas = main.build_canvas(0)
    row = "".join(canvas.chars[17]).rstrip()
    assert row.strip() == main.CAPTION


def test_once_prints_one_picture():
    script = HERE / "main.py"
    result = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 0
    lines = result.stdout.rstrip("\n").split("\n")
    assert len(lines) <= 18
    assert all(len(strip(line)) <= 60 for line in lines)
    assert "\x1b[" in result.stdout
    assert main.CAPTION in strip(result.stdout)


def test_main_once_writes_without_animating(capsys):
    assert main.main(["--once"]) == 0
    out = capsys.readouterr().out
    assert out.count("\n") == 18
    assert main.HOME not in out


def test_run_draws_the_requested_frames():
    buf = io.StringIO()
    assert main.run(out=buf, max_frames=3, sleep=lambda s: None) == 0
    assert buf.getvalue().count(main.HOME) == 3


def test_run_ends_cleanly_on_ctrl_c():
    def interrupt(_seconds):
        raise KeyboardInterrupt

    buf = io.StringIO()
    assert main.run(out=buf, sleep=interrupt) == 0
    text = buf.getvalue()
    assert text.endswith(main.RESET + main.SHOW_CURSOR + "\n")
    assert text.count(main.HOME) == 1
