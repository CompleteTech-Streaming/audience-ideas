"""Tests for Evergreen Farm (main.py)."""

from __future__ import annotations

import io
import re
import subprocess
import sys
from pathlib import Path
from unittest import mock

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_once_cli_output_and_dimensions() -> None:
    script = Path(__file__).with_name("main.py")
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    assert "\x1b[" in proc.stdout, "Expected ANSI colour escapes in --once output"
    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for idx, line in enumerate(lines):
        visible = strip_ansi(line)
        assert len(visible) <= 60, f"Line {idx} exceeds 60 cols: {len(visible)}"


def test_canvas_clips_out_of_bounds() -> None:
    canvas = main.Canvas(width=60, height=18)
    canvas.put(-1, 0, "X")
    canvas.put(60, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(0, 18, "X")
    canvas.text(58, 0, "HELLO")

    rendered = strip_ansi(canvas.render()).splitlines()
    assert len(rendered) == 18
    assert all(len(row) == 60 for row in rendered)
    assert rendered[0].endswith("HE")


def test_tree_grows_lights_up_and_replants() -> None:
    rng = main.random.Random(7)
    tree = main.Tree(
        x=20,
        base_y=15,
        max_stages=3,
        stage=0.0,
        grow_rate=1.0,
        max_lit_ticks=5,
        seed=7,
        light_offsets=main._build_light_offsets(3, 7),
    )
    assert not tree.is_mature
    assert not tree.is_lit

    # Grow to maturity (3 steps)
    for _ in range(3):
        tree.step(rng)
    assert tree.is_mature
    assert not tree.is_lit  # lights turn on after 3 lit ticks

    for _ in range(3):
        tree.step(rng)
    assert tree.is_lit

    # After max_lit_ticks total, tree resets to a seedling
    for _ in range(2):
        tree.step(rng)
    assert tree.stage == 0.0
    assert not tree.is_mature
    assert not tree.is_lit


def test_farm_step_and_draw_stays_within_bounds() -> None:
    farm = main.TreeFarm(seed=123)
    for _ in range(30):
        farm.step()
    rendered = strip_ansi(farm.draw().render()).splitlines()
    assert len(rendered) == 18
    assert all(len(line) <= 60 for line in rendered)


def test_run_animation_handles_keyboard_interrupt_cleanly() -> None:
    buf = io.StringIO()
    with mock.patch.object(sys, "stdout", buf), mock.patch.object(
        main.time, "sleep", side_effect=KeyboardInterrupt
    ):
        main.run_animation(fps=10.0, seed=1)

    output = buf.getvalue()
    assert "\x1b[?25l" in output  # hid cursor
    assert "\x1b[?25h" in output  # restored cursor
    assert "\x1b[0m" in output    # reset colours
