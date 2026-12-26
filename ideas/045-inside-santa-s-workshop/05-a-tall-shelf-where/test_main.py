"""Tests for the tall shelf good-night scene."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
SCRIPT_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    """Remove ANSI SGR escape sequences from a string."""
    return ANSI_RE.sub("", text)


def test_canvas_clips_out_of_bounds() -> None:
    canvas = main.Canvas(width=10, height=3)
    canvas.put(-2, 0, "HELLO", main.BRIGHT_RED)
    canvas.put(8, 1, "WORLD", main.BRIGHT_GREEN)
    canvas.put(0, -1, "SKIP", main.BRIGHT_YELLOW)
    canvas.put(0, 3, "SKIP", main.BRIGHT_YELLOW)

    lines = canvas.render()
    assert len(lines) == 3
    assert strip_ansi(lines[0]) == "LLO"
    assert strip_ansi(lines[1]) == "        WO"
    assert strip_ansi(lines[2]) == ""
    assert lines[0].endswith(main.RESET)
    assert lines[1].endswith(main.RESET)


def test_build_frame_dimensions_and_colors() -> None:
    for frame in range(12):
        lines = main.build_frame(frame)
        assert len(lines) <= main.HEIGHT
        assert any("\x1b[" in line for line in lines)
        for line in lines:
            visible = strip_ansi(line)
            assert len(visible) <= main.WIDTH


def test_toy_state_cycles() -> None:
    toy = main.TOYS[0]
    states = {main.toy_state(toy, f) for f in range(10)}
    assert states == {"wave", "rest", "sleepy"}


def test_parse_args_once_flag() -> None:
    assert main.parse_args(["--once"]).once is True
    assert main.parse_args([]).once is False


def test_main_once_in_process(capsys) -> None:
    rc = main.main(["--once"])
    assert rc == 0
    captured = capsys.readouterr()
    lines = captured.out.splitlines()
    assert 1 <= len(lines) <= 18
    assert any("\x1b[" in line for line in lines)
    for line in lines:
        assert len(strip_ansi(line)) <= 60


def test_cli_once_subprocess() -> None:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    assert any("\x1b[" in line for line in lines)
    for line in lines:
        assert len(strip_ansi(line)) <= 60
