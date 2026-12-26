"""Tests for the skiing squirrel terminal animation."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_canvas_bounds_and_clipping() -> None:
    """Out-of-bounds puts and multi-char puts should not crash or expand the grid."""
    canvas = main.Canvas(10, 4)
    canvas.put(-1, 0, "X")
    canvas.put(10, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(0, 4, "X")
    canvas.put(0, 0, "AB")  # ignored because len != 1
    rendered = strip_ansi(canvas.render())
    lines = rendered.splitlines()
    assert len(lines) == 4
    assert all(len(line) == 10 for line in lines)
    assert all(line == " " * 10 for line in lines)


def test_render_frame_dimensions_across_cycle() -> None:
    """Every frame in a full animation cycle fits within 60x18."""
    for frame in range(0, 70, 5):
        raw = main.render_frame(frame)
        assert "\x1b[" in raw  # includes ANSI colour codes
        plain = strip_ansi(raw)
        lines = plain.splitlines()
        assert len(lines) <= 18
        assert len(lines) == main.HEIGHT
        for line in lines:
            assert len(line) <= 60


def test_squirrel_pose_jump_and_loop() -> None:
    """Squirrel moves down the roof, goes airborne on the jump, and loops cleanly."""
    x0, y0, air0 = main.squirrel_pose(0.0)
    x_mid, y_mid, air_mid = main.squirrel_pose(43.0)
    x_wrap, y_wrap, air_wrap = main.squirrel_pose(60.0)

    assert x_mid > x0
    assert y_mid > y0
    assert not air0
    assert air_mid
    assert x_wrap == x0
    assert y_wrap == y0
    assert air_wrap == air0


def test_once_cli_output_and_exit() -> None:
    """Running main.py --once prints a coloured 60x18 picture and exits quickly."""
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0
    assert "\x1b[" in proc.stdout
    assert proc.stdout.endswith("\n")

    plain_lines = strip_ansi(proc.stdout.rstrip("\n")).splitlines()
    assert 1 <= len(plain_lines) <= 18
    assert all(len(line) <= 60 for line in plain_lines)
    # Verify recognizable scene elements are present
    joined = "\n".join(plain_lines)
    assert "|##|" in joined  # chimney/window
    assert "( `." in joined  # crescent moon
    assert "\\====" in joined  # squirrel skis mid-jump


def test_invalid_cli_flag_fails_cleanly() -> None:
    """Unknown CLI flags should return a non-zero exit code without a traceback."""
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--does-not-exist"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode != 0
    assert "Traceback" not in proc.stderr
