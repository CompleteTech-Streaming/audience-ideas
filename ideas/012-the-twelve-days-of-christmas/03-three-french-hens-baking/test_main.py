"""Tests for Three French Hens Baking Bread."""

from __future__ import annotations

import io
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import pytest

import main

HERE = Path(__file__).resolve().parent
MAIN_PY = HERE / "main.py"


def test_build_frame_dimensions_and_colors() -> None:
    """Every animation tick fits within 60x18 and contains ANSI colors."""
    for tick in range(15):
        frame = main.build_frame(tick)
        lines = frame.split("\n")
        assert len(lines) == main.HEIGHT
        for line in lines:
            assert main.visible_len(line) <= main.WIDTH
        assert "\033[" in frame


def test_canvas_clipping_and_small_box() -> None:
    """Out-of-bounds writes and degenerate boxes do not raise."""
    canvas = main.Canvas(10, 5)
    canvas.put(-2, -1, "ignored")
    canvas.put(8, 2, "overflowing_text", main.RED)
    canvas.box(0, 0, 1, 1)  # too small, should be a no-op
    rendered = canvas.render()
    lines = rendered.split("\n")
    assert len(lines) == 5
    assert main.visible_len(lines[2]) == 10


def test_once_cli_output_and_speed() -> None:
    """--once prints a colored 60x18 picture and finishes within 2 seconds."""
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(MAIN_PY), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    elapsed = time.monotonic() - start
    assert elapsed < 2.0
    lines = proc.stdout.rstrip("\n").split("\n")
    assert len(lines) <= 18
    for line in lines:
        assert main.visible_len(line) <= 60
    assert "\033[" in proc.stdout
    assert "Three French Hens" in main.ANSI_RE.sub("", proc.stdout)


def test_run_animation_handles_ctrl_c_cleanly() -> None:
    """KeyboardInterrupt stops run_animation cleanly and restores the cursor."""
    fake_out = io.StringIO()
    with mock.patch.object(sys, "stdout", fake_out):
        with mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt):
            main.run_animation(fps=10.0)
    output = fake_out.getvalue()
    assert "\033[?25l" in output
    assert "\033[?25h" in output


def test_parse_args_unknown_flag_exits() -> None:
    """Unknown CLI flags raise SystemExit."""
    with pytest.raises(SystemExit):
        main.parse_args(["--unknown-flag"])
