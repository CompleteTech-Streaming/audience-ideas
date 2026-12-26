"""Tests for A Sheep in Freestyle Skiing."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_render_frame_dimensions_and_ansi() -> None:
    """Every rendered frame must fit within 60x18 visible cells and use ANSI colour."""
    for frame in (0, 10, 20, 31, 40, 47):
        rendered = main.render_frame(frame)
        assert "\x1b[" in rendered
        lines = rendered.splitlines()
        assert len(lines) <= main.HEIGHT
        for line in lines:
            visible = strip_ansi(line)
            assert len(visible) <= main.WIDTH


def test_canvas_clipping_does_not_crash() -> None:
    """Drawing outside the 60x18 canvas bounds should clip safely."""
    canvas = main.Canvas(main.WIDTH, main.HEIGHT)
    canvas.put(-5, -2, "X")
    canvas.put(main.WIDTH + 10, main.HEIGHT + 10, "Y")
    canvas.draw_text(main.WIDTH - 2, 0, "HELLO", main.FG_WHITE)
    rendered = canvas.render()
    lines = rendered.splitlines()
    assert len(lines) == main.HEIGHT
    assert len(strip_ansi(lines[0])) == main.WIDTH


def test_sheep_trajectory_covers_all_phases() -> None:
    """Trajectory should progress through approach, ramp, air tricks, and landing."""
    poses = {main.sheep_trajectory(f, 48)[2] for f in range(48)}
    assert {"ski", "crouch", "takeoff", "flip", "grab", "land"}.issubset(poses)


def test_slope_y_within_bounds() -> None:
    """Slope height should stay within the 18-row terminal."""
    for x in range(main.WIDTH):
        y = main.slope_y(x)
        assert 0 <= y < main.HEIGHT


def test_cli_once_runs_and_fits() -> None:
    """Running `main.py --once` via subprocess outputs a valid 60x18 colour frame."""
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=True,
    )
    assert "\x1b[" in proc.stdout
    lines = proc.stdout.rstrip("\n").splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert len(strip_ansi(line)) <= 60
