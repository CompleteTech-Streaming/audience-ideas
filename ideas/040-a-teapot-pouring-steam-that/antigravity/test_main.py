"""Tests for the teapot pouring steam into snowflakes terminal animation."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
SCRIPT_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_once_cli_outputs_valid_colored_frame() -> None:
    """Running main.py --once prints a colored <=60x18 picture and exits quickly."""
    result = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert result.returncode == 0
    assert "\033[" in result.stdout

    lines = result.stdout.rstrip("\n").split("\n")
    assert 1 <= len(lines) <= main.HEIGHT
    for line in lines:
        visible = strip_ansi(line)
        assert len(visible) <= main.WIDTH


def test_generate_once_frame_dimensions_and_determinism() -> None:
    """generate_once_frame returns a deterministic 60x18 frame."""
    frame_a = main.generate_once_frame(seed=7, steps=30)
    frame_b = main.generate_once_frame(seed=7, steps=30)
    assert frame_a == frame_b

    lines = frame_a.split("\n")
    assert len(lines) == main.HEIGHT
    for line in lines:
        assert len(strip_ansi(line)) == main.WIDTH


def test_particle_transitions_steam_to_snowflake() -> None:
    """Particles transition from warm steam to cooling mist to snowflakes."""
    p = main.Particle(
        x=main.SPOUT_X,
        y=main.SPOUT_Y,
        vx=1.0,
        vy=-0.3,
        age=0,
        phase_offset=0.0,
        variant=0,
    )
    _, steam_color = p.glyph_and_color()
    assert steam_color == main.WARM_WHITE

    for tick in range(14):
        p.step(tick)
    _, mist_color = p.glyph_and_color()
    assert mist_color == main.ICE_CYAN

    for tick in range(14, 30):
        p.step(tick)
    glyph, snow_color = p.glyph_and_color()
    assert glyph in {"❄", "*", "✦", "✧", "×"}
    assert snow_color in {main.ICE_BLUE, main.SNOW_WHITE, main.DEEP_BLUE}


def test_particle_bounds_check() -> None:
    """is_alive returns False when a particle leaves the 60x16 sky area."""
    inside = main.Particle(10.0, 5.0, 0.0, 0.0, 0, 0.0, 0)
    assert inside.is_alive()

    off_right = main.Particle(float(main.WIDTH), 5.0, 0.0, 0.0, 0, 0.0, 0)
    off_bottom = main.Particle(10.0, float(main.HEIGHT - 2), 0.0, 0.0, 0, 0.0, 0)
    off_top = main.Particle(10.0, -0.5, 0.0, 0.0, 0, 0.0, 0)
    assert not off_right.is_alive()
    assert not off_bottom.is_alive()
    assert not off_top.is_alive()


def test_canvas_put_clips_out_of_bounds_safely() -> None:
    """put_char and put_text ignore out-of-bounds writes without raising."""
    canvas = main.create_canvas(10, 4)
    main.put_char(canvas, -1, 0, "X", main.RED)
    main.put_char(canvas, 10, 0, "X", main.RED)
    main.put_char(canvas, 0, 4, "X", main.RED)
    main.put_text(canvas, 8, 1, "HELLO", main.GOLD)

    assert len(canvas) == 4
    assert all(len(row) == 10 for row in canvas)
    assert canvas[1][8][0] == "H"
    assert canvas[1][9][0] == "E"
