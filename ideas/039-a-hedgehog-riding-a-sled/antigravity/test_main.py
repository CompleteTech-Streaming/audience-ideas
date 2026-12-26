"""Tests for Moonlit Sledding hedgehog animation."""

from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
MAIN_PATH = Path(__file__).resolve().parent / "main.py"


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_render_frame_dimensions_and_ansi() -> None:
    for frame in (0, 5, 12, 47, 120):
        output = main.render_frame(frame)
        assert "\033[" in output
        lines = output.split("\n")
        assert len(lines) == main.HEIGHT
        for line in lines:
            assert line.endswith(main.RESET)
            visible = strip_ansi(line)
            assert len(visible) == main.WIDTH


def test_canvas_bounds_safety() -> None:
    canvas = main.Canvas(60, 18)
    canvas.put(-1, 0, "X", main.RESET)
    canvas.put(60, 0, "X", main.RESET)
    canvas.put(0, -1, "X", main.RESET)
    canvas.put(0, 18, "X", main.RESET)
    canvas.put(5, 5, "AB", main.RESET)  # multi-char ignored
    assert canvas.chars[5][5] == " "
    assert canvas.bg_at(-5, -5) == main.SKY_BG
    assert canvas.bg_at(100, 100) == main.SKY_BG


def test_hill_y_stays_within_screen() -> None:
    for scroll in (0.0, 15.5, 200.0):
        for x in range(main.WIDTH):
            y = main.hill_y(x, scroll)
            assert 4.0 <= y <= main.HEIGHT - 1


def test_parse_args() -> None:
    assert main.parse_args([]).once is False
    assert main.parse_args(["--once"]).once is True


def test_main_once_in_process(capsys) -> None:
    rc = main.main(["--once"])
    assert rc == 0
    captured = capsys.readouterr()
    assert "\033[" in captured.out
    lines = captured.out.rstrip("\n").split("\n")
    assert len(lines) <= 18
    for line in lines:
        assert len(strip_ansi(line)) <= 60
    plain = strip_ansi(captured.out)
    assert "Moonlit Sledding" in plain


def test_cli_once_subprocess() -> None:
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    elapsed = time.monotonic() - start
    assert proc.returncode == 0
    assert elapsed < 2.0
    assert "\033[" in proc.stdout
    lines = proc.stdout.rstrip("\n").split("\n")
    assert len(lines) == 18
    for line in lines:
        assert len(strip_ansi(line)) == 60
