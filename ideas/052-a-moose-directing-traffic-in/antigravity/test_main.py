"""Tests for the moose directing traffic in a snowstorm."""

from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_canvas_clipping_and_render() -> None:
    canvas = main.Canvas(width=10, height=4)
    canvas.put(-2, 0, "ABCDEF", main.RED)
    canvas.put(8, 3, "XYZ", main.CYAN)
    canvas.put(0, 99, "IGNORED", main.WHITE)

    plain = canvas.render(use_color=False).splitlines()
    assert len(plain) == 4
    assert all(len(line) == 10 for line in plain)
    assert plain[0].startswith("CDEF")
    assert plain[3].endswith("XY")

    colored = canvas.render(use_color=True)
    assert "\033[" in colored
    assert strip_ansi(colored).splitlines() == plain


def test_snowflakes_wrap_within_bounds() -> None:
    flakes = main.create_snowflakes(count=20, seed=42)
    for _ in range(50):
        main.step_snowflakes(flakes, wind_gust=-0.5)
        for flake in flakes:
            assert 0 <= flake.x < main.WIDTH
            assert 0 <= flake.y < main.HEIGHT - 1


def test_vehicles_stop_and_go_by_phase() -> None:
    east = main.Vehicle(x=13.0, direction=1, kind="car", color=main.CYAN)
    west = main.Vehicle(x=39.0, direction=-1, kind="car", color=main.BRIGHT_YELLOW)

    stopped = main.update_vehicles([east, west], phase="STOP_LEFT")
    assert stopped[0] is True
    assert stopped[1] is False
    assert east.x == 13.0
    assert west.x < 39.0

    east2 = main.Vehicle(x=13.0, direction=1, kind="car", color=main.CYAN)
    west2 = main.Vehicle(x=39.0, direction=-1, kind="car", color=main.BRIGHT_YELLOW)
    stopped2 = main.update_vehicles([east2, west2], phase="STOP_RIGHT")
    assert stopped2[0] is False
    assert stopped2[1] is True
    assert east2.x > 13.0
    assert west2.x == 39.0


def test_render_frame_dimensions_both_phases() -> None:
    flakes = main.create_snowflakes(count=30, seed=1)
    vehicles = [
        main.Vehicle(x=13.0, direction=1, kind="car", color=main.CYAN),
        main.Vehicle(x=40.0, direction=-1, kind="car", color=main.BRIGHT_YELLOW),
    ]
    for frame in (0, 14):
        out = main.render_frame(frame=frame, flakes=flakes, vehicles=vehicles, use_color=True)
        lines = strip_ansi(out).splitlines()
        assert len(lines) <= main.HEIGHT
        assert all(len(line) <= main.WIDTH for line in lines)


def test_cli_once_flag() -> None:
    script = Path(__file__).with_name("main.py")
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=True,
    )
    elapsed = time.monotonic() - start
    assert elapsed < 2.0
    assert "\033[" in proc.stdout

    lines = strip_ansi(proc.stdout).splitlines()
    assert 1 <= len(lines) <= 18
    assert all(len(line) <= 60 for line in lines)
    assert "MOOSE XING" in "\n".join(lines)
