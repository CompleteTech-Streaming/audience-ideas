"""Tests for the goldfish bowl with a miniature Christmas tree."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_once_cli_outputs_colored_picture_within_bounds() -> None:
    """Running --once exits cleanly within 2s and fits 60x18 with ANSI colors."""
    result = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    assert "\033[" in result.stdout
    lines = result.stdout.splitlines()
    assert 1 <= len(lines) <= main.HEIGHT
    for line in lines:
        visible = strip_ansi(line)
        assert len(visible) <= main.WIDTH


def test_render_frame_dimensions_across_animation_cycle() -> None:
    """Every frame in a full animation cycle fits 60x18 and contains key elements."""
    for frame in range(0, 48, 3):
        rendered = main.render_frame(frame)
        lines = rendered.splitlines()
        assert len(lines) <= main.HEIGHT
        for line in lines:
            assert len(strip_ansi(line)) <= main.WIDTH
        plain = strip_ansi(rendered)
        # Bowl rim and water surface should always be present
        assert "╭" in plain and "╮" in plain
        assert "╰" in plain and "╯" in plain
        assert "~" in plain or "≈" in plain


def test_default_once_frame_shows_goldfish_and_tree() -> None:
    """The default --once frame displays both the goldfish and the tree clearly."""
    rendered = strip_ansi(main.render_frame(main.DEFAULT_ONCE_FRAME))
    assert any(fish in rendered for fish in ("><((°>", ">~((°>", "<°))><", "<°))~<"))
    assert "|_|" in rendered
    assert "/" in rendered and "\\" in rendered


def test_canvas_ignores_out_of_bounds_and_multi_char() -> None:
    """Canvas.put safely ignores out-of-bounds coordinates and non-1-char strings."""
    canvas = main.Canvas(10, 5)
    canvas.put(-1, 0, "X", main.GLASS)
    canvas.put(10, 0, "X", main.GLASS)
    canvas.put(0, -1, "X", main.GLASS)
    canvas.put(0, 5, "X", main.GLASS)
    canvas.put(2, 2, "AB", main.GLASS)
    canvas.put(2, 2, "", main.GLASS)
    lines = canvas.render()
    assert all(line == "" for line in lines)


def test_fish_stays_inside_bowl_bounds() -> None:
    """The goldfish stays within the bowl interior across all frames."""
    for frame in range(48):
        fx, fy, _, _ = main.fish_pose(frame)
        assert fy in main.BOWL_BOUNDS
        lx, rx = main.BOWL_BOUNDS[fy]
        # At least part of the fish sprite is inside the bowl
        assert fx + 5 > lx and fx < rx
