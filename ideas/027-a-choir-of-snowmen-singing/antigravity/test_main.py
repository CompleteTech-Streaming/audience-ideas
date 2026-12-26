"""Tests for the singing snowmen choir terminal animation."""

from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import pytest

import main as choir

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_render_frame_dimensions_and_colors() -> None:
    """Every rendered frame fits within 60x18 visible cells and uses ANSI color."""
    for frame in range(0, 32, 3):
        out = choir.render_frame(frame)
        assert "\x1b[38;5;" in out
        lines = out.split("\n")
        assert len(lines) == choir.HEIGHT
        for line in lines:
            visible = strip_ansi(line)
            assert len(visible) <= choir.WIDTH


def test_frames_animate_over_time() -> None:
    """Consecutive frames differ as snow falls, notes rise, and mouths sing."""
    f0 = strip_ansi(choir.render_frame(0))
    f1 = strip_ansi(choir.render_frame(1))
    f25 = strip_ansi(choir.render_frame(25))
    assert f0 != f1
    assert f0 != f25


def test_canvas_bounds_safety() -> None:
    """Out-of-bounds writes and non-single-char puts do not raise."""
    canvas = choir.Canvas(10, 5)
    canvas.put(-1, 0, "X", 255)
    canvas.put(10, 0, "X", 255)
    canvas.put(0, -1, "X", 255)
    canvas.put(0, 5, "X", 255)
    canvas.put(0, 0, "XX", 255)
    canvas.set_bg(-5, 99, 17)
    rendered = strip_ansi(canvas.render())
    assert len(rendered.split("\n")) == 5
    assert rendered.split("\n")[0] == " " * 10


def test_parse_args_and_invalid_fps() -> None:
    """CLI argument parsing handles --once, --fps, and rejects bad flags."""
    args = choir.parse_args(["--once", "--fps", "6.0"])
    assert args.once is True
    assert args.fps == 6.0

    with pytest.raises(SystemExit):
        choir.parse_args(["--unknown-flag"])


def test_once_cli_subprocess() -> None:
    """Running main.py --once prints a <=60x18 colored picture within 2 seconds."""
    script = Path(__file__).with_name("main.py")
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    elapsed = time.monotonic() - start
    assert proc.returncode == 0
    assert elapsed < 2.0
    assert "\x1b[38;5;" in proc.stdout
    lines = proc.stdout.rstrip("\n").split("\n")
    assert len(lines) <= 18
    assert all(len(strip_ansi(line)) <= 60 for line in lines)


def test_run_animation_exits_cleanly_on_keyboard_interrupt() -> None:
    """KeyboardInterrupt stops the animation loop and restores the cursor."""
    with mock.patch.object(choir.time, "sleep", side_effect=KeyboardInterrupt):
        with mock.patch("sys.stdout") as fake_stdout:
            rc = choir.run_animation(fps=10.0)
    assert rc == 0
    written = "".join(call.args[0] for call in fake_stdout.write.call_args_list)
    assert choir.HIDE_CURSOR in written
    assert choir.SHOW_CURSOR in written
    assert choir.RESET in written
