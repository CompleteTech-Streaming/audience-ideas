"""Tests for the otter sliding down a frozen river animation."""

from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_frame_dimensions_across_ticks() -> None:
    """Every rendered frame fits strictly within 60 columns by 18 rows."""
    for tick in range(0, 80):
        lines = main.render_frame(tick)
        assert len(lines) == 18
        for line in lines:
            visible = strip_ansi(line)
            assert len(visible) <= 60


def test_canvas_out_of_bounds_ignored() -> None:
    """Canvas safely ignores writes outside its bounds."""
    canvas = main.Canvas(10, 5)
    canvas.put(-1, 0, "X", main.COL_SNOW)
    canvas.put(10, 0, "X", main.COL_SNOW)
    canvas.put(0, -1, "X", main.COL_SNOW)
    canvas.put(0, 5, "X", main.COL_SNOW)
    canvas.text(-2, 2, "HELLO", main.COL_SNOW)
    lines = canvas.render_lines()
    assert len(lines) == 5
    assert [strip_ansi(line) for line in lines] == [
        "          ",
        "          ",
        "LLO       ",
        "          ",
        "          ",
    ]


def test_jump_arc_symmetry_and_bounds() -> None:
    """Otter jump lifts up smoothly during ramp phase and stays grounded otherwise."""
    jumping_0, lift_0 = main.is_jumping(0)
    assert not jumping_0 and lift_0 == 0

    jumping_peak, lift_peak = main.is_jumping(18)
    assert jumping_peak and lift_peak == 2

    # Different expression when airborne vs sliding
    grounded = strip_ansi("\n".join(main.render_frame(2)))
    airborne = strip_ansi("\n".join(main.render_frame(18)))
    assert "o.o" in grounded
    assert "^.^" in airborne


def test_once_cli_outputs_colour_within_bounds_and_fast() -> None:
    """Running main.py --once prints a coloured <=60x18 picture and exits quickly."""
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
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
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert len(strip_ansi(line)) <= 60


def test_run_animation_exits_cleanly_on_keyboard_interrupt() -> None:
    """Ctrl+C (KeyboardInterrupt) stops the animation and restores the cursor."""
    with mock.patch("main.time.sleep", side_effect=KeyboardInterrupt):
        with mock.patch("sys.stdout") as fake_stdout:
            main.run_animation(fps=15.0)
            written = "".join(call.args[0] for call in fake_stdout.write.call_args_list)
            assert "\033[?25l" in written
            assert "\033[?25h" in written
