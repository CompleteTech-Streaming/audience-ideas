"""Tests for the midnight clock tower snow animation."""

from __future__ import annotations

import io
import random
import re
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
MAIN_PATH = Path(__file__).resolve().parent / "main.py"


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_cli_once_dimensions_and_color() -> None:
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    elapsed = time.monotonic() - start
    assert proc.returncode == 0
    assert elapsed < 2.0
    assert "\x1b[" in proc.stdout

    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= main.HEIGHT
    for line in lines:
        visible = strip_ansi(line)
        assert len(visible) <= main.WIDTH


def test_cli_once_midnight_and_clamping() -> None:
    proc_zero = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once", "--seconds", "0"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc_zero.returncode == 0
    visible_zero = strip_ansi(proc_zero.stdout)
    assert "00:00:00" in visible_zero
    assert "MIDNIGHT" in visible_zero

    proc_high = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once", "--seconds", "999"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc_high.returncode == 0
    assert f"{main.COUNTDOWN_START} SECONDS" in strip_ansi(proc_high.stdout)


def test_canvas_out_of_bounds_is_safe() -> None:
    canvas = main.Canvas(width=10, height=5)
    canvas.set(-1, 0, "X")
    canvas.set(0, -1, "X")
    canvas.set(5, 0, "X")
    canvas.set(0, 10, "X")
    canvas.put_text(2, 8, "HELLO")
    rendered = strip_ansi(canvas.render()).splitlines()
    assert len(rendered) == 5
    assert all(len(row) == 10 for row in rendered)
    assert rendered[2][8:] == "HE"


def test_compute_seconds_left_cycle() -> None:
    assert main.compute_seconds_left(0.0) == main.COUNTDOWN_START
    assert main.compute_seconds_left(1.2) == main.COUNTDOWN_START - 1
    assert main.compute_seconds_left(main.COUNTDOWN_START - 1) == 1
    assert main.compute_seconds_left(main.COUNTDOWN_START) == 0
    assert main.compute_seconds_left(main.CYCLE_SECONDS - 0.1) == 0
    assert main.compute_seconds_left(main.CYCLE_SECONDS) == main.COUNTDOWN_START


def test_snowflakes_stay_in_bounds_and_respect_protected_cells() -> None:
    flakes = main.create_snowflakes(count=50, seed=7)
    rng = random.Random(7)
    for tick in range(40):
        main.advance_snowflakes(flakes, tick, rng)
        for flake in flakes:
            assert 0.0 <= flake.x < main.WIDTH
            assert 0.0 <= flake.y < main.HEIGHT - 2

    # Force a snowflake directly onto the clock numeral '12' at (5, 28)
    forced = [main.Snowflake(x=28.0, y=5.0, vx=0.0, vy=0.0, char="*", color=main.C_SNOW_BRIGHT)]
    frame = strip_ansi(main.render_frame(seconds_left=3, tick=0, flakes=forced))
    lines = frame.splitlines()
    assert lines[5][28:30] == "12"


def test_run_animation_exits_cleanly_on_ctrl_c() -> None:
    buf = io.StringIO()
    with mock.patch("sys.stdout", buf), mock.patch(
        "time.sleep", side_effect=KeyboardInterrupt
    ):
        main.run_animation(fps=10.0)
    output = buf.getvalue()
    assert main.HIDE_CURSOR in output
    assert main.SHOW_CURSOR in output
    assert output.endswith(main.RESET + main.SHOW_CURSOR + "\n")
