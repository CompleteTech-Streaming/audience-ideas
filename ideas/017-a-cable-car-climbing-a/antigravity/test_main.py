"""Tests for the cable car climbing a mountain at dusk animation."""

from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

from main import HEIGHT, WIDTH, build_frame, cable_y_at, main, render_once

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_frame_dimensions_and_ansi() -> None:
    for idx in (0, 30, 55, 100, 119):
        lines = build_frame(frame_idx=idx, total_frames=120)
        assert len(lines) == HEIGHT
        for line in lines:
            assert "\x1b[" in line
            visible = strip_ansi(line)
            assert len(visible) == WIDTH


def test_cable_monotonic_climb() -> None:
    # As x increases from valley to summit, y decreases (climbs upward)
    y_left = cable_y_at(8)
    y_mid = cable_y_at(26)
    y_right = cable_y_at(45)
    assert y_left > y_mid > y_right


def test_render_once_contains_cabin_and_moon() -> None:
    output = render_once()
    visible = strip_ansi(output)
    lines = visible.splitlines()
    assert len(lines) == HEIGHT
    assert all(len(line) == WIDTH for line in lines)
    assert "☾" in visible
    assert "┌─┴─┐" in visible
    assert "└─" in visible


def test_cli_once_flag_fast_and_clean() -> None:
    script = Path(__file__).with_name("main.py")
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=2.0,
        check=True,
    )
    elapsed = time.monotonic() - start
    assert elapsed < 2.0
    assert proc.stderr == ""
    assert "\x1b[" in proc.stdout
    lines = strip_ansi(proc.stdout).splitlines()
    assert len(lines) == HEIGHT
    assert all(len(line) <= WIDTH for line in lines)


def test_main_invalid_arg_exits_nonzero() -> None:
    try:
        main(["--not-a-real-flag"])
    except SystemExit as exc:
        assert exc.code != 0
    else:
        raise AssertionError("Expected SystemExit for invalid CLI flag")
