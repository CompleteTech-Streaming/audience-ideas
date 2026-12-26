"""Tests for the toy robot present-wrapping terminal animation."""

from __future__ import annotations

import io
from pathlib import Path
import subprocess
import sys
import time
from unittest.mock import patch

import main

MAIN_PATH = Path(__file__).resolve().parent / "main.py"


def test_once_cli_runs_fast_in_color_and_fits_60x18() -> None:
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    elapsed = time.monotonic() - start

    assert proc.returncode == 0
    assert elapsed < 2.0
    assert "\x1b[" in proc.stdout, "Expected ANSI colour codes in --once output"

    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        plain = main.strip_ansi(line)
        assert len(plain) <= 60


def test_all_cycle_frames_exact_60x18() -> None:
    for step in range(main.CYCLE_LEN * 2):
        rendered = main.render_frame(step, once=False)
        lines = rendered.split("\n")
        assert len(lines) == 18, f"Frame {step} had {len(lines)} lines"
        for row_idx, line in enumerate(lines):
            plain = main.strip_ansi(line)
            assert len(plain) == 60, (
                f"Frame {step} row {row_idx} had width {len(plain)}: {plain!r}"
            )


def test_once_frame_shows_wrapped_present_and_bow() -> None:
    plain = main.strip_ansi(main.render_frame(main.ONCE_FRAME, once=True))
    assert "ROBO-WRAP 3000" in plain
    assert ">o<" in plain
    assert "WRAPPED: 02" in plain


def test_canvas_clips_out_of_bounds_safely() -> None:
    canvas = main.Canvas(width=10, height=5)
    canvas.put(-1, 0, "X")
    canvas.put(10, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(0, 5, "X")
    canvas.put(0, 0, "AB")  # Multi-character strings should be ignored by put()
    canvas.text(8, 2, "HELLO")

    lines = canvas.render_lines(color=False)
    assert len(lines) == 5
    assert all(len(line) == 10 for line in lines)
    assert lines[2].endswith("HE")


def test_strip_ansi_removes_escape_sequences() -> None:
    sample = f"{main.BOLD}{main.FG_B_RED}Gift{main.RESET}!"
    assert main.strip_ansi(sample) == "Gift!"


def test_run_animation_restores_terminal_on_keyboard_interrupt() -> None:
    buf = io.StringIO()
    with (
        patch.object(sys, "stdout", buf),
        patch.object(main.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        main.run_animation(fps=10.0)

    out = buf.getvalue()
    assert "\x1b[?1049h" in out
    assert "\x1b[?25l" in out
    assert "\x1b[?25h" in out
    assert "\x1b[?1049l" in out
