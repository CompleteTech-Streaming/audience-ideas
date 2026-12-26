"""Tests for the frozen harbour terminal scene and animation."""

from __future__ import annotations

import io
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import main


def test_frame_dimensions_within_60x18() -> None:
    """Every rendered frame fits strictly within 60 columns by 18 rows."""
    for tick in range(12):
        for use_color in (False, True):
            frame = main.render_frame(tick=tick, use_color=use_color)
            lines = frame.splitlines()
            assert len(lines) == main.HEIGHT == 18
            for line in lines:
                visible = main.strip_ansi(line)
                assert len(visible) <= main.WIDTH == 60


def test_color_and_plain_modes() -> None:
    """Color mode emits ANSI escapes; plain mode does not."""
    colored = main.render_frame(tick=1, use_color=True)
    plain = main.render_frame(tick=1, use_color=False)
    assert "\x1b[" in colored
    assert "\x1b[" not in plain


def test_animation_updates_across_ticks() -> None:
    """Consecutive ticks produce distinct frames as lights, beam, and snow move."""
    frames = [main.render_frame(tick=t, use_color=True) for t in range(6)]
    assert len(set(frames)) >= 4


def test_canvas_clips_out_of_bounds_and_invalid_chars() -> None:
    """Canvas safely ignores out-of-bounds writes and multi-character puts."""
    c = main.Canvas(width=10, height=4)
    c.put(-1, 0, "X")
    c.put(10, 0, "X")
    c.put(0, -1, "X")
    c.put(0, 4, "X")
    c.put(2, 2, "AB")
    c.text(8, 1, "HELLO")
    lines = c.render(use_color=False).splitlines()
    assert len(lines) == 4
    assert all(len(line) == 10 for line in lines)
    assert lines[1].endswith("HE")
    assert lines[2][2] == " "


def test_once_cli_subprocess() -> None:
    """Running main.py --once prints a 60x18 colored picture and exits quickly."""
    script = Path(__file__).resolve().with_name("main.py")
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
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
    assert len(lines) == 18
    assert all(len(main.strip_ansi(line)) <= 60 for line in lines)


def test_keyboard_interrupt_exits_cleanly() -> None:
    """Ctrl+C during animation exits with code 0 and restores cursor."""
    buf = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", buf),
        mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        rc = main.main([])
    output = buf.getvalue()
    assert rc == 0
    assert main.HIDE_CURSOR in output
    assert main.SHOW_CURSOR in output
    assert main.RESET in output
