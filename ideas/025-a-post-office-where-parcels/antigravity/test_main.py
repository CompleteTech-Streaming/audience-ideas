"""Tests for the post office conveyor belt animation."""

from __future__ import annotations

import io
import re
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

import main as app

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_once_cli_output_and_timing() -> None:
    script = Path(__file__).with_name("main.py")
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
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


def test_canvas_clips_out_of_bounds() -> None:
    c = app.Canvas(width=60, height=18)
    c.put(-5, 0, "X", app.RED)
    c.put(65, 0, "X", app.RED)
    c.put(0, -1, "X", app.RED)
    c.put(0, 25, "X", app.RED)
    c.text(58, 1, "ABCD", app.GREEN)

    rendered = c.render()
    lines = rendered.splitlines()
    assert len(lines) == 18
    for line in lines:
        assert len(strip_ansi(line)) == 60
    assert strip_ansi(lines[1]).endswith("AB")


def test_parcel_lifecycle_stamp_and_sort() -> None:
    sim = app.PostOfficeSim(seed=1)
    assert sim.spawn_parcel() is True
    assert len(sim.parcels) == 1
    initial_sorted = sim.sorted_count

    # Cannot immediately spawn another overlapping parcel
    assert sim.spawn_parcel() is False

    # Step until the first parcel is stamped and then sorted
    stamped_seen = False
    for _ in range(80):
        sim.step()
        if any(p.parcel_id == 1 and p.stamped for p in sim.parcels):
            stamped_seen = True
        if sim.sorted_count > initial_sorted:
            break

    assert stamped_seen is True
    assert sim.sorted_count > initial_sorted


def test_long_simulation_bounds_and_no_overlap() -> None:
    sim = app.PostOfficeSim(seed=42)
    for _ in range(500):
        sim.step()
        # Verify parcels are strictly ordered without overlap
        for i in range(len(sim.parcels) - 1):
            newer = sim.parcels[i + 1]
            older = sim.parcels[i]
            # Either newer is to the left of older or older is to the left of newer
            # Since parcels are appended in order and move at uniform speed 1/tick:
            assert newer.right < older.x or older.right < newer.x

        frame = app.render_frame(sim)
        lines = frame.splitlines()
        assert len(lines) == 18
        for line in lines:
            assert len(strip_ansi(line)) <= 60


def test_animation_exits_cleanly_on_keyboard_interrupt() -> None:
    buf = io.StringIO()
    with (
        patch.object(sys, "stdout", buf),
        patch.object(app.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        rc = app.run_animation(fps=10.0, seed=3)

    assert rc == 0
    output = buf.getvalue()
    assert "\x1b[?25l" in output
    assert "\x1b[?25h" in output
