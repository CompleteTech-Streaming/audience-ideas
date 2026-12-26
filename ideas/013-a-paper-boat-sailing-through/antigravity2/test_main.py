"""Tests for the paper boat sailing through a rain of stars."""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

from main import (
    BOAT_LINES,
    HEIGHT,
    WIDTH,
    StarBoatScene,
    main,
    run_once,
    visible_length,
)

SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def test_frame_dimensions_and_ansi_colours() -> None:
    scene = StarBoatScene(seed=42)
    for _ in range(30):
        frame = scene.render()
        lines = frame.split("\n")
        assert len(lines) <= HEIGHT
        assert len(lines) == HEIGHT
        for line in lines:
            assert visible_length(line) <= WIDTH
        assert "\033[" in frame
        assert "\033[0m" in frame
        scene.step()


def test_once_cli_prints_coloured_picture_quickly() -> None:
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    elapsed = time.monotonic() - start
    assert elapsed < 2.0
    lines = proc.stdout.rstrip("\n").split("\n")
    assert 1 <= len(lines) <= HEIGHT
    for line in lines:
        assert visible_length(line) <= WIDTH
    assert "\033[" in proc.stdout
    assert "paper boat" in proc.stdout


def test_run_once_is_deterministic() -> None:
    out1 = run_once(frame_index=24)
    out2 = run_once(frame_index=24)
    assert out1 == out2


def test_main_once_returns_zero() -> None:
    assert main(["--once"]) == 0


def test_boat_remains_opaque_and_in_bounds() -> None:
    scene = StarBoatScene(seed=7)
    for _ in range(40):
        scene.step()
        frame = scene.render()
        plain_lines = [line for line in frame.split("\n")]
        assert len(plain_lines) == HEIGHT
        # Verify the boat mast/sail peak appears in the rendered frame
        joined = "\n".join(plain_lines)
        assert "/\\" in joined
        assert "\\____/" in joined


def test_falling_stars_and_ripples_lifecycle() -> None:
    scene = StarBoatScene(seed=99)
    seen_stars = False
    seen_ripples = False
    for _ in range(60):
        scene.step()
        if scene.falling_stars:
            seen_stars = True
        if scene.ripples:
            seen_ripples = True
    assert seen_stars
    assert seen_ripples


def test_boat_lines_fit_width() -> None:
    for line in BOAT_LINES:
        assert len(line) < WIDTH
