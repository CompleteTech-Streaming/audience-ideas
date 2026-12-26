"""Tests for Santa's Workshop Steam Engine."""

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


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_once_cli_output_bounds_and_color() -> None:
    script = Path(__file__).with_name("main.py")
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    elapsed = time.monotonic() - start
    assert elapsed < 2.0
    assert "\033[" in proc.stdout, "Expected ANSI color codes in --once output"

    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        visible = strip_ansi(line)
        assert len(visible) <= 60, f"Line exceeds 60 cols ({len(visible)}): {visible!r}"
    assert "Ctrl+C" in strip_ansi(proc.stdout)


def test_render_frame_dimensions_across_cycle() -> None:
    frames = [main.render_frame(t) for t in range(24)]
    for t, lines in enumerate(frames):
        assert len(lines) == 18, f"Tick {t} had {len(lines)} lines"
        for line in lines:
            visible = strip_ansi(line)
            assert len(visible) <= 60, f"Tick {t} line too wide: {len(visible)}"

    # Ensure the animation actually progresses
    assert len({"\n".join(f) for f in frames}) > 1


def test_canvas_clips_out_of_bounds() -> None:
    c = main.Canvas(width=10, height=4)
    c.put(-1, 0, "X", main.RED)
    c.put(10, 0, "Y", main.RED)
    c.put(0, -1, "Z", main.RED)
    c.put(0, 4, "W", main.RED)
    c.text(-2, 1, "HELLO_WORLD_LONG", main.GREEN)

    lines = c.render_lines()
    assert len(lines) == 4
    for line in lines:
        assert len(strip_ansi(line)) == 10
    assert strip_ansi(lines[1]) == "LLO_WORLD_"


def test_run_animation_ctrl_c_exits_cleanly() -> None:
    buf = io.StringIO()
    calls = 0

    def fake_sleep(_delay: float) -> None:
        nonlocal calls
        calls += 1
        if calls >= 2:
            raise KeyboardInterrupt

    with mock.patch.object(sys, "stdout", buf), mock.patch.object(
        time, "sleep", side_effect=fake_sleep
    ):
        main.run_animation(fps=10.0)

    output = buf.getvalue()
    assert "\033[?25l" in output
    assert "\033[?25h" in output
    assert output.endswith("\n")
