"""Tests for the speed-skating squirrel terminal scene."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import main

SCRIPT_PATH = Path(__file__).with_name("main.py")


def test_render_frame_dimensions_and_colors() -> None:
    """Every frame fits within 60x18 and includes ANSI color codes."""
    for tick in (0, 1, 2, 3, 12, 39, 40, 55, 79, 80, 165):
        lines = main.render_frame(tick)
        assert len(lines) == main.HEIGHT
        assert len(lines) <= 18
        for line in lines:
            assert main.visible_len(line) <= main.WIDTH
        joined = "\n".join(lines)
        assert "\033[" in joined
        assert "#10" in main.ANSI_RE.sub("", joined)
        assert "SPEED SKATING" in main.ANSI_RE.sub("", joined)


def test_squirrel_frames_uniform_size() -> None:
    """All sprite frames have 6 rows of 26 visible characters."""
    assert len(main.SQUIRREL_FRAMES) == 4
    for frame in main.SQUIRREL_FRAMES:
        assert len(frame) == 6
        for row in frame:
            assert len(row) == 26


def test_pad_line_truncates_with_ansi() -> None:
    """Long ANSI strings are truncated to WIDTH visible chars and reset."""
    long_text = main.C_TITLE + ("A" * 80) + main.RESET
    padded = main.pad_line(long_text, 60)
    assert main.visible_len(padded) == 60
    assert padded.endswith(main.RESET)


def test_scroll_pattern_handles_empty_and_offsets() -> None:
    """Scrolling handles empty strings and arbitrary offsets."""
    assert main._scroll_pattern("", 5, 10) == " " * 10
    assert main._scroll_pattern("ABC", 0, 7) == "ABCABCA"
    assert main._scroll_pattern("ABC", 4, 5) == "BCABC"


def test_cli_once_runs_fast_and_fits_terminal() -> None:
    """Running main.py --once exits cleanly within 2s and fits 60x18."""
    result = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert result.returncode == 0
    lines = result.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    assert "\033[" in result.stdout
    for line in lines:
        assert main.visible_len(line) <= 60
