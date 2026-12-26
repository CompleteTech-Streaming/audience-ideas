"""Tests for the two-beavers ice hockey terminal scene."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import main

HERE = Path(__file__).resolve().parent
MAIN_PY = HERE / "main.py"


def test_once_cli_output_and_dimensions() -> None:
    """Running main.py --once prints a <=60x18 coloured picture within 2s."""
    proc = subprocess.run(
        [sys.executable, str(MAIN_PY), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0
    assert "\033[" in proc.stdout, "Expected ANSI colour codes in --once output"

    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= main.HEIGHT
    for line in lines:
        assert main.visible_len(line) <= main.WIDTH

    plain = main.strip_ansi(proc.stdout)
    assert "WINTER GAMES" in plain
    assert "TIMBER" in plain
    assert "BIRCH" in plain
    assert "●" in plain


def test_render_frame_exact_bounds() -> None:
    """Rendered frame has exactly 18 rows and 60 visible columns per row."""
    lines = main.render_frame(main.make_once_state())
    assert len(lines) == main.HEIGHT
    for line in lines:
        assert main.visible_len(line) == main.WIDTH


def test_canvas_clipping_and_transparency() -> None:
    """Canvas clips out-of-bounds writes and preserves background on spaces."""
    canvas = main.Canvas(width=10, height=4)
    canvas.put(0, 0, "ABCDEFGHIJ")
    canvas.put_nonspace(2, 0, " X Y ")
    canvas.put(-2, -1, "OUT")
    canvas.put(8, 10, "OUT")

    rendered = canvas.render()
    assert len(rendered) == 4
    assert main.strip_ansi(rendered[0]) == "ABCXEYGHIJ"


def test_long_commentary_does_not_overflow_width() -> None:
    """Very long commentary strings are clipped to fit within 60 columns."""
    state = main.make_once_state()
    state.commentary = "X" * 120
    lines = main.render_frame(state)
    assert len(lines) == main.HEIGHT
    for line in lines:
        assert main.visible_len(line) == main.WIDTH


def test_puck_bounces_off_top_and_bottom_boards() -> None:
    """Puck reverses vertical velocity when hitting top or bottom boards."""
    state = main.HockeyState(puck_x=29.0, puck_y=5.4, puck_vx=0.0, puck_vy=-0.8)
    state.step()
    assert state.puck_vy > 0

    state = main.HockeyState(puck_x=29.0, puck_y=13.6, puck_vx=0.0, puck_vy=0.8)
    state.step()
    assert state.puck_vy < 0


def test_goal_scoring_and_faceoff_reset() -> None:
    """Scoring a goal increments score, triggers celebration, then resets."""
    state = main.HockeyState(
        timber_score=0,
        birch_score=0,
        puck_x=52.0,
        puck_y=8.0,
        puck_vx=1.5,
        puck_vy=0.0,
    )
    state.step()
    assert state.timber_score == 1
    assert state.last_scorer == "TIMBER"
    assert state.goal_timer > 0

    # Render celebration frame safely
    celebration_lines = main.render_frame(state)
    assert len(celebration_lines) == main.HEIGHT
    assert all(main.visible_len(line) == main.WIDTH for line in celebration_lines)

    # Advance until faceoff reset
    for _ in range(state.goal_timer):
        state.step()
    assert state.goal_timer == 0
    assert state.puck_x == 29.0


def test_miss_outside_goal_mouth_bounces_without_scoring() -> None:
    """Puck hitting end boards above or below the goal mouth does not score."""
    state = main.HockeyState(
        timber_score=0,
        birch_score=0,
        puck_x=6.8,
        puck_y=12.5,
        puck_vx=-1.5,
        puck_vy=0.0,
    )
    state.step()
    assert state.birch_score == 0
    assert state.puck_vx > 0


def test_simulation_stays_within_bounds_over_many_steps() -> None:
    """Running 200 simulation steps keeps every rendered frame at 60x18."""
    state = main.HockeyState()
    for _ in range(200):
        state.step()
        lines = main.render_frame(state)
        assert len(lines) == main.HEIGHT
        for line in lines:
            assert main.visible_len(line) == main.WIDTH
