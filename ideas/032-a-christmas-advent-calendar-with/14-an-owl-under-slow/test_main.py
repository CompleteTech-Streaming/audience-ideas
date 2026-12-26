"""Tests for 14-an-owl-under-slow/main.py."""

import re
import subprocess
import sys
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
MAIN_PATH = Path(__file__).resolve().parent / "main.py"


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_once_cli_output_bounds_and_color() -> None:
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    assert "\x1b[" in proc.stdout, "Expected ANSI color codes in --once output"
    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= main.HEIGHT
    for line in lines:
        plain = strip_ansi(line)
        assert len(plain) <= main.WIDTH


def test_render_frame_dimensions_across_times() -> None:
    frames = [main.render_frame(t=t) for t in (0.0, 1.5, 5.0, 12.3)]
    for frame in frames:
        lines = frame.splitlines()
        assert len(lines) == main.HEIGHT
        for line in lines:
            assert len(strip_ansi(line)) <= main.WIDTH
    # Animation should change over time
    assert len(set(strip_ansi(f) for f in frames)) > 1


def test_blinking_toggles_eyes() -> None:
    open_eyes = strip_ansi(main.render_frame(t=2.4, blinking=False))
    closed_eyes = strip_ansi(main.render_frame(t=2.4, blinking=True))
    assert "●" in open_eyes
    assert "(-)" in closed_eyes
    assert "●" not in closed_eyes


def test_aurora_cell_bounds() -> None:
    assert main.aurora_cell(10, 9, 0.0) is None
    assert main.aurora_cell(10, 17, 2.0) is None
    found = [
        main.aurora_cell(x, y, 2.4)
        for y in range(9)
        for x in range(main.WIDTH)
    ]
    valid = [cell for cell in found if cell is not None]
    assert valid, "Expected aurora cells in the sky"
    for ch, color in valid:
        assert ch in {"░", "▒", "▓"}
        assert 0 <= color <= 255


def test_put_str_clips_out_of_bounds() -> None:
    grid = [[(" ", 250, 233) for _ in range(main.WIDTH)] for _ in range(main.HEIGHT)]
    main.put_str(grid, -2, 0, "hello", 255)
    assert grid[0][0][0] == "l"
    assert grid[0][2][0] == "o"
    main.put_str(grid, main.WIDTH - 2, main.HEIGHT - 1, "world", 255)
    assert grid[main.HEIGHT - 1][main.WIDTH - 1][0] == "o"
    # Out-of-bounds y should be a no-op
    main.put_str(grid, 0, -1, "nope", 255)
    main.put_str(grid, 0, main.HEIGHT, "nope", 255)
