"""Tests for the winter street lamp animation."""

from __future__ import annotations

import io
import re
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_once_cli_dimensions_and_color() -> None:
    """--once prints a 60x18 colored picture and finishes within 2 seconds."""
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
    assert "\033[" in proc.stdout

    plain_lines = strip_ansi(proc.stdout).splitlines()
    assert 1 <= len(plain_lines) <= main.HEIGHT
    assert len(plain_lines) == main.HEIGHT
    for line in plain_lines:
        assert len(line) <= main.WIDTH


def test_lamps_switch_on_sequentially() -> None:
    """Lamps start off and switch on one after another from left to right."""
    assert main.compute_lamp_levels(0) == [0.0, 0.0, 0.0, 0.0]

    first_on_tick: list[int] = []
    for idx in range(len(main.LAMP_XS)):
        tick = next(
            t for t in range(100) if main.compute_lamp_levels(t)[idx] >= 0.85
        )
        first_on_tick.append(tick)

    assert first_on_tick == sorted(first_on_tick)
    assert len(set(first_on_tick)) == len(main.LAMP_XS)

    # At tick 50 all four lamps are brightly lit
    assert main.compute_lamp_levels(50) == [1.0, 1.0, 1.0, 1.0]
    # Cycle wraps smoothly
    assert main.compute_lamp_levels(100) == main.compute_lamp_levels(0)


def test_put_str_clips_safely() -> None:
    """put_str ignores out-of-bounds coordinates without raising."""
    canvas = main.make_canvas(10, 4)
    main.put_str(canvas, -2, 0, "hello", main.C_SNOW)
    main.put_str(canvas, 8, 3, "world", main.C_SNOW)
    main.put_str(canvas, 0, -1, "skip", main.C_SNOW)
    main.put_str(canvas, 0, 4, "skip", main.C_SNOW)

    assert "".join(c.ch for c in canvas[0][:3]) == "llo"
    assert "".join(c.ch for c in canvas[3][8:]) == "wo"


def test_render_frame_changes_with_lamp_state() -> None:
    """Rendering with lamps off vs lamps on produces distinct frames."""
    off_frame = main.render_frame(tick=0, lamp_levels=[0.0, 0.0, 0.0, 0.0])
    on_frame = main.render_frame(tick=0, lamp_levels=[1.0, 1.0, 1.0, 1.0])

    assert off_frame != on_frame
    assert len(strip_ansi(on_frame).splitlines()) == main.HEIGHT


def test_run_animation_restores_terminal_on_keyboard_interrupt() -> None:
    """run_animation exits cleanly and restores cursor on KeyboardInterrupt."""
    buf = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", buf),
        mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        main.run_animation(fps=10.0)

    output = buf.getvalue()
    assert main.HIDE_CURSOR in output
    assert main.SHOW_CURSOR in output
    assert output.endswith(main.RESET + main.SHOW_CURSOR + "\n")
