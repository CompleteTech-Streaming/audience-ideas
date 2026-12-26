#!/usr/bin/env python3
"""Tests for the winter street lamp animation."""

from __future__ import annotations

import io
from pathlib import Path
import re
import subprocess
import sys
import time
from unittest import mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import main as winter_street  # noqa: E402

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_once_cli_output_and_dimensions() -> None:
    """--once prints a <=60x18 colored picture and exits within 2 seconds."""
    script = Path(__file__).resolve().parent / "main.py"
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
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert len(strip_ansi(line)) <= 60

    plain = strip_ansi(proc.stdout)
    assert "5/5" in plain


def test_lamp_levels_switch_on_sequentially() -> None:
    """Lamps start off and switch on one after another from left to right."""
    assert winter_street.lamp_levels(0) == [0.0] * len(winter_street.LAMP_XS)

    first_on_frames: list[int] = []
    for idx in range(len(winter_street.LAMP_XS)):
        found = None
        for f in range(winter_street.CYCLE_FRAMES):
            if winter_street.lamp_levels(f)[idx] >= 0.8:
                found = f
                break
        assert found is not None
        first_on_frames.append(found)

    assert first_on_frames == sorted(first_on_frames)
    assert len(set(first_on_frames)) == len(winter_street.LAMP_XS)
    assert winter_street.lamp_levels(0, all_on=True) == [1.0] * len(
        winter_street.LAMP_XS
    )


def test_render_frame_dimensions_and_large_frame() -> None:
    """Rendered frames always fit within 60x18 even at boundary frame indices."""
    flakes = winter_street.make_snowflakes()
    for frame in (0, 15, 65, 100_000):
        output = winter_street.render_frame(frame=frame, flakes=flakes, all_on=False)
        lines = output.splitlines()
        assert len(lines) == winter_street.HEIGHT
        for line in lines:
            assert len(strip_ansi(line)) <= winter_street.WIDTH


def test_step_snowflakes_keeps_bounds() -> None:
    """Snowflakes wrap cleanly within the sky bounds."""
    flakes = winter_street.make_snowflakes(count=20, seed=42)
    for frame in range(120):
        winter_street.step_snowflakes(flakes, frame)
        for flake in flakes:
            assert 0.0 <= flake.x < winter_street.WIDTH
            assert 0.0 <= flake.y < winter_street.HEIGHT - 2


def test_run_animation_handles_keyboard_interrupt() -> None:
    """Ctrl+C (KeyboardInterrupt) ends the animation cleanly and restores cursor."""
    buf = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", buf),
        mock.patch.object(
            winter_street.time, "sleep", side_effect=KeyboardInterrupt
        ),
    ):
        winter_street.run_animation(fps=10.0)

    out = buf.getvalue()
    assert winter_street.HIDE_CURSOR in out
    assert winter_street.SHOW_CURSOR in out
    assert out.endswith(winter_street.RESET + winter_street.SHOW_CURSOR + "\n")


def test_parse_args_rejects_unknown_flag() -> None:
    """Unknown CLI flags exit with a non-zero SystemExit."""
    assert winter_street.parse_args([]).once is False
    assert winter_street.parse_args(["--once"]).once is True
    with pytest.raises(SystemExit):
        winter_street.parse_args(["--unknown-flag"])
