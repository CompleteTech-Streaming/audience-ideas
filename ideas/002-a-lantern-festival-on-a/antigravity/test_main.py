"""Tests for the 60x18 lantern festival on a frozen lake program."""

from __future__ import annotations

import io
import re
import subprocess
import sys
import time
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import pytest

import main as app

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT_PATH = Path(__file__).resolve().with_name("main.py")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_canvas_clips_out_of_bounds_and_renders_exact_size() -> None:
    canvas = app.Canvas(width=10, height=4)
    canvas.put(-1, 0, "X", fg=220)
    canvas.put(10, 0, "Y", fg=220)
    canvas.put(0, -1, "Z", fg=220)
    canvas.put(0, 4, "W", fg=220)
    canvas.put_text(8, 2, "HELLO", fg=195)

    lines = canvas.render_lines()
    assert len(lines) == 4
    plain = [strip_ansi(line) for line in lines]
    assert all(len(row) == 10 for row in plain)
    assert plain[2].endswith("HE")
    assert all(line.endswith(app.RESET) for line in lines)


@pytest.mark.parametrize("tick", [-5, 0, 24, 120, 9999])
def test_render_frame_fits_60x18_and_has_ansi_color(tick: int) -> None:
    frame = app.render_frame(tick)
    lines = frame.splitlines()
    assert len(lines) == 18
    for line in lines:
        visible = strip_ansi(line)
        assert len(visible) <= 60
        assert len(visible) == 60
        assert line.endswith(app.RESET)
    assert "\x1b[38;5;" in frame


def test_main_once_prints_colored_60x18_picture() -> None:
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = app.main(["--once"])
    assert rc == 0
    output = buf.getvalue()
    lines = output.splitlines()
    assert len(lines) == 18
    assert all(len(strip_ansi(line)) <= 60 for line in lines)
    assert "\x1b[38;5;" in output


def test_subprocess_once_finishes_within_two_seconds() -> None:
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    elapsed = time.monotonic() - start
    assert proc.returncode == 0
    assert elapsed < 2.0
    lines = proc.stdout.splitlines()
    assert len(lines) == 18
    assert all(len(strip_ansi(line)) <= 60 for line in lines)
    assert "\x1b[38;5;" in proc.stdout


def test_run_animation_exits_cleanly_on_keyboard_interrupt() -> None:
    buf = io.StringIO()
    with (
        redirect_stdout(buf),
        mock.patch.object(app.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        rc = app.run_animation(fps=10.0)

    assert rc == 0
    out = buf.getvalue()
    assert app.ALT_SCREEN_ON in out
    assert app.HIDE_CURSOR in out
    assert out.endswith(app.RESET + app.SHOW_CURSOR + app.ALT_SCREEN_OFF)


def test_run_animation_max_frames_restores_terminal() -> None:
    buf = io.StringIO()
    with redirect_stdout(buf), mock.patch.object(app.time, "sleep"):
        rc = app.run_animation(fps=10.0, max_frames=2)

    assert rc == 0
    out = buf.getvalue()
    assert out.endswith(app.RESET + app.SHOW_CURSOR + app.ALT_SCREEN_OFF)


def test_invalid_cli_argument_exits_nonzero() -> None:
    with pytest.raises(SystemExit) as exc_info:
        app.parse_args(["--unknown-flag"])
    assert exc_info.value.code != 0
