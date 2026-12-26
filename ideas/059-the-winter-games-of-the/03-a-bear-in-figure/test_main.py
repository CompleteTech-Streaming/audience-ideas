"""Tests for the figure skating bear terminal scene."""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import main

HERE = Path(__file__).resolve().parent


def test_all_routine_frames_fit_60x18() -> None:
    """Every frame in the routine must fit within 60 columns by 18 rows."""
    for tick in range(main.ROUTINE_LENGTH):
        lines = main.render_frame(tick)
        assert len(lines) <= main.HEIGHT
        assert len(lines) == main.HEIGHT
        for line in lines:
            assert main.visible_len(line) <= main.WIDTH


def test_routine_phases_and_wraparound() -> None:
    """Routine progresses through glide, jump, spin, finale and wraps cleanly."""
    phases = {main.build_state(t).phase for t in range(main.ROUTINE_LENGTH)}
    assert phases == {"glide", "jump", "spin", "finale"}
    assert main.build_state(0) == main.build_state(main.ROUTINE_LENGTH)


def test_all_poses_have_valid_sprites() -> None:
    """Every pose produced by build_state has a valid non-empty sprite."""
    pose_keys = {main.build_state(t).pose_key for t in range(main.ROUTINE_LENGTH)}
    for key in pose_keys:
        sprite = main.get_bear_sprite(key)
        assert len(sprite) == 6
        assert any(ch != " " for row in sprite for ch, _ in row)


def test_pad_ansi_truncates_and_pads_safely() -> None:
    """pad_ansi enforces exact visible width even with ANSI color codes."""
    short = f"{main.CYAN}hi{main.RESET}"
    padded = main.pad_ansi(short, 10)
    assert main.visible_len(padded) == 10

    long_text = f"{main.YELLOW}" + ("*" * 30) + main.RESET
    truncated = main.pad_ansi(long_text, 12)
    assert main.visible_len(truncated) == 12
    assert truncated.endswith(main.RESET)


def test_once_cli_outputs_colored_picture_quickly() -> None:
    """`main.py --once` prints a colored <=60x18 picture within 2 seconds."""
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(HERE / "main.py"), "--once"],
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
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert main.visible_len(line) <= 60


def test_invalid_cli_argument_fails() -> None:
    """Unknown CLI flags should exit with a non-zero status."""
    proc = subprocess.run(
        [sys.executable, str(HERE / "main.py"), "--not-a-flag"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode != 0
