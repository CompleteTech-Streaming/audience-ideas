"""Tests for the walrus playing a tiny piano on an ice floe."""

from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
SCRIPT_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_once_cli_dimensions_color_and_speed() -> None:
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
    assert "\x1b[" in proc.stdout, "Expected ANSI colour codes in --once output"

    clean_lines = strip_ansi(proc.stdout).splitlines()
    assert 1 <= len(clean_lines) <= 18
    assert all(len(line) <= 60 for line in clean_lines)


def test_render_frame_bounds_across_animation_cycle() -> None:
    for frame in range(24):
        colored = main.render_frame(frame=frame, use_color=True)
        plain = main.render_frame(frame=frame, use_color=False)
        assert strip_ansi(colored) == plain

        lines = plain.splitlines()
        assert len(lines) == main.HEIGHT == 18
        assert all(len(line) == main.WIDTH == 60 for line in lines)


def test_canvas_clips_out_of_bounds_draws() -> None:
    canvas = main.Canvas(width=10, height=4)
    canvas.put(-5, 0, "X", main.FG_BRIGHT_RED)
    canvas.put(15, 0, "Y", main.FG_BRIGHT_RED)
    canvas.put(0, -1, "Z", main.FG_BRIGHT_RED)
    canvas.put(0, 10, "W", main.FG_BRIGHT_RED)
    canvas.draw_text(8, 1, "HELLO", main.FG_CYAN)
    canvas.draw_sprite(-1, 3, ["ABCD"], main.FG_BRIGHT_GREEN)

    lines = canvas.render(use_color=False).splitlines()
    assert len(lines) == 4
    assert all(len(line) == 10 for line in lines)
    assert lines[1].endswith("HE")
    assert lines[3].startswith("BCD")


def test_animation_runs_bounded_frames_and_exits_cleanly() -> None:
    rc = main.run_animation(fps=120.0, max_frames=3)
    assert rc == 0


def test_parse_args_defaults_and_flags() -> None:
    default_args = main.parse_args([])
    assert default_args.once is False
    assert default_args.fps == 6.0

    once_args = main.parse_args(["--once", "--fps", "10"])
    assert once_args.once is True
    assert once_args.fps == 10.0
