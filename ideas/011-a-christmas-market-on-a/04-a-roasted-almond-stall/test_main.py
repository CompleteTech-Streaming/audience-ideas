"""Tests for the roasted almond stall terminal scene."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from unittest import mock

import main

SCRIPT_PATH = Path(__file__).with_name("main.py")


def test_frame_fits_within_60_by_18() -> None:
    """Every rendered frame must fit in at most 60 columns and 18 rows."""
    for frame in range(12):
        output = main.build_frame(frame)
        lines = output.splitlines()
        assert len(lines) <= 18
        for line in lines:
            visible = main.strip_ansi(line)
            assert len(visible) <= 60


def test_frame_contains_ansi_colors() -> None:
    """Rendered output must include ANSI color codes and reset sequences."""
    output = main.build_frame(0)
    assert "\x1b[" in output
    assert main.RESET in output


def test_turning_pan_rotates_across_frames() -> None:
    """The stirring paddle in the pan should rotate through all 4 angles."""
    frames = [main.strip_ansi(main.build_frame(f)) for f in (0, 2, 4, 6)]
    assert len(set(frames)) == 4

    # Center row (y=10) at horizontal angle (frame 0) has '────'
    row10_f0 = frames[0].splitlines()[10]
    assert "────" in row10_f0

    # Vertical angle (frame 4) has '│' at pan center (x=37) on row 9 and 11
    lines_f4 = frames[2].splitlines()
    assert lines_f4[9][37] == "│"
    assert lines_f4[11][37] == "│"


def test_canvas_ignores_out_of_bounds_writes() -> None:
    """Drawing outside the 60x18 canvas should safely clip without errors."""
    canvas = main.Canvas(10, 5)
    canvas.put(-1, 0, "X")
    canvas.put(10, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(0, 5, "X")
    canvas.text(8, 2, "HELLO")
    rendered = main.strip_ansi(canvas.render()).splitlines()
    assert len(rendered) == 5
    assert all(len(row) == 10 for row in rendered)
    assert rendered[2].endswith("HE")


def test_main_once_cli_subprocess() -> None:
    """Running main.py --once prints a colored 60x18 picture and exits 0."""
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0
    assert "\x1b[" in proc.stdout
    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert len(main.strip_ansi(line)) <= 60


def test_animation_handles_keyboard_interrupt_cleanly(capsys: object) -> None:
    """Animation loop exits cleanly on Ctrl+C and restores the cursor."""
    with mock.patch.object(main.time, "sleep", side_effect=[None, KeyboardInterrupt]):
        rc = main.run_animation(fps=10.0)
    assert rc == 0
    captured = capsys.readouterr()
    assert "\x1b[?25l" in captured.out
    assert "\x1b[?25h" in captured.out
