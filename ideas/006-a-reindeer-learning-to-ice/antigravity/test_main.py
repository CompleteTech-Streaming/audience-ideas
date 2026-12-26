"""Tests for Pip the reindeer's ice-skating terminal animation."""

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
SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences to measure visible terminal width."""
    return ANSI_RE.sub("", text)


def test_once_cli_output_and_speed() -> None:
    """--once prints one 60x18 ANSI-colored picture and exits within 2s."""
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
    assert "\x1b[" in proc.stdout

    lines = proc.stdout.rstrip("\n").split("\n")
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert len(strip_ansi(line)) <= 60


def test_canvas_clipping_and_reset() -> None:
    """Canvas ignores out-of-bounds writes and closes open ANSI colors."""
    canvas = main.Canvas(10, 4)
    canvas.put(-1, 0, "X", main.FG_RED)
    canvas.put(10, 0, "X", main.FG_RED)
    canvas.put(0, -1, "X", main.FG_RED)
    canvas.put(0, 4, "X", main.FG_RED)
    canvas.text(8, 2, "HELLO", main.FG_CYAN)

    rendered = canvas.render()
    lines = rendered.split("\n")
    assert len(lines) == 4
    for line in lines:
        assert len(strip_ansi(line)) == 10
    assert strip_ansi(lines[2]).endswith("HE")
    assert lines[2].endswith(main.RESET)


def test_all_story_phases_fit_60x18() -> None:
    """Every tick in the 96-tick story loop fits within 60x18."""
    trail: list[tuple[int, int]] = []
    seen_poses: set[str] = set()
    for tick in range(96):
        _, _, pose, _, _, balance = main.scene_state(tick)
        seen_poses.add(pose)
        assert 1 <= balance <= 5

        frame = main.render_frame(tick, trail)
        lines = frame.split("\n")
        assert len(lines) == 18
        for line in lines:
            assert len(strip_ansi(line)) <= 60

    assert seen_poses == {"step", "wobble", "slip", "tumble", "glide", "twirl"}


def test_animation_handles_ctrl_c_cleanly() -> None:
    """KeyboardInterrupt exits cleanly and restores cursor and color."""
    fake_out = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", fake_out),
        mock.patch("time.sleep", side_effect=KeyboardInterrupt),
    ):
        main.run_animation(frame_delay=0.0)

    output = fake_out.getvalue()
    assert "\x1b[?25l" in output
    assert "\x1b[?25h" in output
    assert output.endswith(main.RESET + "\x1b[?25h\n")
