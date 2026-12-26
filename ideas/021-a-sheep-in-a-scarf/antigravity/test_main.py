"""Tests for A sheep in a scarf counting snowflakes."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from main import (
    HEIGHT,
    WIDTH,
    Canvas,
    Scene,
    main,
    run_once,
    strip_ansi,
)

HERE = Path(__file__).resolve().parent
MAIN_PY = HERE / "main.py"


def test_once_dimensions_and_ansi_color() -> None:
    output = run_once()
    assert "\033[" in output, "Expected ANSI color codes in --once output"
    lines = output.splitlines()
    assert len(lines) == HEIGHT
    for idx, line in enumerate(lines):
        plain = strip_ansi(line)
        assert len(plain) == WIDTH, f"Line {idx} width {len(plain)} != {WIDTH}"


def test_once_cli_subprocess_fast_and_clean() -> None:
    proc = subprocess.run(
        [sys.executable, str(MAIN_PY), "--once"],
        capture_output=True,
        text=True,
        timeout=2.0,
        check=True,
    )
    lines = proc.stdout.rstrip("\n").splitlines()
    assert len(lines) <= HEIGHT
    assert all(len(strip_ansi(line)) <= WIDTH for line in lines)
    assert "Sheep Counting Snowflakes" in strip_ansi(proc.stdout)


def test_canvas_bounds_ignore_out_of_range() -> None:
    c = Canvas()
    c.put(-1, 0, "X")
    c.put(WIDTH, 0, "X")
    c.put(0, -1, "X")
    c.put(0, HEIGHT, "X")
    rendered = strip_ansi(c.render())
    assert "X" not in rendered


def test_scene_counts_falling_snowflakes() -> None:
    scene = Scene(seed=7)
    initial_count = scene.count
    for _ in range(60):
        scene.step()
    assert scene.count > initial_count
    assert scene.frame == 60
    # All snowflakes stay within valid horizontal bounds
    for flake in scene.flakes:
        assert 1.0 <= flake.x <= WIDTH - 2


def test_main_once_exit_code(capsys: object) -> None:
    rc = main(["--once"])
    assert rc == 0
