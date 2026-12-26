"""Tests for the gingerbread train carrying gumdrops."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def _strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_render_frame_dimensions_and_ansi() -> None:
    """Every rendered frame fits strictly within 60x18 and contains ANSI color."""
    for tick in (0, 1, 5, 25, 99):
        frame = main.render_frame(tick=tick)
        assert "\x1b[38;5;" in frame
        assert main.RESET in frame
        lines = frame.split("\n")
        assert len(lines) == main.HEIGHT
        for line in lines:
            visible = _strip_ansi(line)
            assert len(visible) <= main.WIDTH


def test_train_wraps_across_screen() -> None:
    """Train position advances and wraps smoothly without errors."""
    frames = [main.render_frame(tick=t) for t in range(0, 120, 10)]
    assert len(set(frames)) > 1


def test_canvas_out_of_bounds_ignored() -> None:
    """Drawing outside the 60x18 canvas is safely ignored."""
    canvas = main.Canvas(60, 18)
    canvas.put(-5, 0, "X", main.C_GOLD)
    canvas.put(60, 0, "X", main.C_GOLD)
    canvas.put(0, -1, "X", main.C_GOLD)
    canvas.put(0, 18, "X", main.C_GOLD)
    canvas.put_text(58, 0, "ABCD", main.C_GOLD)
    rendered = _strip_ansi(canvas.render()).split("\n")
    assert len(rendered) == 18
    assert rendered[0].endswith("AB")
    assert "C" not in rendered[0]


def test_once_cli_prints_colored_picture_and_exits_fast() -> None:
    """Running `main.py --once` outputs a <=60x18 colored picture within 2s."""
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0
    assert "\x1b[38;5;" in proc.stdout
    lines = proc.stdout.rstrip("\n").split("\n")
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert len(_strip_ansi(line)) <= 60
    assert "Gingerbread Gumdrop Express" in _strip_ansi(proc.stdout)
