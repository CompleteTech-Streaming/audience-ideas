"""Tests for the dusk cable car terminal animation."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from unittest import mock

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_once_cli_dimensions_and_color() -> None:
    script = Path(__file__).with_name("main.py")
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    assert "\x1b[" in proc.stdout, "Expected ANSI color codes in --once output"
    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        visible = strip_ansi(line)
        assert len(visible) <= 60


def test_canvas_out_of_bounds_is_safe() -> None:
    canvas = main.Canvas()
    canvas.put(-1, 0, "X", 255)
    canvas.put(60, 0, "X", 255)
    canvas.put(0, -1, "X", 255)
    canvas.put(0, 18, "X", 255)
    rendered = strip_ansi(canvas.render())
    assert "X" not in rendered


def test_geometry_bounds_and_climb() -> None:
    assert main.cable_y(50.0) < main.cable_y(6.0)
    for x in range(main.WIDTH):
        assert 0 <= main.distant_ridge_y(x) < main.HEIGHT
        assert 0 <= main.foreground_slope_y(x) < main.HEIGHT


def test_build_frame_across_cycle() -> None:
    for frame in (0, 30, 62, 95, 110):
        out = main.build_frame(frame)
        lines = out.splitlines()
        assert len(lines) == 18
        for line in lines:
            assert len(strip_ansi(line)) == 60


def test_animation_handles_keyboard_interrupt_cleanly() -> None:
    with mock.patch("main.time.sleep", side_effect=KeyboardInterrupt):
        with mock.patch("sys.stdout") as fake_stdout:
            rc = main.main([])
    assert rc == 0
    written = "".join(call.args[0] for call in fake_stdout.write.call_args_list)
    assert main.HIDE_CURSOR in written
    assert main.SHOW_CURSOR in written
    assert main.RESET in written
