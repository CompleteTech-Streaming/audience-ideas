"""Tests for a fox reading a book by a frozen waterfall."""

from __future__ import annotations

import io
import re
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import pytest

import main

ANSI_RE = re.compile(r"\033\[[0-9;?]*[A-Za-z]")
SCRIPT_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_once_cli_output_and_dimensions() -> None:
    """--once prints one colored frame <= 60x18 and finishes within 2 seconds."""
    start = time.monotonic()
    result = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    elapsed = time.monotonic() - start

    assert result.returncode == 0
    assert elapsed < 2.0
    assert "\033[38;5;" in result.stdout

    lines = result.stdout.splitlines()
    assert 1 <= len(lines) <= main.HEIGHT
    for line in lines:
        assert len(strip_ansi(line)) <= main.WIDTH


@pytest.mark.parametrize("tick", [0, 5, 22, 27, 28, 29, 30])
def test_render_frame_dimensions_across_ticks(tick: int) -> None:
    """Animated frames stay within 60x18 across blink, tail, and page-turn ticks."""
    lines = main.render_frame(tick=tick, once=False)
    assert len(lines) == main.HEIGHT
    for line in lines:
        assert len(strip_ansi(line)) <= main.WIDTH


def test_canvas_ignores_out_of_bounds_writes() -> None:
    """Canvas.put safely ignores out-of-bounds coordinates."""
    canvas = main.Canvas(width=10, height=5)
    canvas.put(-1, 0, "X", 255)
    canvas.put(0, -1, "X", 255)
    canvas.put(10, 0, "X", 255)
    canvas.put(0, 5, "X", 255)
    canvas.put(2, 2, "A", 208)

    rendered = canvas.render()
    assert len(rendered) == 5
    for row in rendered:
        assert len(strip_ansi(row)) == 10
    assert "A" in strip_ansi(rendered[2])
    assert "X" not in "".join(strip_ansi(r) for r in rendered)


def test_run_animation_restores_terminal_on_ctrl_c() -> None:
    """Ctrl+C (KeyboardInterrupt) exits cleanly and restores cursor and colors."""
    fake_out = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", fake_out),
        mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        main.run_animation(fps=60.0)

    output = fake_out.getvalue()
    assert main.HIDE_CURSOR in output
    assert output.endswith(main.RESET + main.SHOW_CURSOR + "\n")


def test_parse_args() -> None:
    """parse_args handles default, --once, and rejects unknown flags."""
    assert main.parse_args([]).once is False
    assert main.parse_args(["--once"]).once is True
    with pytest.raises(SystemExit):
        main.parse_args(["--unknown-flag"])
