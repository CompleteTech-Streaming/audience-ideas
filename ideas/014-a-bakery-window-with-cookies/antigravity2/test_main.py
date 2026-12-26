"""Tests for the dancing-cookie bakery window."""

from __future__ import annotations

import io
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import main


def test_strip_ansi_and_pad_visible() -> None:
    colored = f"{main.FG_RED}abc{main.RESET}"
    assert main.strip_ansi(colored) == "abc"
    assert main.visible_len(colored) == 3
    assert main.visible_len(main.pad_visible(colored, 6)) == 6
    assert main.visible_len(main.pad_visible("", 4)) == 4


def test_render_frame_bounds_and_consistency() -> None:
    frames = [main.render_frame(i) for i in range(16)]
    for idx, lines in enumerate(frames):
        assert 1 <= len(lines) <= 18, f"Frame {idx} has {len(lines)} lines"
        for row_idx, line in enumerate(lines):
            width = main.visible_len(line)
            assert width <= 60, f"Frame {idx} row {row_idx} width {width} > 60"
        # Bordered window rows (0..16) should stay aligned at 60 columns
        for row_idx in range(17):
            assert main.visible_len(lines[row_idx]) == 60

    # Animation should actually change between frames
    assert frames[0] != frames[1]
    assert frames[1] != frames[2]


def test_once_cli_subprocess() -> None:
    script = Path(__file__).resolve().parent / "main.py"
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

    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert main.visible_len(line) <= 60
    assert "SUGAR & SPICE BAKERY" in main.strip_ansi(proc.stdout)


def test_run_animation_ctrl_c_cleans_up() -> None:
    buf = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", buf),
        mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        main.run_animation(delay=0.01)

    output = buf.getvalue()
    assert "\x1b[?1049h" in output
    assert "\x1b[?25l" in output
    assert "\x1b[?25h" in output
    assert "\x1b[?1049l" in output
