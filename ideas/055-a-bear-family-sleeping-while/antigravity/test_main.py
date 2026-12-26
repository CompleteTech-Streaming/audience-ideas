"""Tests for the sleeping bear family terminal animation."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

from main import (
    HEIGHT,
    WIDTH,
    BearDenScene,
    Canvas,
    is_inside_den,
    main,
    render_once,
    roof_y_at,
)

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_canvas_dimensions_and_clipping() -> None:
    canvas = Canvas(WIDTH, HEIGHT)
    # Out-of-bounds writes should be ignored safely
    canvas.set(-1, 0, "X")
    canvas.set(WIDTH, 0, "X")
    canvas.set(0, -1, "X")
    canvas.set(0, HEIGHT, "X")
    canvas.draw_text(WIDTH - 2, 0, "HELLO")

    rendered = strip_ansi(canvas.render())
    lines = rendered.split("\n")
    assert len(lines) == HEIGHT
    assert all(len(line) == WIDTH for line in lines)
    assert lines[0].endswith("HE")


def test_den_geometry_helpers() -> None:
    assert is_inside_den(35, 12) is True
    assert is_inside_den(10, 12) is False
    assert is_inside_den(57, 12) is False
    assert is_inside_den(35, 5) is False
    assert is_inside_den(35, 16) is False

    assert roof_y_at(26) == 5
    assert roof_y_at(40) == 4
    assert roof_y_at(56) == 5
    assert roof_y_at(10) is None
    assert roof_y_at(59) is None


def test_scene_step_accumulates_snow_and_stays_bounded() -> None:
    scene = BearDenScene(seed=123)
    initial_total = sum(scene.ground_snow)

    for _ in range(120):
        scene.step()

    assert scene.frame == 120
    assert sum(scene.ground_snow) > initial_total
    assert all(0.0 <= h <= 34.0 for h in scene.ground_snow)
    assert all(0.0 <= h <= 8.0 for h in scene.roof_snow.values())
    assert len(scene.zzzs) <= 10


def test_render_once_dimensions_and_content() -> None:
    output = render_once()
    assert "\x1b[38;5;" in output
    assert "\x1b[0m" in output

    plain = strip_ansi(output)
    lines = plain.split("\n")
    assert len(lines) == HEIGHT
    assert all(len(line) <= WIDTH for line in lines)
    # Three sleeping bears should be visible
    assert plain.count("-.-") == 3


def test_main_once_cli_subprocess() -> None:
    script_path = Path(__file__).with_name("main.py")
    proc = subprocess.run(
        [sys.executable, str(script_path), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=True,
    )
    assert proc.returncode == 0
    plain_lines = strip_ansi(proc.stdout).rstrip("\n").split("\n")
    assert len(plain_lines) <= HEIGHT
    assert all(len(line) <= WIDTH for line in plain_lines)
    assert "\x1b[" in proc.stdout


def test_main_once_direct() -> None:
    assert main(["--once"]) == 0
