"""Tests for the winter street lamp animation."""

from __future__ import annotations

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


def test_once_cli_output_dimensions_color_and_speed() -> None:
    script = Path(__file__).resolve().with_name("main.py")
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    elapsed = time.monotonic() - start

    assert proc.returncode == 0, proc.stderr
    assert elapsed < 2.0
    assert "\x1b[" in proc.stdout, "Expected ANSI colour codes in --once output"

    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for idx, line in enumerate(lines):
        vis = strip_ansi(line)
        assert len(vis) <= 60, f"Line {idx} exceeded 60 chars: {len(vis)}"
    assert "4/4" in strip_ansi(proc.stdout)


def test_lamps_switch_on_one_after_another() -> None:
    assert main.lamp_states_for_frame(0) == [0, 0, 0, 0]

    # Each lamp switches on in sequence before the next
    s1 = main.lamp_states_for_frame(12)
    s2 = main.lamp_states_for_frame(24)
    s3 = main.lamp_states_for_frame(36)
    s4 = main.lamp_states_for_frame(48)

    assert s1 == [2, 0, 0, 0]
    assert s2 == [2, 2, 0, 0]
    assert s3 == [2, 2, 2, 0]
    assert s4 == [2, 2, 2, 2]

    # Cycle wraps cleanly back to off
    assert main.lamp_states_for_frame(96) == [0, 0, 0, 0]


def test_canvas_bounds_and_render() -> None:
    c = main.Canvas(10, 4)
    c.put(-1, 0, "X")
    c.put(10, 0, "X")
    c.put(0, -1, "X")
    c.put(0, 4, "X")
    c.put_str(8, 1, "ABCD", main.WARM_YELLOW)

    rendered = c.render()
    lines = rendered.splitlines()
    assert len(lines) == 4
    assert strip_ansi(lines[1]) == "        AB"


def test_render_frame_dimensions_across_cycle() -> None:
    for frame in (0, 8, 20, 32, 44, 60, 85, 95):
        for interactive in (True, False):
            out = main.render_frame(frame, interactive=interactive)
            lines = out.splitlines()
            assert len(lines) == main.HEIGHT
            for line in lines:
                assert len(strip_ansi(line)) <= main.WIDTH


def test_run_animation_handles_ctrl_c_cleanly(capsys) -> None:
    with mock.patch.object(main.time, "sleep", side_effect=[None, KeyboardInterrupt]):
        main.run_animation(fps=60.0)
    captured = capsys.readouterr()
    assert main.HIDE_CURSOR in captured.out
    assert main.SHOW_CURSOR in captured.out
    assert main.RESET in captured.out
