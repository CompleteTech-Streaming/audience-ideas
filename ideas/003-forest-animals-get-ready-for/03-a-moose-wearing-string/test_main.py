"""Tests for the moose wearing string lights on its antlers."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from unittest import mock

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_frame_dimensions_within_bounds() -> None:
    """Every rendered frame fits within 60 columns by 18 rows."""
    for tick in (0, 1, 5, 19, 42):
        frame = main.render_frame(tick)
        plain = strip_ansi(frame)
        lines = plain.splitlines()
        assert len(lines) <= 18, f"tick {tick} has {len(lines)} lines"
        for idx, line in enumerate(lines):
            assert len(line) <= 60, f"tick {tick} line {idx} has width {len(line)}"


def test_render_frame_uses_ansi_colors() -> None:
    """Rendered output includes ANSI color codes and resets."""
    frame = main.render_frame(0)
    assert "\033[" in frame
    assert main.RESET in frame


def test_animation_twinkles_across_ticks() -> None:
    """Consecutive ticks produce different frames as lights and snow animate."""
    frame0 = main.render_frame(0)
    frame1 = main.render_frame(1)
    assert frame0 != frame1


def test_blink_and_breath_ticks() -> None:
    """Eye blink on tick 19 and breath puff on tick 1/3 do not crash or overflow."""
    for tick in (1, 3, 19):
        plain = strip_ansi(main.render_frame(tick))
        assert len(plain.splitlines()) == 18


def test_once_cli_subprocess() -> None:
    """Running main.py --once exits 0 within 2 seconds with a 60x18 colored picture."""
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0
    assert "\033[" in proc.stdout
    plain_lines = strip_ansi(proc.stdout).splitlines()
    assert 1 <= len(plain_lines) <= 18
    assert all(len(line) <= 60 for line in plain_lines)


def test_run_animation_handles_keyboard_interrupt() -> None:
    """Ctrl+C (KeyboardInterrupt) exits cleanly and restores cursor and colors."""
    with mock.patch("main.time.sleep", side_effect=KeyboardInterrupt):
        with mock.patch("sys.stdout.write") as mock_write:
            exit_code = main.main([])
    assert exit_code == 0
    written = "".join(call.args[0] for call in mock_write.call_args_list)
    assert main.HIDE_CURSOR in written
    assert main.SHOW_CURSOR in written
    assert main.RESET in written
