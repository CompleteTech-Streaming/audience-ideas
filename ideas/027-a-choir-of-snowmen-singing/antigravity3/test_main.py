"""Tests for the snowman choir terminal program."""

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


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_once_cli_output_and_dimensions() -> None:
    """Running --once prints a coloured <=60x18 picture and exits within 2s."""
    script = Path(__file__).with_name("main.py")
    start = time.monotonic()
    result = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    elapsed = time.monotonic() - start

    assert result.returncode == 0
    assert elapsed < 2.0
    assert "\033[" in result.stdout
    assert main.RESET in result.stdout

    lines = result.stdout.rstrip("\n").splitlines()
    assert len(lines) == main.HEIGHT
    for line in lines:
        plain = strip_ansi(line)
        assert len(plain) <= main.WIDTH


def test_render_frame_stays_within_bounds_and_animates() -> None:
    """Rendered frames fit in 60x18 and change across animation steps."""
    frames = [main.render_frame(i, use_color=True) for i in range(0, 60, 5)]
    assert len(set(frames)) > 1

    for frame_text in frames:
        lines = frame_text.splitlines()
        assert len(lines) == main.HEIGHT
        for line in lines:
            assert len(strip_ansi(line)) <= main.WIDTH


def test_canvas_clips_out_of_bounds_writes() -> None:
    """Canvas ignores out-of-bounds coordinates and empty characters."""
    canvas = main.Canvas(width=10, height=4)
    canvas.set_char(-1, 0, "X", main.BRIGHT_RED)
    canvas.set_char(10, 0, "X", main.BRIGHT_RED)
    canvas.set_char(0, -1, "X", main.BRIGHT_RED)
    canvas.set_char(0, 4, "X", main.BRIGHT_RED)
    canvas.set_char(0, 0, "", main.BRIGHT_RED)
    canvas.draw_text(8, 1, "HELLO", main.BRIGHT_GREEN)

    plain_lines = canvas.render(use_color=False).splitlines()
    assert len(plain_lines) == 4
    assert all(len(line) == 10 for line in plain_lines)
    assert plain_lines[1].endswith("HE")


def test_parse_args_and_invalid_flag() -> None:
    """CLI parser supports --once and rejects unknown flags."""
    assert main.parse_args([]).once is False
    assert main.parse_args(["--once"]).once is True
    with pytest.raises(SystemExit):
        main.parse_args(["--unknown-flag"])


def test_run_animation_exits_cleanly_on_keyboard_interrupt() -> None:
    """Animation loop restores cursor and colour on KeyboardInterrupt."""
    fake_out = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", fake_out),
        mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        code = main.run_animation(fps=10.0)

    assert code == 0
    output = fake_out.getvalue()
    assert main.HIDE_CURSOR in output
    assert output.endswith(main.RESET + main.SHOW_CURSOR + "\n")
