"""Tests for the squirrel rooftop skiing animation."""

from __future__ import annotations

import io
import re
import subprocess
import sys
from pathlib import Path
from unittest import mock

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_once_cli_output_fits_60x18_and_has_color() -> None:
    """Running main.py --once prints one coloured 60x18 picture quickly."""
    script = Path(__file__).with_name("main.py")
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0
    assert "\x1b[" in proc.stdout

    plain_lines = strip_ansi(proc.stdout).splitlines()
    assert 1 <= len(plain_lines) <= 18
    for line in plain_lines:
        assert len(line) <= 60


def test_all_animation_frames_fit_60x18() -> None:
    """Every frame in the full animation cycle stays within 60x18."""
    for frame in range(60):
        rendered = main.render_frame(frame)
        assert "\x1b[" in rendered
        plain_lines = strip_ansi(rendered).split("\n")
        assert len(plain_lines) == main.HEIGHT
        for line in plain_lines:
            assert len(line) <= main.WIDTH


def test_roof_and_squirrel_bounds() -> None:
    """Roof height and squirrel pose stay within safe canvas bounds."""
    for x in range(-5, main.WIDTH + 5):
        ry = main.roof_y(x)
        assert 0 <= ry < main.HEIGHT

    saw_airborne = False
    saw_grounded = False
    for frame in range(50):
        sx, sy, airborne, _ = main.squirrel_pose(frame)
        assert 0 <= sx < main.WIDTH
        assert 0 <= sy < main.HEIGHT
        if airborne:
            saw_airborne = True
        else:
            saw_grounded = True
    assert saw_airborne and saw_grounded


def test_put_and_put_text_clip_safely() -> None:
    """Out-of-bounds drawing calls never raise or overflow the grid."""
    grid = main.build_grid()
    main.put(grid, -1, 0, "X")
    main.put(grid, main.WIDTH, 0, "X")
    main.put(grid, 0, -1, "X")
    main.put(grid, 0, main.HEIGHT, "X")
    main.put(grid, 0, 0, "")
    main.put_text(grid, main.WIDTH - 2, 0, "ABCDE")

    assert grid[0][main.WIDTH - 2][0] == "A"
    assert grid[0][main.WIDTH - 1][0] == "B"


def test_run_animation_exits_cleanly_on_keyboard_interrupt() -> None:
    """Ctrl+C (KeyboardInterrupt) restores the cursor and resets colours."""
    buf = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", buf),
        mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        main.run_animation(fps=10.0)

    output = buf.getvalue()
    assert "\x1b[?25l" in output
    assert output.endswith(f"{main.RESET}\x1b[?25h\n")
