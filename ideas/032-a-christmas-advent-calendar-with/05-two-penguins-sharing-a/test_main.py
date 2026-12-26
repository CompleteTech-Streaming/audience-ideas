"""Tests for Advent Calendar Door 05: Two penguins sharing a scarf."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_once_cli_outputs_valid_colored_frame() -> None:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0
    assert "\x1b[" in proc.stdout

    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        visible = strip_ansi(line)
        assert len(visible) <= 60


def test_render_frame_dimensions_across_animation_ticks() -> None:
    for tick in (0, 3, 4, 14, 15, 25):
        frame = main.render_frame(tick)
        lines = frame.splitlines()
        assert len(lines) == main.HEIGHT == 18
        for line in lines:
            assert len(strip_ansi(line)) == main.WIDTH == 60


def test_put_clips_out_of_bounds_safely() -> None:
    chars, colors = main.make_canvas()
    main.put(chars, colors, -1, 0, "HIDDEN", main.FG_RED)
    main.put(chars, colors, main.HEIGHT, 0, "HIDDEN", main.FG_RED)
    main.put(chars, colors, 0, -2, "ABCD", main.FG_GREEN)
    main.put(chars, colors, 1, main.WIDTH - 2, "WXYZ", main.FG_GOLD)

    assert chars[0][0] == "C"
    assert chars[0][1] == "D"
    assert chars[1][main.WIDTH - 2] == "W"
    assert chars[1][main.WIDTH - 1] == "X"


def test_main_once_returns_zero(capsys: object) -> None:
    code = main.main(["--once"])
    assert code == 0
