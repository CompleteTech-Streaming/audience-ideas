"""Tests for the sleigh polishing workshop scene."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

MODULE_DIR = Path(__file__).resolve().parent
MAIN_PATH = MODULE_DIR / "main.py"
if str(MODULE_DIR) not in sys.path:
    sys.path.insert(0, str(MODULE_DIR))

import main  # noqa: E402


def test_canvas_bounds_and_clipping() -> None:
    """Writing outside canvas bounds should be safely ignored."""
    canvas = main.Canvas(width=10, height=5)
    canvas.put(-1, 0, "X")
    canvas.put(10, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(0, 5, "X")
    canvas.write(8, 2, "HELLO", main.RED)

    rendered = canvas.render()
    lines = rendered.splitlines()
    assert len(lines) == 5
    for line in lines:
        assert len(main.strip_ansi(line)) == 10
    assert main.strip_ansi(lines[2]).endswith("HE")


def test_render_once_dimensions_and_ansi_colour() -> None:
    """--once picture must fit within 60x18 and include ANSI colour codes."""
    output = main.render_once()
    assert "\x1b[" in output
    assert main.RESET in output

    lines = output.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        visible = main.strip_ansi(line)
        assert len(visible) <= 60


def test_build_frame_progress_states() -> None:
    """Frames at 0%, 50%, and 100% polish should reflect progress accurately."""
    zero = main.build_frame(frame=0, polish=[0.0] * main.SLEIGH_POLISH_SPAN, elf_x=15)
    mid = main.build_frame(frame=2, polish=[0.6] * main.SLEIGH_POLISH_SPAN, elf_x=25)
    full = main.build_frame(
        frame=4, polish=[1.0] * main.SLEIGH_POLISH_SPAN, elf_x=45, sweep_x=28
    )

    assert "  0%" in main.strip_ansi(zero)
    assert "Applying sleigh wax" in main.strip_ansi(zero)
    assert " 60%" in main.strip_ansi(mid)
    assert "Buffing to a shine" in main.strip_ansi(mid)
    assert "100%" in main.strip_ansi(full)
    assert "Gleaming! Ready!" in main.strip_ansi(full)


def test_elf_clamped_within_frame() -> None:
    """Elf drawing should clamp safely at extreme x positions."""
    canvas = main.Canvas()
    main._draw_elf(canvas, elf_x=-10, buff_phase=0, done=False)
    main._draw_elf(canvas, elf_x=200, buff_phase=1, done=True)
    lines = canvas.render().splitlines()
    assert len(lines) == main.HEIGHT
    for line in lines:
        assert len(main.strip_ansi(line)) <= main.WIDTH


def test_cli_once_runs_and_exits_cleanly() -> None:
    """Running main.py --once via CLI should exit 0 within 2 seconds."""
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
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


def test_cli_invalid_flag_fails() -> None:
    """Passing an unknown flag should exit non-zero cleanly."""
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--not-a-real-flag"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode != 0
