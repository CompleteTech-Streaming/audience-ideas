"""Tests for the swaying candy cane forest terminal animation."""

from __future__ import annotations

import io
import re
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

import main as cane_main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_frame_dimensions_across_times() -> None:
    """Every frame must fit within 60 columns by 18 rows."""
    for t in (0.0, 0.6, 1.7, 3.14, 12.5, 42.0):
        frame = cane_main.render_frame(t)
        lines = frame.splitlines()
        assert len(lines) == cane_main.HEIGHT == 18
        for line in lines:
            visible = strip_ansi(line)
            assert len(visible) == cane_main.WIDTH == 60
            assert line.endswith(cane_main.RESET)


def test_frame_has_ansi_colors_and_animates() -> None:
    """Frames should contain ANSI 256-color codes and change over time."""
    f1 = cane_main.render_frame(0.0)
    f2 = cane_main.render_frame(1.5)
    assert "\x1b[38;5;" in f1
    assert f1 != f2


def test_canvas_ignores_out_of_bounds() -> None:
    """Out-of-bounds writes must not raise or alter canvas size."""
    canvas = cane_main.Canvas(10, 5)
    canvas.set_cell(-1, 0, "X", 196)
    canvas.set_cell(10, 0, "X", 196)
    canvas.set_cell(0, -1, "X", 196)
    canvas.set_cell(0, 5, "X", 196)
    rendered = canvas.render()
    lines = rendered.splitlines()
    assert len(lines) == 5
    assert all(strip_ansi(line) == " " * 10 for line in lines)


def test_snow_height_within_canvas() -> None:
    """Snow ground height stays near the bottom of the 18-row canvas."""
    for x in range(cane_main.WIDTH):
        y = cane_main.snow_height_at(x)
        assert 12 <= y < cane_main.HEIGHT - 1


def test_main_once_cli_output() -> None:
    """main.py --once prints a single 60x18 colored picture and exits 0."""
    script = Path(__file__).resolve().with_name("main.py")
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    elapsed = time.monotonic() - start
    assert proc.returncode == 0
    assert elapsed < 2.0
    assert "\x1b[38;5;" in proc.stdout
    lines = proc.stdout.splitlines()
    assert len(lines) == 18
    assert all(len(strip_ansi(line)) <= 60 for line in lines)


def test_run_animation_handles_ctrl_c_cleanly() -> None:
    """Ctrl+C stops the animation loop and restores the terminal cursor."""
    buf = io.StringIO()
    with (
        patch.object(sys, "stdout", buf),
        patch.object(cane_main.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        cane_main.run_animation()
    out = buf.getvalue()
    assert "\x1b[?25l" in out
    assert "\x1b[?25h" in out
    assert cane_main.RESET in out
