"""Tests for main.py (cat asleep on a warm radiator while snow falls outside)."""

from __future__ import annotations

import random
import re
import subprocess
import sys
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")
MAIN_PATH = Path(__file__).resolve().with_name("main.py")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_once_cli_output_dimensions_and_color() -> None:
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    assert "\x1b[" in proc.stdout, "Expected ANSI color codes in --once output"
    plain_lines = strip_ansi(proc.stdout).splitlines()
    assert 1 <= len(plain_lines) <= main.HEIGHT
    assert len(plain_lines) == main.HEIGHT
    for idx, line in enumerate(plain_lines):
        assert len(line) <= main.WIDTH, f"Line {idx} exceeds {main.WIDTH} chars: {len(line)}"
        assert len(line) == main.WIDTH


def test_build_frame_across_ticks_stays_60x18() -> None:
    flakes = main.create_snowflakes(seed=42, count=26)
    rng = random.Random(99)
    for tick in range(20):
        frame = main.build_frame(flakes, tick=tick)
        plain_lines = strip_ansi(frame).splitlines()
        assert len(plain_lines) == main.HEIGHT
        assert all(len(line) == main.WIDTH for line in plain_lines)
        main.advance_snowflakes(flakes, tick, rng)


def test_put_str_clips_out_of_bounds() -> None:
    grid = main.new_canvas()
    # Should not raise on negative or overflowing coordinates
    main.put_str(grid, -5, 0, "hello world", main.C_SNOW)
    main.put_str(grid, main.WIDTH - 2, main.HEIGHT - 1, "abcdef", main.C_SNOW)
    main.put_str(grid, 0, -1, "off-top", main.C_SNOW)
    main.put_str(grid, 0, main.HEIGHT + 5, "off-bottom", main.C_SNOW)

    assert grid[0][0][0] == " "
    assert grid[main.HEIGHT - 1][main.WIDTH - 1][0] == "b"


def test_advance_snowflakes_stays_within_window_bounds() -> None:
    flakes = main.create_snowflakes(seed=7, count=20)
    rng = random.Random(123)
    for tick in range(100):
        main.advance_snowflakes(flakes, tick, rng)
        for flake in flakes:
            assert main.WINDOW_LEFT < flake.x < main.WINDOW_RIGHT
            assert main.WINDOW_TOP < flake.y < main.WINDOW_SILL_Y


def test_parse_args() -> None:
    assert main.parse_args([]).once is False
    assert main.parse_args(["--once"]).once is True
