"""Tests for the reindeer constellation program."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_star_coordinates_in_bounds() -> None:
    """All constellation stars fit within the 60x18 canvas."""
    for name, (x, y, glyph, _role) in main.STARS.items():
        assert 0 <= x < main.WIDTH, f"{name} x={x} out of bounds"
        assert 0 <= y < main.HEIGHT, f"{name} y={y} out of bounds"
        assert len(glyph) == 1


def test_segments_reference_valid_stars() -> None:
    """All segment endpoints must exist in STARS."""
    for a, b in main.SEGMENTS:
        assert a in main.STARS, f"Missing star {a}"
        assert b in main.STARS, f"Missing star {b}"
        assert a != b


def test_bresenham_points_endpoints_and_single() -> None:
    """Bresenham includes start and end points and handles zero-length."""
    assert main.bresenham_points(3, 4, 3, 4) == [(3, 4)]
    pts = main.bresenham_points(1, 2, 5, 4)
    assert pts[0] == (1, 2)
    assert pts[-1] == (5, 4)
    rev = main.bresenham_points(5, 4, 1, 2)
    assert rev[0] == (5, 4)
    assert rev[-1] == (1, 2)


def test_line_glyph_directions() -> None:
    """Directional glyphs match segment orientation."""
    assert main.line_glyph(0, 5, 10, 5) == "─"
    assert main.line_glyph(5, 0, 5, 10) == "│"
    assert main.line_glyph(0, 0, 5, 5) == "╲"
    assert main.line_glyph(0, 5, 5, 0) == "╱"


def test_render_once_dimensions_and_color() -> None:
    """render_once outputs ANSI-colored text fitting 60x18."""
    output = main.render_once()
    assert "\x1b[" in output
    assert output.endswith(main.RESET) or main.RESET in output
    plain_lines = strip_ansi(output).splitlines()
    assert 1 <= len(plain_lines) <= main.HEIGHT
    for idx, line in enumerate(plain_lines):
        assert len(line) <= main.WIDTH, f"Line {idx} too wide: {len(line)}"
    assert "REINDEER" in "\n".join(plain_lines)


def test_render_frame_partial_and_out_of_bounds_spark() -> None:
    """render_frame handles empty, partial, and out-of-bounds spark safely."""
    empty_frame = main.render_frame(set(), [], tick=3, show_title=False)
    assert len(strip_ansi(empty_frame).splitlines()) == main.HEIGHT

    partial = main.render_frame(
        {"head", "nose"},
        [("head", "nose", 0.5), ("head", "ant_b1", 0.0)],
        tick=5,
        spark_pos=(-1, 99),
    )
    plain_lines = strip_ansi(partial).splitlines()
    assert len(plain_lines) == main.HEIGHT
    assert all(len(line) <= main.WIDTH for line in plain_lines)


def test_cli_once_subprocess() -> None:
    """Running main.py --once prints a colored picture and exits 0 quickly."""
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0
    assert "\x1b[" in proc.stdout
    lines = strip_ansi(proc.stdout).splitlines()
    assert 1 <= len(lines) <= main.HEIGHT
    assert all(len(line) <= main.WIDTH for line in lines)


def test_animation_exits_cleanly_on_keyboard_interrupt() -> None:
    """Animation restores cursor and exits cleanly when interrupted."""
    with patch("time.sleep", side_effect=KeyboardInterrupt):
        main.run_animation(frame_delay=0.0)
