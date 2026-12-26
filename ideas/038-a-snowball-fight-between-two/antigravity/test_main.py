"""Tests for the gingerbread snowball fight animation."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

from main import Canvas, HEIGHT, RESET, SnowballFight, WIDTH, run_once

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
MAIN_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_canvas_clipping_and_dimensions() -> None:
    """Canvas ignores out-of-bounds writes and keeps 60x18 dimensions."""
    canvas = Canvas()
    canvas.put(-5, 0, "X")
    canvas.put(WIDTH + 3, HEIGHT + 2, "Y")
    canvas.put_text(WIDTH - 2, 1, "ABCDE")

    plain = canvas.render(use_color=False)
    lines = plain.splitlines()
    assert len(lines) == HEIGHT
    assert all(len(line) == WIDTH for line in lines)
    assert lines[1][-2:] == "AB"


def test_canvas_color_output() -> None:
    """Colored render emits ANSI sequences and resets cleanly."""
    canvas = Canvas()
    canvas.put_text(0, 0, "HI", "\x1b[38;5;196m")
    colored = canvas.render(use_color=True)
    assert "\x1b[38;5;196m" in colored
    assert RESET in colored
    assert strip_ansi(colored).splitlines()[0].startswith("HI")


def test_simulation_progresses_and_scores() -> None:
    """Simulation spawns snowballs, scores hits, and stays within 60x18."""
    sim = SnowballFight(seed=42)
    saw_snowball = False
    for _ in range(120):
        sim.step()
        if sim.snowballs:
            saw_snowball = True
        frame = sim.render_frame(use_color=True)
        lines = strip_ansi(frame).splitlines()
        assert len(lines) <= HEIGHT
        assert all(len(line) <= WIDTH for line in lines)

    assert saw_snowball
    assert sim.ginger.score + sim.snap.score > 0


def test_run_once_picture() -> None:
    """run_once produces a valid colored 60x18 picture."""
    output = run_once()
    assert "\x1b[" in output
    lines = strip_ansi(output).splitlines()
    assert len(lines) == HEIGHT
    assert all(len(line) <= WIDTH for line in lines)
    plain = "\n".join(lines)
    assert "Ginger" in plain
    assert "Snap" in plain


def test_cli_once_subprocess() -> None:
    """Running main.py --once via CLI exits 0 quickly with a colored 60x18 frame."""
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0
    assert "\x1b[" in proc.stdout
    lines = strip_ansi(proc.stdout.rstrip("\n")).splitlines()
    assert len(lines) <= HEIGHT
    assert all(len(line) <= WIDTH for line in lines)
