"""Tests for the candlelit teacup mice animation."""

from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest

import main


SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def test_canvas_clipping_and_visible_len() -> None:
    canvas = main.Canvas(width=10, height=3)
    canvas.put(-2, 0, "abcdef", main.C_TEXT)
    canvas.put(8, 1, "12345", main.C_MOUSE)
    canvas.put(0, -1, "ignored")
    canvas.put(0, 3, "ignored")

    lines = canvas.render()
    assert len(lines) == 3
    assert main.strip_ansi(lines[0]) == "cdef"
    assert main.strip_ansi(lines[1]) == "        12"
    assert main.strip_ansi(lines[2]) == ""
    for line in lines:
        assert main.visible_len(line) <= 10


def test_render_frame_bounds_and_animation() -> None:
    frames = [main.render_frame(tick) for tick in range(16)]
    for lines in frames:
        assert len(lines) == main.HEIGHT
        assert len(lines) <= 18
        for line in lines:
            assert main.visible_len(line) <= 60

    joined_0 = "\n".join(frames[0])
    joined_1 = "\n".join(frames[1])
    joined_11 = "\n".join(frames[11])

    assert "\x1b[" in joined_0
    assert joined_0 != joined_1  # flame / halo animates
    assert "^.^" in main.strip_ansi(joined_11)  # mice blink on tick 11


def test_once_cli_outputs_coloured_picture_within_bounds() -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert result.returncode == 0
    assert "\x1b[" in result.stdout

    lines = result.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert main.visible_len(line) <= 60

    plain = main.strip_ansi(result.stdout)
    assert "Candlelit Teacup" in plain
    assert "•.•" in plain


def test_invalid_cli_argument_fails() -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--not-a-flag"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert result.returncode != 0


def test_run_animation_restores_cursor_on_interrupt() -> None:
    buf = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", buf),
        mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        main.run_animation(fps=5.0)

    output = buf.getvalue()
    assert main.HIDE_CURSOR in output
    assert main.SHOW_CURSOR in output
    assert output.endswith(main.RESET + main.SHOW_CURSOR + "\n")
