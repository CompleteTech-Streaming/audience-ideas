"""Tests for the clock tower midnight countdown animation."""

from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_once_dimensions_and_color() -> None:
    output = main.run_once(use_color=True)
    assert "\x1b[" in output
    lines = strip_ansi(output).splitlines()
    assert len(lines) == main.HEIGHT
    assert len(lines) <= 18
    for line in lines:
        assert len(line) <= 60


def test_once_no_color_mode() -> None:
    output = main.run_once(use_color=False)
    assert "\x1b[" not in output
    lines = output.splitlines()
    assert len(lines) == main.HEIGHT
    assert "T - 00:03" in output
    assert "23:59:57" in output


def test_midnight_celebration_frame() -> None:
    snow = main.SnowSystem(seed=1, count=10)
    frame = main.render_frame(seconds_to_midnight=0, tick=2, snow=snow, use_color=False)
    lines = frame.splitlines()
    assert len(lines) == main.HEIGHT
    for line in lines:
        assert len(line) <= 60
    assert "MIDNIGHT!" in frame
    assert "HAPPY MIDNIGHT!" in frame


def test_snow_system_bounds() -> None:
    snow = main.SnowSystem(seed=42, count=30)
    for t in range(100):
        snow.step(t)
        for flake in snow.flakes:
            assert 0 <= float(flake["x"]) < main.WIDTH
            assert 0 <= float(flake["y"]) < main.HEIGHT - 2


def test_canvas_clipping() -> None:
    canvas = main.Canvas(width=10, height=5)
    canvas.put(-1, 0, "X")
    canvas.put(10, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(0, 5, "X")
    canvas.text(8, 2, "HELLO")
    rendered = canvas.render(use_color=False)
    lines = rendered.splitlines()
    assert len(lines) == 5
    assert all(len(line) == 10 for line in lines)
    assert lines[2].endswith("HE")


def test_cli_once_subprocess() -> None:
    script = Path(__file__).with_name("main.py")
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=True,
    )
    elapsed = time.monotonic() - start
    assert elapsed < 2.0
    assert "\x1b[" in proc.stdout
    lines = strip_ansi(proc.stdout).splitlines()
    assert len(lines) <= 18
    assert all(len(line) <= 60 for line in lines)
