"""Tests for the snowman melting and rebuilding terminal animation."""

from __future__ import annotations

import io
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import main

HERE = Path(__file__).resolve().parent


def test_all_cycle_frames_fit_60x18() -> None:
    """Every frame in the full animation cycle must be 18 lines of <= 60 visible chars."""
    for frame in range(64):
        lines = main.render_frame(frame)
        assert len(lines) == main.HEIGHT, f"frame {frame} has {len(lines)} lines"
        for idx, line in enumerate(lines):
            vis = main.visible_len(line)
            assert vis <= main.WIDTH, f"frame {frame} line {idx} width {vis} > {main.WIDTH}"
            assert vis == main.WIDTH, f"frame {frame} line {idx} width {vis} != {main.WIDTH}"


def test_frames_include_ansi_colors() -> None:
    """Rendered frames must include ANSI color codes."""
    joined = "\n".join(main.render_once_lines())
    assert "\x1b[" in joined


def test_canvas_clips_out_of_bounds() -> None:
    """Drawing outside canvas bounds should clip safely without raising."""
    canvas = main.Canvas(width=10, height=4)
    canvas.put(-3, 0, "hello", main.C_SNOW)
    canvas.put(8, 3, "world", main.C_SNOW)
    canvas.put(0, -1, "top", main.C_SNOW)
    canvas.put(0, 10, "bottom", main.C_SNOW)
    canvas.put_sprite(-1, -1, [("abc", main.C_SNOW), ("def", main.C_SNOW)])
    rows = canvas.render_rows()
    assert len(rows) == 4
    for row in rows:
        assert main.visible_len(row) == 10


def test_once_cli_subprocess() -> None:
    """Running main.py --once prints a colored <=60x18 picture and exits quickly."""
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(HERE / "main.py"), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=True,
    )
    elapsed = time.monotonic() - start
    assert elapsed < 2.0
    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= main.HEIGHT
    assert "\x1b[" in proc.stdout
    for idx, line in enumerate(lines):
        assert main.visible_len(line) <= main.WIDTH, f"line {idx} exceeded {main.WIDTH} cols"


def test_animation_handles_keyboard_interrupt_cleanly() -> None:
    """run_animation restores cursor and exits cleanly on KeyboardInterrupt."""
    buf = io.StringIO()
    with mock.patch.object(sys, "stdout", buf):
        with mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt):
            main.run_animation(fps=10.0)
    output = buf.getvalue()
    assert "\x1b[?25l" in output
    assert "\x1b[?25h" in output
