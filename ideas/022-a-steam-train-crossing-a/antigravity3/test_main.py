"""Tests for the steam train snowstorm terminal animation."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def _strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_canvas_bounds_and_render() -> None:
    canvas = main.Canvas(10, 4)
    canvas.put(-1, 0, "X")
    canvas.put(10, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(0, 4, "X")
    canvas.draw_text(2, 1, "HI", main.C_GOLD)
    rendered = canvas.render()
    lines = rendered.split("\n")
    assert len(lines) == 4
    plain_lines = [_strip_ansi(line) for line in lines]
    assert all(len(line) == 10 for line in plain_lines)
    assert plain_lines[1][2:4] == "HI"


def test_render_frame_dimensions_across_cycle() -> None:
    for frame in (0, 15, 36, 52, 85, 111):
        output = main.render_frame(frame)
        lines = output.split("\n")
        assert len(lines) == main.HEIGHT == 18
        for line in lines:
            assert len(_strip_ansi(line)) == main.WIDTH == 60


def test_render_frame_contains_ansi_color() -> None:
    output = main.render_frame(52)
    assert "\x1b[" in output
    assert main.RESET in output


def test_render_frame_is_deterministic() -> None:
    assert main.render_frame(52) == main.render_frame(52)


def test_once_cli_runs_fast_and_fits_60x18() -> None:
    script = Path(__file__).with_name("main.py")
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    output = proc.stdout.rstrip("\n")
    lines = output.split("\n")
    assert len(lines) == 18
    assert all(len(_strip_ansi(line)) <= 60 for line in lines)
    assert "\x1b[" in output
