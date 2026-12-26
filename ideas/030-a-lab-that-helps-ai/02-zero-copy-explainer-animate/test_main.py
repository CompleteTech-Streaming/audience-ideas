"""Tests for the zero-copy explainer."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import main as zc

MAIN_PATH = Path(__file__).with_name("main.py")


def test_visible_len_and_pad_ansi() -> None:
    colored = f"{zc.BRIGHT_GREEN}hello{zc.RESET}"
    assert zc.visible_len(colored) == 5
    padded = zc.pad_ansi(colored, 10)
    assert zc.visible_len(padded) == 10
    assert padded.endswith("     ")


def test_step_simulation_byte_counts() -> None:
    state = zc.SimState()
    for _ in range(16):
        state = zc.step_simulation(state)

    assert state.bytes_moved_zc == 0
    # Over 16 ticks (4 full 4-tick cycles), 4 GPU->RAM and 4 RAM->GPU hops occur.
    assert state.bytes_moved_copy == 8 * zc.FRAME_BYTES
    assert state.zc_analyzed == 8
    assert state.copy_analyzed == 3
    assert state.copy_to_gpu == 4

    # On tick 17 (phase 1), frame 4 completes its return to GPU AI Vision.
    state = zc.step_simulation(state)
    assert state.copy_analyzed == 4


def test_render_frame_dimensions_all_phases() -> None:
    state = zc.SimState()
    for _ in range(20):
        state = zc.step_simulation(state)
        rendered = zc.render_frame(state, use_color=True)
        lines = rendered.splitlines()
        assert len(lines) == zc.HEIGHT
        for line in lines:
            assert zc.visible_len(line) <= zc.WIDTH
        assert "\x1b[" in rendered


def test_render_frame_no_color_and_large_numbers() -> None:
    state = zc.SimState(
        tick=4000,
        zc_decoded=2001,
        zc_analyzed=2000,
        copy_decoded=1001,
        copy_to_ram=1000,
        copy_in_ram=None,
        copy_to_gpu=None,
        copy_analyzed=999,
        bytes_moved_zc=0,
        bytes_moved_copy=2000 * zc.FRAME_BYTES,
    )
    plain = zc.render_frame(state, use_color=False)
    assert "\x1b[" not in plain
    lines = plain.splitlines()
    assert len(lines) == zc.HEIGHT
    for line in lines:
        assert len(line) <= zc.WIDTH


def test_cli_once_flag() -> None:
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
    assert 1 <= len(lines) <= zc.HEIGHT
    for line in lines:
        assert zc.visible_len(line) <= zc.WIDTH
    assert "Moved: 0 B" in zc.ANSI_RE.sub("", proc.stdout)
