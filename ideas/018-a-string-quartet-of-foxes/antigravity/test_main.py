"""Tests for the Fox String Quartet terminal animation."""

from __future__ import annotations

import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences to measure visible terminal width."""
    return ANSI_RE.sub("", text)


def test_once_flag_cli() -> None:
    """`main.py --once` prints a 60x18 colored picture and exits within 2s."""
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

    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert len(strip_ansi(line)) <= 60


def test_canvas_bounds_and_empty_check() -> None:
    """Out-of-bounds writes are ignored and colored spaces count as occupied."""
    canvas = main.Canvas(10, 5)
    canvas.put(-1, 0, "X")
    canvas.put(10, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(0, 5, "X")
    canvas.put_str(8, 0, "ABCD", transparent=False)

    assert canvas.is_empty(0, 0)
    assert not canvas.is_empty(-1, 0)
    assert not canvas.is_empty(8, 0)

    canvas.put(2, 2, " ", main.C_FOX)
    assert not canvas.is_empty(2, 2)

    rendered = canvas.render()
    assert len(rendered) == 5
    for line in rendered:
        assert len(strip_ansi(line)) == 10


def test_render_frame_dimensions_and_animation() -> None:
    """All frames fit 60x18 and animate over time."""
    seen_frames: set[str] = set()
    for frame in range(24):
        lines = main.render_frame(frame)
        assert len(lines) == 18
        for line in lines:
            assert len(strip_ansi(line)) <= 60
        seen_frames.add("\n".join(lines))

    assert len(seen_frames) > 4


def test_animation_sigint_exits_cleanly() -> None:
    """Sending Ctrl+C (SIGINT) to the animation exits cleanly and restores cursor."""
    proc = subprocess.Popen(
        [sys.executable, str(SCRIPT_PATH)],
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
            proc.wait()

    assert proc.returncode == 0
    assert stderr == ""
    assert main.SHOW_CURSOR in stdout
    assert main.RESET in stdout
