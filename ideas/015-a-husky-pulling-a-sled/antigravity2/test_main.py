"""Tests for the husky pulling a sled terminal animation."""

from __future__ import annotations

import io
import re
import signal
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import pytest

import main as app

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_once_cli_returns_colored_60x18_within_two_seconds() -> None:
    """Running --once via subprocess prints a colored <=60x18 frame quickly."""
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
    assert "\033[" in proc.stdout

    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= app.HEIGHT
    for line in lines:
        assert len(strip_ansi(line)) <= app.WIDTH


def test_render_frame_dimensions_across_animation_cycle() -> None:
    """All frames across multiple cycles stay within 60x18 visible bounds."""
    for frame in list(range(24)) + [100, 999]:
        rendered = app.render_frame(frame)
        assert "\033[" in rendered
        lines = rendered.splitlines()
        assert len(lines) == app.HEIGHT
        for line in lines:
            assert len(strip_ansi(line)) == app.WIDTH


def test_frames_animate_over_time() -> None:
    """Successive frames differ as the husky runs and pine trees scroll."""
    f0 = strip_ansi(app.render_frame(0))
    f1 = strip_ansi(app.render_frame(1))
    f2 = strip_ansi(app.render_frame(2))
    assert f0 != f1
    assert f1 != f2


def test_canvas_out_of_bounds_is_ignored() -> None:
    """Drawing outside canvas bounds does not raise or corrupt the grid."""
    canvas = app.Canvas(10, 4)
    canvas.put(-1, 0, "X")
    canvas.put(10, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(0, 4, "X")
    canvas.put_text(-3, 1, "HELLO")
    canvas.put_text(8, 2, "WORLD")
    canvas.put_text(0, 99, "NOPE")

    lines = strip_ansi(canvas.render()).splitlines()
    assert len(lines) == 4
    assert lines[0] == " " * 10
    assert lines[1] == "LO" + " " * 8
    assert lines[2] == " " * 8 + "WO"


def test_run_animation_keyboard_interrupt_restores_terminal() -> None:
    """Ctrl+C / KeyboardInterrupt exits cleanly and restores cursor and color."""
    buf = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", buf),
        mock.patch.object(app.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        app.run_animation(max_frames=10, delay=0.01)

    output = buf.getvalue()
    assert app.HIDE_CURSOR in output
    assert output.endswith(app.RESET + app.SHOW_CURSOR + "\n")


def test_run_animation_sigint_handler_stops_cleanly() -> None:
    """Receiving SIGINT stops the loop cleanly and restores the prior handler."""
    buf = io.StringIO()
    prev_handler = signal.getsignal(signal.SIGINT)

    def _trigger_sigint(_delay: float) -> None:
        handler = signal.getsignal(signal.SIGINT)
        assert callable(handler)
        handler(signal.SIGINT, None)

    with (
        mock.patch.object(sys, "stdout", buf),
        mock.patch.object(app.time, "sleep", side_effect=_trigger_sigint),
    ):
        app.run_animation(max_frames=10, delay=0.01)

    assert signal.getsignal(signal.SIGINT) is prev_handler
    assert buf.getvalue().endswith(app.RESET + app.SHOW_CURSOR + "\n")


def test_unknown_cli_flag_exits_with_error() -> None:
    """Unknown CLI arguments are rejected by argparse."""
    with pytest.raises(SystemExit) as exc_info:
        app.main(["--invalid-flag"])
    assert exc_info.value.code != 0
