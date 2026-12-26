"""Tests for Santa's sleigh racing across a city skyline."""

from __future__ import annotations

import io
import re
import subprocess
import sys
from pathlib import Path
from unittest import mock

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_once_cli_output_fits_60x18_and_has_color() -> None:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    assert proc.returncode == 0
    assert "\033[" in proc.stdout

    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        visible = strip_ansi(line)
        assert len(visible) <= 60


def test_render_frame_dimensions_across_full_cycle() -> None:
    # Cover sleigh entering on left, crossing center, exiting right, and wrapping
    for tick in (0, 1, 10, 29, 42, 65, 94, 120, 250):
        lines = main.render_frame(tick)
        assert len(lines) == main.HEIGHT
        for line in lines:
            visible = strip_ansi(line)
            assert len(visible) == main.WIDTH


def test_canvas_clips_out_of_bounds_and_handles_empty() -> None:
    canvas = main.Canvas(width=10, height=4)
    canvas.put(-1, 0, "X", main.C_MOON)
    canvas.put(10, 0, "X", main.C_MOON)
    canvas.put(0, -1, "X", main.C_MOON)
    canvas.put(0, 4, "X", main.C_MOON)
    canvas.put(2, 1, "", main.C_MOON)
    canvas.put_str(8, 2, "ABCD", main.C_STAR)

    lines = canvas.to_lines()
    assert len(lines) == 4
    plain = [strip_ansi(line) for line in lines]
    assert plain[0] == " " * 10
    assert plain[1] == " " * 10
    assert plain[2] == "        AB"
    assert plain[3] == " " * 10


def test_run_animation_exits_cleanly_on_ctrl_c() -> None:
    buf = io.StringIO()
    calls = 0

    def fake_sleep(_delay: float) -> None:
        nonlocal calls
        calls += 1
        if calls >= 2:
            raise KeyboardInterrupt

    with mock.patch.object(sys, "stdout", buf), mock.patch.object(
        main.time, "sleep", side_effect=fake_sleep
    ):
        rc = main.run_animation(delay=0.0)

    assert rc == 0
    out = buf.getvalue()
    assert main.HIDE_CURSOR in out
    assert main.SHOW_CURSOR in out
    assert main.RESET in out


def test_main_once_entrypoint() -> None:
    buf = io.StringIO()
    with mock.patch.object(sys, "stdout", buf):
        rc = main.main(["--once"])
    assert rc == 0
    lines = buf.getvalue().splitlines()
    assert len(lines) == main.HEIGHT
    assert all(len(strip_ansi(line)) <= main.WIDTH for line in lines)
