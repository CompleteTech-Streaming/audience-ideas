"""Tests for the steam train crossing a bridge in a snowstorm."""

from __future__ import annotations

import io
import re
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import main as train_main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_once_cli_output_dimensions_and_color() -> None:
    """--once prints a coloured 60x18 picture and exits within 2 seconds."""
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
        visible = strip_ansi(line)
        assert len(visible) <= 60


def test_scene_respects_custom_dimensions() -> None:
    """SnowstormScene never exceeds the requested width or height."""
    scene = train_main.SnowstormScene(width=45, height=14, seed=7)
    scene.set_snapshot_state()
    lines = scene.render_lines()

    assert len(lines) == 14
    for line in lines:
        assert len(strip_ansi(line)) == 45


def test_step_moves_train_wraps_and_manages_steam_and_snow() -> None:
    """Stepping advances the train, emits puffs, wraps train_x, and bounds flakes."""
    scene = train_main.SnowstormScene(width=60, height=18, seed=123)
    initial_x = scene.train_x

    for _ in range(20):
        scene.step()

    assert scene.tick == 20
    assert scene.train_x > initial_x
    assert len(scene.puffs) > 0

    for flake in scene.flakes:
        assert 0.0 <= flake.x < scene.width
        assert 0.0 <= flake.y < scene.height

    # Force train past right edge and verify wrap-around
    scene.train_x = scene.width + 6.0
    scene.step()
    assert scene.train_x < 0.0
    assert scene.puffs == []


def test_main_handles_keyboard_interrupt_cleanly() -> None:
    """Ctrl+C (KeyboardInterrupt) exits 0 and restores terminal cursor."""
    fake_out = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", fake_out),
        mock.patch.object(train_main.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        rc = train_main.main([])

    assert rc == 0
    output = fake_out.getvalue()
    assert train_main.HIDE_CURSOR in output
    assert train_main.SHOW_CURSOR in output
    assert train_main.RESET in output


def test_parse_args() -> None:
    """CLI argument parser supports --once and default mode."""
    assert train_main.parse_args([]).once is False
    assert train_main.parse_args(["--once"]).once is True
