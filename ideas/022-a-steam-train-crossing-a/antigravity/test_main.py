"""Tests for the steam train crossing a bridge in a snowstorm."""

from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_canvas_clipping_and_dimensions() -> None:
    canvas = main.Canvas()
    canvas.set(-5, 0, "X")
    canvas.set(main.WIDTH, 0, "X")
    canvas.set(0, -1, "X")
    canvas.set(0, main.HEIGHT, "X")
    canvas.draw_text(main.WIDTH - 2, 5, "HELLO", main.COL_HEADLAMP)

    plain = canvas.render(use_color=False)
    assert len(plain) == main.HEIGHT
    assert all(len(line) == main.WIDTH for line in plain)
    assert plain[5].endswith("HE")


def test_scene_step_wraps_and_bounds_steam() -> None:
    scene = main.Scene(seed=123)
    for _ in range(300):
        scene.step()
    assert len(scene.steam) < 120
    assert -4.0 <= scene.train_front_x <= main.WIDTH + 60.0


def test_build_once_frame_dimensions_and_color() -> None:
    lines = main.build_once_frame()
    assert len(lines) == main.HEIGHT
    assert any("\033[" in line for line in lines)
    for line in lines:
        visible = strip_ansi(line)
        assert len(visible) == main.WIDTH


def test_cli_once_flag() -> None:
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

    output_lines = proc.stdout.splitlines()
    assert 1 <= len(output_lines) <= main.HEIGHT
    assert any("\033[" in line for line in output_lines)
    for line in output_lines:
        assert len(strip_ansi(line)) <= main.WIDTH
