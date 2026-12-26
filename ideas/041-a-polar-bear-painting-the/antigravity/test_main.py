"""Tests for the polar bear painting the northern lights program."""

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


def test_build_frame_dimensions_and_ansi() -> None:
    for phase in (-2.5, 0.0, 0.4, 3.14, 100.0):
        lines = main.build_frame(phase)
        assert len(lines) == main.HEIGHT == 18
        for line in lines:
            assert "\x1b[" in line
            assert line.endswith(main.RESET)
            assert len(strip_ansi(line)) == main.WIDTH == 60


def test_canvas_ignores_out_of_bounds() -> None:
    canvas = main.Canvas(10, 5)
    canvas.set(-1, 0, "X")
    canvas.set(10, 0, "X")
    canvas.set(0, -1, "X")
    canvas.set(0, 5, "X")
    rendered = canvas.render()
    assert len(rendered) == 5
    for line in rendered:
        assert strip_ansi(line) == " " * 10


def test_parse_args() -> None:
    assert main.parse_args(["--once"]).once is True
    assert main.parse_args([]).once is False


def test_once_cli_subprocess() -> None:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert "\x1b[" in line
        assert len(strip_ansi(line)) <= 60


def test_run_animation_exits_cleanly_on_keyboard_interrupt() -> None:
    buf = io.StringIO()
    with mock.patch.object(sys, "stdout", buf), mock.patch.object(
        main.time, "sleep", side_effect=KeyboardInterrupt
    ):
        main.run_animation(fps=12.0)

    output = buf.getvalue()
    assert main.HIDE_CURSOR in output
    assert main.SHOW_CURSOR in output
    assert output.endswith(main.RESET + main.SHOW_CURSOR + "\n")
