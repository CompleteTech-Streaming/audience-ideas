"""Tests for the drummer rabbit toy parade terminal program."""

from __future__ import annotations

import io
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

import pytest

import main

SCRIPT_PATH = Path(__file__).with_name("main.py")


def test_once_cli_outputs_coloured_picture_within_bounds() -> None:
    """`main.py --once` prints a coloured picture <= 60x18 and exits quickly."""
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
    assert "\033[" in result.stdout

    plain_lines = main.strip_ansi(result.stdout).splitlines()
    assert 1 <= len(plain_lines) <= 18
    assert all(len(line) <= 60 for line in plain_lines)
    assert "TOYLAND CHRISTMAS PARADE" in plain_lines[0]
    assert "TOY" in result.stdout


@pytest.mark.parametrize("tick", [0, 1, 2, 3, 7, 15, -1])
def test_render_frame_dimensions_across_ticks(tick: int) -> None:
    """Every animation frame fits strictly within 60 columns by 18 rows."""
    frame = main.render_frame(tick)
    assert "\033[" in frame
    plain_lines = main.strip_ansi(frame).splitlines()
    assert len(plain_lines) == main.HEIGHT <= 18
    assert all(len(line) == main.WIDTH <= 60 for line in plain_lines)


def test_animation_frames_differ_across_ticks() -> None:
    """Successive ticks animate the parade rather than repeating a static frame."""
    frames = {main.strip_ansi(main.render_frame(t)) for t in range(4)}
    assert len(frames) == 4


def test_canvas_ignores_out_of_bounds_and_empty_writes() -> None:
    """Canvas clipping prevents IndexError on negative or oversized coordinates."""
    canvas = main.Canvas(width=10, height=4)
    canvas.put(-5, 0, "X", main.RED)
    canvas.put(10, 0, "X", main.RED)
    canvas.put(0, -1, "X", main.RED)
    canvas.put(0, 4, "X", main.RED)
    canvas.put(2, 2, "", main.RED)
    canvas.draw_text(8, 1, "ABCD", main.GREEN)

    plain_lines = main.strip_ansi(canvas.render()).splitlines()
    assert len(plain_lines) == 4
    assert all(len(line) == 10 for line in plain_lines)
    assert plain_lines[1].endswith("AB")


def test_canvas_transparent_draw_preserves_background() -> None:
    """Transparent text drawing does not erase existing background characters."""
    canvas = main.Canvas(width=6, height=1)
    canvas.draw_text(0, 0, "123456", main.WHITE)
    canvas.draw_text(1, 0, "A C", main.YELLOW, transparent=True)
    assert main.strip_ansi(canvas.render()) == "1A3C56"


def test_run_animation_restores_cursor_on_keyboard_interrupt() -> None:
    """Ctrl+C (KeyboardInterrupt) exits cleanly and restores terminal cursor."""
    buf = io.StringIO()
    with patch.object(sys, "stdout", buf), patch.object(
        main.time, "sleep", side_effect=KeyboardInterrupt
    ):
        main.run_animation(delay=0.01)

    output = buf.getvalue()
    assert "\033[?25l" in output
    assert "\033[?25h" in output
    assert main.RESET in output


def test_run_animation_max_frames() -> None:
    """run_animation stops cleanly after max_frames iterations."""
    buf = io.StringIO()
    with patch.object(sys, "stdout", buf), patch.object(main.time, "sleep"):
        main.run_animation(delay=0.0, max_frames=2)

    output = buf.getvalue()
    assert output.count("\033[H") == 2
    assert "\033[?25h" in output


def test_unknown_flag_exits_nonzero() -> None:
    """Unknown CLI arguments fail cleanly via argparse."""
    with pytest.raises(SystemExit) as exc_info:
        main.main(["--invalid-flag"])
    assert exc_info.value.code != 0
