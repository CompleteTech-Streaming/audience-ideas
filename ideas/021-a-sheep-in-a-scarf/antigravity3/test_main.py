"""Tests for A sheep in a scarf counting snowflakes."""

from __future__ import annotations

import io
import re
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

import main

ANSI_RE = re.compile(r"\033\[[0-9;?]*[a-zA-Z]")
MAIN_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_once_cli_dimensions_colour_and_speed() -> None:
    """--once prints a coloured picture <= 60x18 and exits within 2 seconds."""
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    elapsed = time.monotonic() - start

    assert proc.returncode == 0
    assert elapsed < 2.0
    assert "\033[" in proc.stdout

    lines = proc.stdout.splitlines()
    assert len(lines) == main.HEIGHT
    for line in lines:
        visible = strip_ansi(line)
        assert len(visible) <= main.WIDTH
        assert len(visible) == main.WIDTH


def test_canvas_ignores_out_of_bounds() -> None:
    """Canvas.put and Canvas.text safely ignore out-of-bounds coordinates."""
    canvas = main.Canvas(10, 5)
    canvas.put(-1, 0, "X", main.FG_RED)
    canvas.put(10, 0, "X", main.FG_RED)
    canvas.put(0, -1, "X", main.FG_RED)
    canvas.put(0, 5, "X", main.FG_RED)
    canvas.put(2, 2, "AB", main.FG_RED)  # multi-char ignored
    canvas.text(8, 1, "hello", main.FG_WHITE)

    rendered = strip_ansi(canvas.render())
    lines = rendered.splitlines()
    assert len(lines) == 5
    assert all(len(line) == 10 for line in lines)
    assert lines[1].endswith("he")


def test_scene_snowflakes_count_and_wrap() -> None:
    """Stepping the scene lands snowflakes, increments count, and wraps x."""
    scene = main.Scene(seed=7)
    assert scene.count == 0

    for _ in range(40):
        scene.step()
        for flake in scene.flakes:
            assert 1 <= flake.x <= main.WIDTH - 2
            assert 1 <= flake.y < main.HEIGHT - 3

    assert scene.count > 0


def test_scene_large_count_stays_within_60x18() -> None:
    """Even with large snowflake counts, the rendered frame stays 60x18."""
    scene = main.Scene(seed=1)
    for count in (0, 10, 25, 999, 12345):
        scene.count = count
        rendered = scene.draw().render()
        lines = rendered.splitlines()
        assert len(lines) == main.HEIGHT
        for line in lines:
            assert len(strip_ansi(line)) <= main.WIDTH


def test_run_animation_handles_ctrl_c_cleanly() -> None:
    """KeyboardInterrupt exits run_animation cleanly and restores the cursor."""
    buf = io.StringIO()
    with patch.object(sys, "stdout", buf), patch.object(
        main.time, "sleep", side_effect=KeyboardInterrupt
    ):
        code = main.run_animation(fps=10.0, seed=42)

    output = buf.getvalue()
    assert code == 0
    assert main.SHOW_CURSOR in output
    assert "Goodnight, little sheep!" in output
