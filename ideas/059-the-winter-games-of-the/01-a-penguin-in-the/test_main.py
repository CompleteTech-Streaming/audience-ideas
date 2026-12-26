"""Tests for the penguin ski jump terminal scene."""

from __future__ import annotations

import io
import re
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import pytest

FOLDER = Path(__file__).resolve().parent
MAIN_PATH = FOLDER / "main.py"
if str(FOLDER) not in sys.path:
    sys.path.insert(0, str(FOLDER))

import main  # noqa: E402

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_once_cli_output_dimensions_and_color() -> None:
    """Running `main.py --once` exits 0, uses ANSI color, and fits 60x18."""
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    elapsed = time.monotonic() - start
    assert proc.returncode == 0
    assert elapsed < 2.0
    assert "\x1b[" in proc.stdout

    plain_lines = strip_ansi(proc.stdout).splitlines()
    assert 1 <= len(plain_lines) <= main.HEIGHT
    for line in plain_lines:
        assert len(line) <= main.WIDTH


def test_canvas_clipping_and_reset() -> None:
    """Out-of-bounds writes clip safely and color rendering resets per line."""
    canvas = main.Canvas(width=10, height=4)
    canvas.put(-1, 0, "X", main.FG_BRIGHT_RED)
    canvas.put(10, 0, "Y", main.FG_BRIGHT_RED)
    canvas.put(0, -1, "Z", main.FG_BRIGHT_RED)
    canvas.put(0, 4, "W", main.FG_BRIGHT_RED)
    canvas.text(8, 1, "ABCD", main.FG_BRIGHT_CYAN)

    plain = canvas.render(use_color=False).splitlines()
    assert len(plain) == 4
    assert all(len(row) == 10 for row in plain)
    assert plain[1].endswith("AB")

    colored = canvas.render(use_color=True).splitlines()
    assert colored[1].endswith(main.RESET)


@pytest.mark.parametrize(
    ("frame", "expected_phase"),
    [
        (0, "READY"),
        (20, "IN-RUN"),
        (34, "TAKEOFF"),
        (47, "FLIGHT"),
        (75, "LANDING"),
        (105, "SCORE!"),
        (120, "READY"),
    ],
)
def test_compute_jump_state_phases(frame: int, expected_phase: str) -> None:
    """All animation phases map to valid coordinates and expected labels."""
    x, y, pose, phase, dist = main.compute_jump_state(frame)
    assert phase == expected_phase
    assert 0 <= x < main.WIDTH
    assert 0 <= y < main.HEIGHT
    assert pose in {"ready", "inrun", "flight", "landing", "celebrate"}
    assert dist >= 0.0


@pytest.mark.parametrize("frame", [0, 20, 47, 75, 105])
def test_render_frame_bounds(frame: int) -> None:
    """Every rendered frame fits strictly within 60 columns by 18 rows."""
    rendered = main.render_frame(frame, use_color=True)
    plain_lines = strip_ansi(rendered).splitlines()
    assert len(plain_lines) == main.HEIGHT
    assert all(len(line) == main.WIDTH for line in plain_lines)


def test_run_animation_handles_keyboard_interrupt() -> None:
    """Ctrl+C stops the animation cleanly and restores the terminal cursor."""
    buf = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", buf),
        mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        main.run_animation(fps=16.0)

    output = buf.getvalue()
    assert main.HIDE_CURSOR in output
    assert main.SHOW_CURSOR in output
    assert main.RESET in output
