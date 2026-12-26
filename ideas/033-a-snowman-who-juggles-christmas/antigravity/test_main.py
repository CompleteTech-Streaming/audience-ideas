"""Tests for the juggling snowman terminal program."""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import main

SCRIPT_PATH = Path(__file__).with_name("main.py")


def test_render_frame_dimensions_and_color() -> None:
    """Every frame fits exactly in 60x18 and uses ANSI color codes."""
    for t in (0.0, 0.25, 0.75, 1.5, 3.9):
        frame = main.render_frame(t)
        assert "\x1b[" in frame
        assert main.RESET in frame
        lines = frame.split("\n")
        assert len(lines) == main.HEIGHT
        for line in lines:
            assert main.visible_len(line) == main.WIDTH


def test_animation_changes_over_time() -> None:
    """Different timestamps produce different frames."""
    frame_a = main.render_frame(0.1)
    frame_b = main.render_frame(0.6)
    assert frame_a != frame_b


def test_ornament_state_bounds_and_phases() -> None:
    """Ornaments stay within the inner canvas and visit hands and air."""
    seen_sides: set[str] = set()
    for step in range(40):
        t = step * 0.05
        x, y, side, _ = main.ornament_state(0, len(main.ORNAMENTS), t)
        seen_sides.add(side)
        assert main.LEFT_HAND_X - 2 <= x <= main.RIGHT_HAND_X + 2
        assert 1.0 <= y <= main.HEIGHT - 2
    assert seen_sides == {"L", "R", ""}


def test_grid_clipping_and_ornament_clamping() -> None:
    """Out-of-bounds draws clip cleanly without raising."""
    grid = main.make_grid(10, 5)
    main.set_cell(grid, -1, 0, "X", main.BRIGHT_RED)
    main.set_cell(grid, 10, 0, "X", main.BRIGHT_RED)
    main.set_cell(grid, 0, -1, "X", main.BRIGHT_RED)
    main.set_cell(grid, 0, 5, "X", main.BRIGHT_RED)
    main.draw_text(grid, 8, 2, "HELLO", main.BRIGHT_GREEN)
    assert grid[2][8][0] == "H"
    assert grid[2][9][0] == "E"

    big_grid = main.make_grid()
    main.draw_ornament(big_grid, -50.0, -50.0, main.ORNAMENTS[0], True)
    main.draw_ornament(big_grid, 500.0, 500.0, main.ORNAMENTS[0], False)
    assert big_grid[2][2][0] == "@"


def test_parse_args() -> None:
    """CLI argument parser handles default and --once modes."""
    assert main.parse_args([]).once is False
    assert main.parse_args(["--once"]).once is True


def test_cli_once_fast_and_fits_terminal() -> None:
    """Running main.py --once prints one colored 60x18 picture within 2 seconds."""
    start = time.monotonic()
    result = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    elapsed = time.monotonic() - start

    assert result.returncode == 0
    assert elapsed < 2.0
    assert "\x1b[" in result.stdout

    lines = result.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert main.visible_len(line) <= 60
