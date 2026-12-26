"""Tests for the cat-and-baubles terminal animation."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
SCRIPT_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    """Remove ANSI CSI color sequences from text."""
    return ANSI_RE.sub("", text)


def test_canvas_bounds_and_render() -> None:
    canvas = main.Canvas(60, 18)
    canvas.put(-1, 0, "X")
    canvas.put(60, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(0, 18, "X")
    canvas.text(2, 3, "Meow", main.BRIGHT_YELLOW)

    rendered = canvas.render()
    lines = rendered.split("\n")
    assert len(lines) == 18
    for line in lines:
        assert len(strip_ansi(line)) == 60
    assert "Meow" in strip_ansi(lines[3])


def test_scene_knocks_baubles_one_by_one_and_resets() -> None:
    scene = main.Scene()
    initial_total = len(scene.baubles)
    assert initial_total == 6
    assert scene.remaining_count() == initial_total

    counts_seen = [scene.remaining_count()]
    saw_celebrate = False
    saw_reset = False

    for _ in range(400):
        scene.step()
        cur = scene.remaining_count()
        if cur != counts_seen[-1]:
            counts_seen.append(cur)
        if scene.phase == "celebrate":
            saw_celebrate = True
        if saw_celebrate and cur == initial_total:
            saw_reset = True
            break

    # Knocked off one by one from 6 down to 0, then reset back to 6
    assert counts_seen == [6, 5, 4, 3, 2, 1, 0, 6]
    assert saw_celebrate
    assert saw_reset


def test_once_cli_output_fits_60x18_and_has_color() -> None:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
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
        assert len(strip_ansi(line)) <= 60

    plain = strip_ansi(proc.stdout)
    assert "★" in plain
    assert "●" in plain
    assert "*bap!*" in plain
