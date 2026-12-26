"""Tests for the Christmas market carousel."""

from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences so visible terminal geometry can be checked."""
    return ANSI_RE.sub("", text)


def test_frame_dimensions_within_60x18() -> None:
    """Every rendered frame must fit within 60 columns by 18 rows."""
    for tick in range(0, 40, 3):
        frame = main.render_frame(tick)
        lines = frame.split("\n")
        assert len(lines) == 18, f"Expected 18 rows at tick={tick}, got {len(lines)}"
        for row_idx, line in enumerate(lines):
            visible = strip_ansi(line)
            assert len(visible) <= 60, (
                f"Row {row_idx} at tick={tick} exceeded 60 cols: {len(visible)}"
            )


def test_canvas_clips_out_of_bounds_writes() -> None:
    """Canvas.put and put_str must safely ignore coordinates outside 60x18."""
    canvas = main.Canvas(10, 5)
    canvas.put(-1, 0, "X")
    canvas.put(10, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(0, 5, "X")
    canvas.put_str(8, 2, "HELLO")
    rendered = strip_ansi(canvas.render()).split("\n")
    assert len(rendered) == 5
    assert all(len(row) == 10 for row in rendered)
    assert rendered[2].endswith("HE")


def test_animation_frames_advance() -> None:
    """Successive ticks should animate the carousel and snowflakes."""
    f0 = strip_ansi(main.render_frame(0))
    f1 = strip_ansi(main.render_frame(3))
    assert f0 != f1


def test_once_cli_outputs_colored_60x18_within_2s() -> None:
    """--once must print one colored picture <= 60x18 and exit within 2 seconds."""
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    elapsed = time.monotonic() - start
    assert proc.returncode == 0
    assert elapsed < 2.0
    assert "\x1b[" in proc.stdout, "Expected ANSI colour codes in --once output"

    lines = proc.stdout.rstrip("\n").split("\n")
    assert len(lines) <= 18
    for line in lines:
        assert len(strip_ansi(line)) <= 60
