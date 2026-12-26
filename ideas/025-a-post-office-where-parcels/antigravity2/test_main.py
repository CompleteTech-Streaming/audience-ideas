"""Tests for Northwood Post Office conveyor belt animation."""

from __future__ import annotations

from pathlib import Path
import re
import signal
import subprocess
import sys
import time

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
MAIN_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_canvas_clips_out_of_bounds_safely() -> None:
    canvas = main.Canvas(width=60, height=18)
    canvas.put(-5, 0, "ABCDEF", main.BRIGHT_RED)
    canvas.put(58, 17, "WXYZ", main.BRIGHT_GREEN)
    canvas.put(0, -1, "NOPE", main.YELLOW)
    canvas.put(0, 18, "NOPE", main.YELLOW)

    lines = canvas.render_lines()
    assert len(lines) == 18
    for line in lines:
        assert len(strip_ansi(line)) == 60
    assert strip_ansi(lines[0]).startswith("F")
    assert strip_ansi(lines[17]).endswith("WX")


def test_sim_spawns_stamps_and_sorts_parcels() -> None:
    sim = main.PostOfficeSim()
    for _ in range(120):
        sim.step()
        lines = sim.render()
        assert len(lines) == main.HEIGHT
        for line in lines:
            assert len(strip_ansi(line)) <= main.WIDTH

    assert sim.stamped_count >= 3
    assert sim.sorted_count >= 2
    assert sim.express_count >= 1
    assert len(sim.parcels) >= 1


def test_parcels_are_stamped_only_once() -> None:
    sim = main.PostOfficeSim()
    parcel = main.Parcel(x=main.SCANNER_X - 3, kind="air")
    sim.parcels = [parcel]
    for _ in range(10):
        sim.step()
    assert parcel.stamped is True
    assert sim.stamped_count == 1


def test_cli_once_outputs_colored_60x18_picture() -> None:
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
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
    assert "NORTHWOOD POST OFFICE" in plain
    assert "MAIL" in plain


def test_cli_animation_handles_sigint_cleanly() -> None:
    proc = subprocess.Popen(
        [sys.executable, str(MAIN_PATH)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        time.sleep(0.35)
        proc.send_signal(signal.SIGINT)
        stdout, stderr = proc.communicate(timeout=2)
    finally:
        if proc.poll() is None:
            proc.kill()

    assert proc.returncode == 0
    assert "Traceback" not in stderr
    assert "Post office closed" in stdout
