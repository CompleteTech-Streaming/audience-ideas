"""Tests for the hopping sack of toys program."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import main as sack_main

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_render_frame_dimensions() -> None:
    for tick in (0, 5, 10, 29, 30, 59, 60, 90, 119):
        frame = sack_main.render_frame(tick)
        lines = frame.split("\n")
        assert len(lines) == sack_main.HEIGHT, f"tick={tick} had {len(lines)} lines"
        for row_idx, line in enumerate(lines):
            visible = strip_ansi(line)
            assert len(visible) <= sack_main.WIDTH, (
                f"tick={tick} row={row_idx} width={len(visible)} > {sack_main.WIDTH}"
            )


def test_sack_stays_within_bounds_across_full_cycle() -> None:
    for tick in range(120):
        x, y, phase, facing_right, hop_height = sack_main.compute_sack_pose(tick)
        sprite = sack_main.sack_sprite(phase, facing_right)
        sprite_width = max(len(row) for row in sprite)
        assert 0 <= x
        assert x + sprite_width <= sack_main.WIDTH
        assert 0 <= y
        assert y + len(sprite) <= sack_main.HEIGHT
        assert hop_height >= 0


def test_sack_hops_and_reverses_direction() -> None:
    poses = [sack_main.compute_sack_pose(t) for t in range(120)]
    xs = [p[0] for p in poses]
    heights = [p[4] for p in poses]
    facings = [p[3] for p in poses]

    assert min(xs) < 10
    assert max(xs) > 35
    assert min(heights) == 0
    assert max(heights) >= 4
    assert any(facings) and not all(facings)


def test_canvas_clipping_does_not_raise() -> None:
    canvas = sack_main.Canvas(10, 5)
    canvas.put(-1, 0, "X")
    canvas.put(10, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(0, 5, "X")
    canvas.draw_text(8, 2, "HELLO", sack_main.FG_RED)
    rendered = strip_ansi(canvas.render())
    lines = rendered.split("\n")
    assert len(lines) == 5
    assert lines[2] == "        HE"


def test_once_cli_outputs_colored_60x18_picture() -> None:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=True,
    )
    assert "\x1b[" in proc.stdout, "Expected ANSI color codes in --once output"
    lines = proc.stdout.rstrip("\n").split("\n")
    assert len(lines) == 18
    for line in lines:
        assert len(strip_ansi(line)) <= 60
    plain = strip_ansi(proc.stdout)
    assert "TOYS!" in plain
