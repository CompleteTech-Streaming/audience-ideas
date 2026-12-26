"""Tests for the snowplough terminal animation."""

from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

from main import (
    HEIGHT,
    WIDTH,
    Canvas,
    SnowploughScene,
    run_once,
    snow_char_and_color,
)

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_once_cli_outputs_60x18_colour_picture_quickly() -> None:
    """`main.py --once` prints a 60x18 colour picture and exits within 2 seconds."""
    main_path = Path(__file__).with_name("main.py")
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(main_path), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=True,
    )
    elapsed = time.monotonic() - start
    assert elapsed < 2.0
    assert "\x1b[" in proc.stdout, "Expected ANSI colour codes in --once output"

    lines = proc.stdout.rstrip("\n").split("\n")
    assert len(lines) == HEIGHT
    for line in lines:
        plain = strip_ansi(line)
        assert len(plain) <= WIDTH
        assert len(plain) == WIDTH


def test_canvas_ignores_out_of_bounds_and_renders_plain() -> None:
    """Canvas safely ignores out-of-bounds writes and supports plain rendering."""
    canvas = Canvas(width=10, height=4)
    canvas.put(-1, 0, "X")
    canvas.put(10, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(0, 4, "X")
    canvas.put_str(8, 1, "ABCD")

    rendered = canvas.render(use_color=False)
    lines = rendered.split("\n")
    assert len(lines) == 4
    assert all(len(line) == 10 for line in lines)
    assert lines[1].endswith("AB")


def test_snow_char_and_color_edge_depths() -> None:
    """snow_char_and_color handles zero, negative, and high depths."""
    assert snow_char_and_color(-0.5)[0] == " "
    assert snow_char_and_color(0.0)[0] == " "
    assert snow_char_and_color(5.0)[0] == "█"
    ch, color = snow_char_and_color(1.0, lit=True)
    assert ch == "░"
    assert color != ""


def test_plough_clears_snow_and_turns_around() -> None:
    """Plough clears snow ahead of it, turns around at edges, and renders both ways."""
    scene = SnowploughScene(seed=123)
    initial_lower_total = sum(scene.lower_snow)
    assert initial_lower_total > 0

    saw_left_dir = False
    for _ in range(180):
        scene.step()
        frame = strip_ansi(scene.render_frame(use_color=False))
        lines = frame.split("\n")
        assert len(lines) == HEIGHT
        assert all(len(line) == WIDTH for line in lines)
        assert 0 <= scene.cleared_percentage() <= 100
        if scene.plough_dir == -1:
            saw_left_dir = True
            break

    assert saw_left_dir, "Plough should turn around to clear the upper lane"
    # After clearing the lower lane, it should have much less snow than initially.
    assert sum(scene.lower_snow) < initial_lower_total


def test_snow_keeps_falling_onto_cleared_road() -> None:
    """Cleared road cells gradually accumulate snow again over time."""
    scene = SnowploughScene(seed=99)
    scene.upper_snow = [0.0] * WIDTH
    scene.plough_dir = 1
    scene.plough_x = -20.0  # Keep plough off upper lane while snow falls

    for _ in range(60):
        scene.step()

    assert sum(scene.upper_snow) > 0.5


def test_run_once_helper_matches_dimensions() -> None:
    """run_once returns a valid 60x18 frame."""
    frame = run_once(use_color=True)
    assert "\x1b[" in frame
    lines = strip_ansi(frame).split("\n")
    assert len(lines) == HEIGHT
    assert all(len(line) == WIDTH for line in lines)
