"""Tests for the street musician accordion snow animation."""

from __future__ import annotations

import io
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

import main


def test_once_cli_outputs_valid_60x18_color_frame() -> None:
    script = Path(__file__).with_name("main.py")
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    elapsed = time.monotonic() - start

    assert proc.returncode == 0
    assert elapsed < 2.0
    assert "\x1b[" in proc.stdout

    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= main.HEIGHT
    for line in lines:
        assert main.visible_length(line) <= main.WIDTH


def test_render_frame_dimensions_and_accordion_motion() -> None:
    flakes = main.create_snowflakes()
    frames = [main.render_frame(flakes, tick) for tick in range(8)]

    for frame in frames:
        lines = frame.splitlines()
        assert len(lines) == main.HEIGHT
        for line in lines:
            assert main.visible_length(line) == main.WIDTH

    plain_frames = [main.ANSI_RE.sub("", f) for f in frames]
    assert any("█│█▌" in f for f in plain_frames)
    assert any("█/\\/\\/█▌" in f for f in plain_frames)


def test_step_snowflakes_advances_and_wraps() -> None:
    flakes = [
        main.Snowflake(x=5.0, y=0.0, speed=0.5, drift=0.1, char="*", color=main.FG_SNOW_BRIGHT),
        main.Snowflake(x=59.9, y=main.HEIGHT - 2.1, speed=0.5, drift=0.3, char="+", color=main.FG_SNOW_SOFT),
    ]
    main.step_snowflakes(flakes, tick=0)

    assert flakes[0].y > 0.0
    assert 0.0 <= flakes[0].x < main.WIDTH
    assert flakes[1].y == 0.0
    assert 0.0 <= flakes[1].x < main.WIDTH


def test_canvas_bounds_and_skip_space() -> None:
    canvas = main.Canvas(width=5, height=3)
    canvas.put(-1, 0, "X")
    canvas.put(5, 0, "X")
    canvas.put(0, 3, "X")
    canvas.text(1, 1, "AB", main.FG_COIN)
    canvas.text(1, 1, " C", main.FG_SNOW_BRIGHT, skip_space=True)

    plain = main.ANSI_RE.sub("", canvas.render()).splitlines()
    assert plain == ["     ", " AC  ", "     "]


def test_run_animation_handles_keyboard_interrupt_cleanly() -> None:
    buf = io.StringIO()
    with patch("sys.stdout", buf), patch("time.sleep", side_effect=KeyboardInterrupt):
        main.run_animation(fps=100.0)

    output = buf.getvalue()
    assert main.HIDE_CURSOR in output
    assert main.SHOW_CURSOR in output
    assert output.endswith(main.RESET + main.SHOW_CURSOR + "\n")


def test_run_animation_max_frames_stops() -> None:
    buf = io.StringIO()
    with patch("sys.stdout", buf), patch("time.sleep"):
        main.run_animation(fps=100.0, max_frames=3)

    output = buf.getvalue()
    body = output.removeprefix(main.HIDE_CURSOR + main.CLEAR_HOME)
    assert body.count(main.HOME) == 3
    assert main.SHOW_CURSOR in output
