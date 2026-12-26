"""Tests for Penguin Peak Express (ski lift carrying penguins)."""

from __future__ import annotations

import io
import re
import subprocess
import sys
from pathlib import Path
from unittest import mock

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
MAIN_PY = Path(__file__).resolve().parent / "main.py"


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_frame_dimensions_and_ansi_colors() -> None:
    for tick in (0, 5, 12, 37):
        frame = main.render_frame(tick)
        assert "\x1b[" in frame
        lines = frame.split("\n")
        assert len(lines) == main.HEIGHT == 18
        for line in lines:
            visible = strip_ansi(line)
            assert len(visible) <= main.WIDTH
            assert len(visible) == 60


def test_canvas_ignores_out_of_bounds() -> None:
    canvas = main.Canvas(10, 5)
    canvas.set(-1, 0, "X", main.RED)
    canvas.set(10, 0, "X", main.RED)
    canvas.set(0, -1, "X", main.RED)
    canvas.set(0, 5, "X", main.RED)
    canvas.text(8, 2, "HELLO", main.WHITE)
    rendered = strip_ansi(canvas.render()).split("\n")
    assert len(rendered) == 5
    assert all(len(row) == 10 for row in rendered)
    assert rendered[2].endswith("HE")


def test_cable_clears_mountain_ridge() -> None:
    assert main.cable_y_at(main.CABLE_X0) == main.CABLE_Y0
    assert main.cable_y_at(main.CABLE_X1) == main.CABLE_Y1
    for x in range(main.CABLE_X0 + 2, main.CABLE_X1 - 2):
        cy = main.cable_y_at(x)
        # Chair bottom is at cy + 3; ensure it never intersects MOUNTAIN_Y[x]
        assert cy + 3 < main.MOUNTAIN_Y[x], f"Chair hits mountain at x={x}"


def test_animation_changes_between_ticks() -> None:
    assert main.render_frame(0) != main.render_frame(4)


def test_cli_once_exits_quickly_with_colored_picture() -> None:
    proc = subprocess.run(
        [sys.executable, str(MAIN_PY), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0
    assert "\x1b[" in proc.stdout
    lines = proc.stdout.rstrip("\n").split("\n")
    assert len(lines) <= 18
    assert all(len(strip_ansi(line)) <= 60 for line in lines)
    assert "PENGUIN PEAK EXPRESS" in strip_ansi(proc.stdout)


def test_run_animation_restores_cursor_on_keyboard_interrupt() -> None:
    buf = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", buf),
        mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        main.run_animation(fps=10.0)
    output = buf.getvalue()
    assert "\x1b[?25l" in output
    assert "\x1b[?25h" in output
