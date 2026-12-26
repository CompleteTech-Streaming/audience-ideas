"""Tests for Three candles in a window with a cat's silhouette behind."""

from __future__ import annotations

import io
import re
import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
MAIN_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_cli_once_bounds_and_colour() -> None:
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0
    assert "\x1b[" in proc.stdout

    plain_lines = strip_ansi(proc.stdout).splitlines()
    assert 1 <= len(plain_lines) <= 18
    for line in plain_lines:
        assert len(line) <= 60


def test_render_frame_across_animation_cycle() -> None:
    for tick in range(45):
        frame = main.render_frame(tick, show_hint=(tick % 2 == 0))
        plain_lines = strip_ansi(frame).splitlines()
        assert len(plain_lines) == main.HEIGHT <= 18
        for line in plain_lines:
            assert len(line) == main.WIDTH <= 60


def test_show_hint_toggle() -> None:
    with_hint = strip_ansi(main.render_frame(0, show_hint=True))
    without_hint = strip_ansi(main.render_frame(0, show_hint=False))
    assert "[Ctrl+C to quit]" in with_hint
    assert "[Ctrl+C to quit]" not in without_hint


def test_canvas_out_of_bounds_is_safe() -> None:
    canvas = main.Canvas(width=10, height=5)
    canvas.put(-5, -2, "X", fg=220)
    canvas.put(100, 100, "X", fg=220)
    canvas.put_text(8, 2, "HELLO", fg=220)
    canvas.fill_rect(-3, -3, 20, 20, ch=".", bg=17)

    plain_lines = strip_ansi(canvas.render()).splitlines()
    assert len(plain_lines) == 5
    assert all(len(line) == 10 for line in plain_lines)


def test_run_animation_restores_terminal_on_keyboard_interrupt() -> None:
    buf = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", buf),
        mock.patch("main.time.sleep", side_effect=KeyboardInterrupt),
    ):
        main.run_animation(fps=10.0)

    out = buf.getvalue()
    assert main.ALT_SCREEN_ON in out
    assert main.HIDE_CURSOR in out
    assert out.endswith(main.RESET + main.SHOW_CURSOR + main.ALT_SCREEN_OFF)


def test_invalid_cli_argument_exits_nonzero() -> None:
    with pytest.raises(SystemExit) as exc_info:
        main.main(["--unknown-flag"])
    assert exc_info.value.code != 0
