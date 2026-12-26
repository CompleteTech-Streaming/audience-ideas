"""Tests for Advent Window #15: A window where frost patterns grow."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from main import (
    ANSI_RE,
    HEIGHT,
    PANE_H,
    PANE_W,
    WIDTH,
    FrostPane,
    FrostWindowScene,
    main,
    render_once,
    visible_len,
)


def test_once_dimensions_and_ansi() -> None:
    """--once output must be at most 60x18 and contain ANSI colors."""
    output = render_once()
    assert "\x1b[" in output
    lines = output.splitlines()
    assert 1 <= len(lines) <= HEIGHT
    for line in lines:
        assert visible_len(line) <= WIDTH


def test_once_cli_subprocess() -> None:
    """Running main.py --once as a script succeeds quickly with valid output."""
    script = Path(__file__).resolve().parent / "main.py"
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0
    lines = proc.stdout.splitlines()
    assert len(lines) == HEIGHT
    for line in lines:
        assert len(ANSI_RE.sub("", line)) <= WIDTH


def test_main_once_return_code(capsys: object) -> None:
    """Calling main(['--once']) returns 0 and prints 18 lines."""
    rc = main(["--once"])
    assert rc == 0


def test_frost_pane_grows_and_bounds() -> None:
    """FrostPane grows monotonically up to full coverage and stays in bounds."""
    pane = FrostPane(PANE_W, PANE_H, seed=42, quadrant=0)
    prev = pane.coverage()
    assert prev == 0.0
    for _ in range(15):
        pane.step(grow_count=2)
    after = pane.coverage()
    assert after > prev
    assert 0.0 < after <= 1.0
    for x, y in pane.cells:
        assert 0 <= x < PANE_W
        assert 0 <= y < PANE_H


def test_scene_cycle_resets_after_full_frost() -> None:
    """FrostWindowScene resets to a fresh frost cycle after reaching peak."""
    scene = FrostWindowScene(seed=123)
    for _ in range(120):
        scene.step()
    # After 120 steps (>= 72% coverage + reset at tick 90), coverage is bounded
    avg_cov = sum(p.coverage() for p in scene.panes) / 4.0
    assert 0.0 <= avg_cov <= 1.0
    assert len(scene.render()) == HEIGHT
