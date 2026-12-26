"""Tests for the Christmas market gate terminal scene."""

from __future__ import annotations

import io
import random
import re
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_once_cli_dimensions_and_color() -> None:
    """Running --once prints a colored 60x18 picture and exits within 2 seconds."""
    script = Path(__file__).with_name("main.py")
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    elapsed = time.monotonic() - start
    assert elapsed < 2.0
    assert "\x1b[" in proc.stdout

    lines = proc.stdout.splitlines()
    assert len(lines) <= main.HEIGHT
    assert len(lines) == main.HEIGHT
    for line in lines:
        visible = strip_ansi(line)
        assert len(visible) <= main.WIDTH


def test_base_scene_and_lights_in_bounds() -> None:
    """All base scene cells and light bulbs fit inside 60x18."""
    grid = main.build_base_scene()
    assert len(grid) == main.HEIGHT
    assert all(len(row) == main.WIDTH for row in grid)

    lights = main.build_lights()
    assert len(lights) > 0
    for bulb in lights:
        assert 0 <= bulb.row < main.HEIGHT
        assert 0 <= bulb.col < main.WIDTH
        assert 0 <= bulb.palette_idx < len(main.LIGHT_PALETTE)


def test_lights_blink_across_ticks() -> None:
    """Different ticks produce different rendered frames as lights blink."""
    grid = main.build_base_scene()
    lights = main.build_lights()
    flakes = main.init_snowflakes(count=10, seed=1)

    frame0 = main.render_frame(grid, lights, flakes, tick=0)
    frame1 = main.render_frame(grid, lights, flakes, tick=1)
    assert frame0 != frame1


def test_snowflakes_advance_and_wrap() -> None:
    """Snowflakes fall downward and wrap when reaching the ground or edges."""
    rng = random.Random(7)
    flakes = [
        main.Snowflake(
            x=main.WIDTH - 0.1,
            y=main.HEIGHT - 1.2,
            speed_y=0.5,
            drift_x=0.5,
            char="*",
            color=main.FG_WHITE,
        )
    ]
    main.step_snowflakes(flakes, rng)
    assert flakes[0].y == 0.0
    assert 0.0 <= flakes[0].x < main.WIDTH


def test_run_animation_ctrl_c_restores_cursor() -> None:
    """Ctrl+C (KeyboardInterrupt) ends animation cleanly and restores cursor."""
    fake_stdout = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", fake_stdout),
        mock.patch("time.sleep", side_effect=KeyboardInterrupt),
    ):
        main.run_animation(fps=10.0)

    output = fake_stdout.getvalue()
    assert main.HIDE_CURSOR in output
    assert main.SHOW_CURSOR in output
    assert output.endswith(main.RESET + main.SHOW_CURSOR + "\n")
