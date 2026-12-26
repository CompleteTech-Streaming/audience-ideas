"""Tests for the snow globe terminal animation."""

from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

from main import (
    CX,
    CY,
    HEIGHT,
    WIDTH,
    SnowGlobe,
    build_once_frame,
    inside_globe,
    main,
    run_animation,
)

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_once_cli_dimensions_and_color() -> None:
    script = Path(__file__).with_name("main.py")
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

    lines = proc.stdout.rstrip("\n").splitlines()
    assert 1 <= len(lines) <= HEIGHT
    for line in lines:
        assert len(strip_ansi(line)) <= WIDTH

    plain = strip_ansi(proc.stdout)
    assert "WINTER GLOBE" in plain


def test_main_once_return_code(capsys) -> None:
    rc = main(["--once"])
    assert rc == 0
    captured = capsys.readouterr()
    assert "\x1b[" in captured.out
    lines = captured.out.rstrip("\n").splitlines()
    assert len(lines) <= HEIGHT


def test_inside_globe_boundaries() -> None:
    assert inside_globe(CX, CY)
    assert not inside_globe(0.0, 0.0)
    assert not inside_globe(WIDTH - 1.0, HEIGHT - 1.0)


def test_shake_and_slow_settle() -> None:
    globe = SnowGlobe(seed=42, num_flakes=40)
    globe.shake(duration=1.0)
    assert globe.shake_timer > 0.0
    assert globe.swirl_energy == 1.0
    assert all(not f.settled for f in globe.flakes)

    # Step through shake phase; all flakes must remain inside the glass
    for _ in range(20):
        globe.step(0.05)
        for f in globe.flakes:
            assert inside_globe(f.x, f.y, margin=0.95)

    assert globe.shake_timer == 0.0

    # Step until settling completes (before next auto-shake at 14s)
    for _ in range(230):
        globe.step(0.05)

    assert globe.swirl_energy == 0.0
    settled_count = sum(1 for f in globe.flakes if f.settled)
    assert settled_count >= 35
    assert globe.status_text() == "Peaceful & settled"


def test_auto_shake_cycle_restarts() -> None:
    globe = SnowGlobe(seed=7, num_flakes=20)
    globe.cycle_time = globe.cycle_period - 0.02
    globe.step(0.05)
    assert globe.shake_timer > 0.0
    assert globe.swirl_energy == 1.0


def test_build_once_frame_fits_60x18() -> None:
    frame = build_once_frame()
    lines = frame.splitlines()
    assert len(lines) <= HEIGHT
    for line in lines:
        assert len(strip_ansi(line)) <= WIDTH


def test_run_animation_bounded_frames(capsys) -> None:
    rc = run_animation(seed=1, max_frames=2)
    assert rc == 0
    captured = capsys.readouterr()
    # Cursor hidden at start and restored on exit
    assert "\x1b[?25l" in captured.out
    assert "\x1b[?25h" in captured.out
