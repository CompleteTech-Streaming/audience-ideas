"""Tests for the penguin in a hot-air balloon terminal animation."""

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


def test_once_cli_output_dimensions_and_speed() -> None:
    script = Path(__file__).with_name("main.py")
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    elapsed = time.monotonic() - start

    assert proc.returncode == 0
    assert elapsed < 2.0
    assert "\x1b[" in proc.stdout, "Expected ANSI colour sequences in --once output"

    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 22
    for line in lines:
        visible = strip_ansi(line)
        assert len(visible) <= 60


def test_canvas_ignores_out_of_bounds_and_resets_lines() -> None:
    canvas = main.Canvas(width=10, height=4)
    canvas.put(-1, 0, "X", fg_color=196)
    canvas.put(10, 0, "X", fg_color=196)
    canvas.put(0, -1, "X", fg_color=196)
    canvas.put(0, 4, "X", fg_color=196)
    canvas.put(2, 1, "P", fg_color=255)

    rendered = canvas.render()
    lines = rendered.splitlines()
    assert len(lines) == 4
    for line in lines:
        assert line.endswith(main.RESET)
        assert len(strip_ansi(line)) == 10
    assert "P" in strip_ansi(lines[1])
    assert "X" not in strip_ansi(rendered)


def test_step_snowflakes_wraps_horizontally_and_vertically() -> None:
    rng = random.Random(123)
    flakes = [
        main.Snowflake(x=0.05, y=5.0, speed=0.5, drift=-0.2, char="*", color=255),
        main.Snowflake(x=main.WIDTH - 0.1, y=5.0, speed=0.5, drift=0.3, char="*", color=255),
        main.Snowflake(x=10.0, y=main.HEIGHT - 1.1, speed=0.5, drift=0.0, char="*", color=255),
    ]
    main.step_snowflakes(flakes, rng)

    assert 0.0 <= flakes[0].x < main.WIDTH
    assert 0.0 <= flakes[1].x < main.WIDTH
    assert flakes[2].y == 0.0
    assert 0.0 <= flakes[2].x < main.WIDTH


def test_render_frame_stays_within_bounds_across_cycle() -> None:
    stars = main.build_stars()
    houses = main.build_village()
    flakes = main.build_snowflakes()
    rng = random.Random(7)

    for frame in range(0, 180, 15):
        out = main.render_frame(frame, stars, houses, flakes)
        lines = out.splitlines()
        assert len(lines) == main.HEIGHT
        for line in lines:
            assert len(strip_ansi(line)) == main.WIDTH
        main.step_snowflakes(flakes, rng)


def test_animation_exits_cleanly_on_ctrl_c() -> None:
    buf = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", buf),
        mock.patch("main.time.sleep", side_effect=KeyboardInterrupt),
    ):
        code = main.main([])

    assert code == 0
    output = buf.getvalue()
    assert main.HIDE_CURSOR in output
    assert main.SHOW_CURSOR in output
    assert output.endswith(main.RESET + main.SHOW_CURSOR + "\n")
