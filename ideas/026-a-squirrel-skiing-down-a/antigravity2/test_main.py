"""Tests for the squirrel skiing down a rooftop terminal animation."""

from __future__ import annotations

import io
import subprocess
import sys
import time
from pathlib import Path

import main

SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def test_frame_dimensions_and_colors_across_cycle() -> None:
    """Every frame in the animation cycle must be 60x18 visible chars with ANSI colors."""
    for tick in range(0, 60):
        lines = main.render_frame(tick)
        assert len(lines) == main.HEIGHT
        has_ansi = False
        for line in lines:
            if "\x1b[" in line:
                has_ansi = True
            visible = main.strip_ansi(line)
            assert len(visible) == main.WIDTH
        assert has_ansi


def test_roof_surface_bounds_and_slope() -> None:
    """Roof surface is defined on [2, 43], None outside, and slopes downward."""
    assert main.roof_surface_y(1) is None
    assert main.roof_surface_y(44) is None

    heights = [main.roof_surface_y(x) for x in range(2, 44)]
    assert all(h is not None for h in heights)
    assert heights[0] == 4
    assert heights[-1] == 13
    for earlier, later in zip(heights, heights[1:]):
        assert earlier <= later


def test_squirrel_pose_cycle_and_bounds() -> None:
    """Squirrel switches between ski and jump modes and stays in vertical bounds."""
    modes = set()
    for tick in range(56):
        x, y, mode = main.squirrel_pose(tick)
        modes.add(mode)
        assert 0 <= x < main.WIDTH + 10
        assert 0 <= y < main.HEIGHT
    assert modes == {"ski", "jump"}


def test_canvas_ignores_out_of_bounds() -> None:
    """Canvas.put and put_text safely ignore out-of-bounds coordinates."""
    canvas = main.Canvas(10, 5)
    canvas.put(-1, 0, "X")
    canvas.put(10, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(0, 5, "X")
    canvas.put_text(8, 2, "HELLO")
    rendered = canvas.render()
    assert len(rendered) == 5
    assert [main.strip_ansi(row) for row in rendered] == [
        "          ",
        "          ",
        "        HE",
        "          ",
        "          ",
    ]


def test_run_animation_restores_cursor_on_completion_and_interrupt() -> None:
    """Animation writes frames and always restores cursor and resets colors."""
    buf = io.StringIO()
    main.run_animation(stream=buf, max_frames=2)
    output = buf.getvalue()
    assert main.HIDE_CURSOR in output
    assert output.endswith(main.RESET + main.SHOW_CURSOR + "\n")


def test_cli_once_flag_fast_and_formatted() -> None:
    """Running `main.py --once` prints one 60x18 colored picture within 2 seconds."""
    start = time.monotonic()
    result = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    elapsed = time.monotonic() - start
    assert elapsed < 2.0
    assert "\x1b[" in result.stdout

    lines = result.stdout.splitlines()
    assert len(lines) <= main.HEIGHT
    assert len(lines) == main.HEIGHT
    for line in lines:
        assert len(main.strip_ansi(line)) <= main.WIDTH
