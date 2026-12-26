"""Tests for the Frozen Harbour terminal animation."""

from __future__ import annotations

import io
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import main

SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def test_canvas_clipping_and_dimensions() -> None:
    """Out-of-bounds writes are safely clipped and grid stays 60x18."""
    canvas = main.Canvas()
    canvas.put(-1, 0, "X")
    canvas.put(main.WIDTH, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(0, main.HEIGHT, "X")
    canvas.put(5, 5, "AB")  # ignored since len != 1
    canvas.text(main.WIDTH - 2, 0, "HELLO", main.FG_SNOW)

    rendered = canvas.render()
    lines = rendered.splitlines()
    assert len(lines) == main.HEIGHT
    for line in lines:
        assert len(main.strip_ansi(line)) == main.WIDTH
    assert main.strip_ansi(lines[0]).endswith("HE")


def test_render_frame_dimensions_and_animation() -> None:
    """Rendered frames fit 60x18, include colour, and animate across frames."""
    frames = [main.render_frame(i, once=False) for i in range(6)]
    assert len(set(frames)) > 1

    for frame in frames:
        assert "\x1b[" in frame
        lines = frame.splitlines()
        assert len(lines) <= main.HEIGHT
        for line in lines:
            assert len(main.strip_ansi(line)) <= main.WIDTH


def test_parse_args_and_main_once() -> None:
    """parse_args and main(['--once']) behave as expected."""
    assert main.parse_args([]).once is False
    assert main.parse_args(["--once"]).once is True

    buf = io.StringIO()
    with mock.patch.object(sys, "stdout", buf):
        rc = main.main(["--once"])
    assert rc == 0
    out = buf.getvalue()
    assert "\x1b[" in out
    lines = out.rstrip("\n").splitlines()
    assert len(lines) <= main.HEIGHT
    assert all(len(main.strip_ansi(line)) <= main.WIDTH for line in lines)


def test_run_animation_exits_cleanly_on_ctrl_c() -> None:
    """Ctrl+C (KeyboardInterrupt) stops the loop and restores terminal state."""
    buf = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", buf),
        mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        main.run_animation(fps=10.0)

    out = buf.getvalue()
    assert main.ALT_SCREEN_ON in out
    assert main.HIDE_CURSOR in out
    assert out.endswith(main.RESET + main.SHOW_CURSOR + main.ALT_SCREEN_OFF)


def test_cli_once_subprocess() -> None:
    """Running main.py --once via CLI prints a coloured <=60x18 frame quickly."""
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
    assert "\x1b[" in proc.stdout

    lines = proc.stdout.rstrip("\n").splitlines()
    assert 1 <= len(lines) <= main.HEIGHT
    for line in lines:
        assert len(main.strip_ansi(line)) <= main.WIDTH
