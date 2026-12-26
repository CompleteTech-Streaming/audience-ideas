"""Tests for Advent Door 08: A gingerbread man who runs across the screen."""

from __future__ import annotations

import io
import re
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path

import pytest

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_once_cli_outputs_valid_60x18_colour_frame() -> None:
    script = Path(__file__).with_name("main.py")
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    assert "\033[" in proc.stdout, "Expected ANSI colour codes in --once output"
    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= main.HEIGHT
    for line in lines:
        assert len(strip_ansi(line)) <= main.WIDTH
    plain = strip_ansi(proc.stdout)
    assert "08" in plain
    assert "Advent Calendar" in plain


def test_build_frame_dimensions_across_ticks() -> None:
    for tick in (0, 1, 2, 3, 10, 25, 36, 72):
        frame = main.build_frame(tick=tick, once=False)
        assert "\033[" in frame
        lines = frame.split("\n")
        assert len(lines) == main.HEIGHT
        for line in lines:
            assert len(strip_ansi(line)) == main.WIDTH


def test_canvas_clips_out_of_bounds_writes() -> None:
    canvas = main.Canvas(width=10, height=4)
    canvas.put(-1, 0, "X", main.C_RED)
    canvas.put(10, 0, "X", main.C_RED)
    canvas.put(0, -1, "X", main.C_RED)
    canvas.put(0, 4, "X", main.C_RED)
    canvas.draw_text(8, 2, "HELLO", main.C_GOLD)

    rendered = canvas.render()
    lines = rendered.split("\n")
    assert len(lines) == 4
    for line in lines:
        assert len(strip_ansi(line)) == 10
    assert strip_ansi(lines[2]).endswith("HE")


def test_run_animation_bounded_restores_cursor() -> None:
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = main.run_animation(max_frames=3, delay=0)
    assert rc == 0
    out = buf.getvalue()
    assert main.HIDE_CURSOR in out
    assert main.SHOW_CURSOR in out
    assert out.endswith(main.RESET + main.SHOW_CURSOR + "\n")


def test_parse_args_and_invalid_flag() -> None:
    assert main.parse_args(["--once"]).once is True
    assert main.parse_args([]).once is False
    with pytest.raises(SystemExit):
        main.parse_args(["--unknown-flag"])
