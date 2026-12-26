"""Tests for Advent Calendar Door 23: Santa's boots disappearing into a chimney."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import main as chimney_main

HERE = Path(__file__).resolve().parent
MAIN_PATH = HERE / "main.py"
ANSI_RE = re.compile(r"\x1b\[[0-9;]*[mKJH]")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_once_cli_output_and_dimensions() -> None:
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    assert proc.returncode == 0
    assert "\x1b[" in proc.stdout

    lines = proc.stdout.rstrip("\n").split("\n")
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert len(strip_ansi(line)) <= 60


def test_canvas_bounds_and_empty_char() -> None:
    canvas = chimney_main.Canvas(10, 4)
    canvas.put(-1, 0, "X")
    canvas.put(10, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(0, 4, "X")
    canvas.put(2, 2, "")
    canvas.text(8, 1, "ABCD", chimney_main.C_SUIT_RED)

    rendered = canvas.render()
    lines = rendered.split("\n")
    assert len(lines) == 4
    for line in lines:
        assert len(strip_ansi(line)) == 10
    assert strip_ansi(lines[1]).endswith("AB")
    assert rendered.count(chimney_main.RESET) >= 1


def test_render_frame_bounds_across_full_cycle() -> None:
    for tick in range(40):
        frame = chimney_main.render_frame(tick=tick, once=False)
        lines = frame.split("\n")
        assert len(lines) == 18
        for line in lines:
            assert len(strip_ansi(line)) <= 60


def test_boots_disappear_into_chimney() -> None:
    # At tick 0, Santa's boots are high above the chimney
    early = strip_ansi(chimney_main.render_frame(tick=0, once=False))
    assert "▄▄▄▄▄" in early

    # At tick 32, Santa has disappeared into the chimney
    late = strip_ansi(chimney_main.render_frame(tick=32, once=False))
    assert "▄▄▄▄▄" not in late
    assert "░▓▓▓░" not in late


def test_main_once_entrypoint(capsys: object) -> None:
    exit_code = chimney_main.main(["--once"])
    assert exit_code == 0
