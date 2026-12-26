"""Tests for 07-a-star-that-rises."""

from __future__ import annotations

import io
import re
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")
SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_render_frame_dimensions_and_ansi() -> None:
    """Every frame fits within 60x18 and contains ANSI color codes."""
    for frame in (0, 20, 50, main.HERO_FRAME, 120, 159, 160, 320):
        lines = main.render_frame(frame)
        assert len(lines) == main.HEIGHT
        for line in lines:
            assert "\x1b[" in line
            visible = strip_ansi(line)
            assert len(visible) == main.WIDTH


def test_star_position_rises_and_cycles() -> None:
    """The star starts low behind the hills, rises to zenith, and cycles."""
    _, y_start, glow_start = main._star_position(0)
    _, y_mid, glow_mid = main._star_position(45)
    _, y_peak, glow_peak = main._star_position(main.HERO_FRAME)

    assert y_start > y_mid > y_peak
    assert glow_peak > glow_start
    assert main._star_position(0) == main._star_position(160)


def test_canvas_ignores_out_of_bounds() -> None:
    """Canvas.set silently ignores coordinates outside bounds."""
    canvas = main.Canvas(10, 5)
    canvas.set(-1, 0, "X", fg=220)
    canvas.set(10, 0, "X", fg=220)
    canvas.set(0, -1, "X", fg=220)
    canvas.set(0, 5, "X", fg=220)
    lines = canvas.render_lines()
    assert len(lines) == 5
    for line in lines:
        assert "X" not in strip_ansi(line)


def test_cli_once_runs_and_fits_terminal() -> None:
    """Running main.py --once exits quickly with a <=60x18 colored picture."""
    result = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    output_lines = result.stdout.splitlines()
    assert 1 <= len(output_lines) <= main.HEIGHT
    assert "\x1b[" in result.stdout
    for line in output_lines:
        assert len(strip_ansi(line)) <= main.WIDTH


def test_run_animation_handles_keyboard_interrupt() -> None:
    """Animation restores cursor and exits cleanly on KeyboardInterrupt."""
    buf = io.StringIO()
    with (
        patch.object(sys, "stdout", buf),
        patch.object(main.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        main.run_animation(fps=60.0)

    rendered = buf.getvalue()
    assert main.HIDE_CURSOR in rendered
    assert main.SHOW_CURSOR in rendered
    assert rendered.endswith(main.RESET + main.SHOW_CURSOR + "\n")
