"""Tests for the glassblower making a bauble scene."""

from __future__ import annotations

import io
import re
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from rendered output."""
    return ANSI_RE.sub("", text)


def test_canvas_clipping_and_dimensions() -> None:
    canvas = main.Canvas(60, 18)
    canvas.put(-5, 0, "HELLO_WORLD", main.C_RED)
    canvas.put(56, 17, "OVERFLOW", main.C_GOLD)
    canvas.put(10, -1, "ABOVE", main.C_SNOW)
    canvas.put(10, 18, "BELOW", main.C_SNOW)
    canvas.put_if_empty(0, 0, "X", main.C_GREEN)  # should not overwrite 'O'

    rendered = canvas.render()
    plain_lines = strip_ansi(rendered).splitlines()
    assert len(plain_lines) == 18
    assert all(len(line) == 60 for line in plain_lines)
    assert plain_lines[0].startswith("_WORLD")
    assert plain_lines[17].endswith("OVER")


def test_render_frame_all_phases_and_themes_fit_60x18() -> None:
    sample_ticks = [0, 10, 25, 42, 55, 68, 90, 125, 240, 385]
    for tick in sample_ticks:
        frame = main.render_frame(tick, once=False)
        assert "\x1b[" in frame
        plain_lines = strip_ansi(frame).splitlines()
        assert len(plain_lines) <= 18
        assert all(len(line) <= 60 for line in plain_lines)


def test_once_cli_prints_colour_picture_within_bounds_and_time() -> None:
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

    plain_lines = strip_ansi(proc.stdout).rstrip("\n").splitlines()
    assert 1 <= len(plain_lines) <= 18
    assert all(len(line) <= 60 for line in plain_lines)
    assert "GLASSBLOWER'S STALL" in plain_lines[0]


def test_animation_exits_cleanly_on_ctrl_c() -> None:
    fake_out = io.StringIO()
    with mock.patch.object(sys, "stdout", fake_out):
        with mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt):
            rc = main.run_animation(fps=10.0)

    assert rc == 0
    output = fake_out.getvalue()
    assert main.HIDE_CURSOR in output
    assert main.SHOW_CURSOR in output
    assert output.endswith(main.RESET + main.SHOW_CURSOR + "\n")
