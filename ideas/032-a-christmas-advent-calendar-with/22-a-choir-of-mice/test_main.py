"""Tests for Door 22: A choir of mice with a tiny conductor."""

from __future__ import annotations

import io
import re
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_once_cli_output_fits_60x18_and_has_color() -> None:
    """Running main.py --once exits fast, uses ANSI color, and fits 60x18."""
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0
    assert "\033[" in proc.stdout

    lines = proc.stdout.splitlines()
    assert len(lines) == 18
    for line in lines:
        visible = strip_ansi(line)
        assert len(visible) <= 60


def test_canvas_clips_out_of_bounds_writes() -> None:
    """Canvas.put ignores out-of-bounds coordinates without crashing."""
    canvas = main.Canvas(width=10, height=4)
    canvas.put(-2, 0, "ABCDE", main.RED)
    canvas.put(8, 3, "XYZ", main.GREEN)
    canvas.put(0, -1, "HIDDEN", main.YELLOW)
    canvas.put(0, 4, "HIDDEN", main.YELLOW)

    rendered = canvas.render()
    plain_lines = strip_ansi(rendered).splitlines()
    assert len(plain_lines) == 4
    assert plain_lines[0].startswith("CDE")
    assert plain_lines[3].endswith("XY")
    assert "HIDDEN" not in rendered


def test_render_frame_cycles_frames_within_bounds() -> None:
    """Multiple animation frames render cleanly within 60x18."""
    frames = [main.render_frame(i) for i in range(16)]
    assert len(set(frames)) > 1

    for frame_text in frames:
        lines = frame_text.splitlines()
        assert len(lines) == 18
        for line in lines:
            assert len(strip_ansi(line)) == 60


def test_run_animation_exits_cleanly_on_keyboard_interrupt() -> None:
    """KeyboardInterrupt exits cleanly and restores cursor and color state."""
    buf = io.StringIO()
    with patch.object(sys, "stdout", buf), patch.object(
        main.time, "sleep", side_effect=KeyboardInterrupt
    ):
        main.run_animation(delay=0.01)

    output = buf.getvalue()
    assert "\033[?25l" in output
    assert "\033[?25h" in output
    assert output.endswith("\033[0m\033[?25h\n")
