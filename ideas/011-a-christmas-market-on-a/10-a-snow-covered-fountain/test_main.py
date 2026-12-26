"""Tests for the snow-covered fountain with ice skaters scene."""

from __future__ import annotations

import io
import re
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

import main as fountain

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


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
    assert "\x1b[" in proc.stdout, "Expected ANSI color escape codes in --once output"

    lines = proc.stdout.rstrip("\n").split("\n")
    assert 1 <= len(lines) <= 18
    for line in lines:
        visible = strip_ansi(line)
        assert len(visible) <= 60


def test_canvas_clipping_and_render() -> None:
    canvas = fountain.Canvas(10, 4)
    canvas.put(-1, 0, "X", fountain.C_RED)
    canvas.put(10, 0, "Y", fountain.C_RED)
    canvas.put(0, -1, "Z", fountain.C_RED)
    canvas.put(0, 4, "W", fountain.C_RED)
    canvas.text(2, 1, "HI", fountain.C_SNOW)

    rendered = canvas.render()
    lines = rendered.split("\n")
    assert len(lines) == 4
    assert all(len(strip_ansi(line)) == 10 for line in lines)
    assert "HI" in strip_ansi(lines[1])


def test_snowflakes_stay_within_bounds() -> None:
    flakes = fountain.make_snowflakes(seed=7, count=20)
    for _ in range(120):
        fountain.step_snow(flakes)
        for flake in flakes:
            assert 0.0 <= flake.x < fountain.WIDTH
            assert 0.0 <= flake.y < fountain.HEIGHT - 1


def test_skaters_stay_inside_canvas_over_orbit() -> None:
    skaters = fountain.make_skaters()
    for frame in range(150):
        for skater in skaters:
            x, y, _vx = fountain.skater_position(skater, frame)
            assert 1 <= round(x) <= fountain.WIDTH - 2
            assert 2 <= round(y) <= fountain.HEIGHT - 1


def test_animation_handles_ctrl_c_cleanly() -> None:
    buf = io.StringIO()
    with patch.object(sys, "stdout", buf), patch.object(
        fountain.time, "sleep", side_effect=KeyboardInterrupt
    ):
        rc = fountain.run_animation(fps=10.0)

    output = buf.getvalue()
    assert rc == 0
    assert fountain.HIDE_CURSOR in output
    assert fountain.SHOW_CURSOR in output
    assert output.endswith(fountain.RESET + fountain.SHOW_CURSOR + "\n")


def test_parse_args() -> None:
    assert fountain.parse_args([]).once is False
    assert fountain.parse_args(["--once"]).once is True
