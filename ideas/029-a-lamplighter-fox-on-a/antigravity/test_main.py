"""Tests for the lamplighter fox terminal animation."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import main as app

MAIN_PATH = Path(__file__).resolve().parent / "main.py"


def test_once_cli_output_and_dimensions() -> None:
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= app.HEIGHT
    assert "\x1b[" in proc.stdout  # Must include ANSI colour sequences
    for line in lines:
        assert len(app.strip_ansi(line)) <= app.WIDTH


def test_main_once_entrypoint() -> None:
    assert app.main(["--once"]) == 0


def test_render_frame_dimensions_across_full_cycle() -> None:
    flakes = app.make_snowflakes()
    for tick in range(app.CYCLE_TICKS):
        lines = app.render_frame(tick, flakes=flakes)
        assert len(lines) == app.HEIGHT
        for line in lines:
            assert line.endswith(app.RESET)
            assert len(app.strip_ansi(line)) == app.WIDTH


def test_canvas_clips_out_of_bounds_writes() -> None:
    canvas = app.Canvas(width=10, height=5)
    canvas.put(-5, -1, "X", fg=208)
    canvas.put(10, 5, "Y", fg=208)
    canvas.put_str(8, 2, "HELLO", fg=255)
    canvas.fill_rect(-3, -2, 20, 10, ".", fg=250, bg=17)
    lines = canvas.render_lines()
    assert len(lines) == 5
    for line in lines:
        assert len(app.strip_ansi(line)) == 10


def test_lamps_light_progressively_and_fox_stays_in_bounds() -> None:
    assert app.lamp_lit_states(0) == [False, False, False]
    seen_states: list[list[bool]] = []
    for tick in range(app.CYCLE_TICKS):
        fox_x, is_lighting, lamp_idx = app.fox_timeline(tick)
        assert 0 <= fox_x < app.WIDTH - 7
        if is_lighting:
            assert lamp_idx in (0, 1, 2)
            assert fox_x == app.LAMP_XS[lamp_idx] - 10
        state = app.lamp_lit_states(tick)
        if not seen_states or seen_states[-1] != state:
            seen_states.append(state)

    assert seen_states == [
        [False, False, False],
        [True, False, False],
        [True, True, False],
        [True, True, True],
    ]


def test_snowflakes_are_deterministic() -> None:
    assert app.make_snowflakes(count=12, seed=7) == app.make_snowflakes(
        count=12, seed=7
    )
