"""Tests for the bell tower in the snow scene."""

from __future__ import annotations

import random
import re
import subprocess
import sys
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
MAIN_PY = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_canvas_clips_out_of_bounds_and_multi_char() -> None:
    canvas = main.Canvas(width=10, height=4)
    canvas.put(-1, 0, "X")
    canvas.put(10, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(0, 4, "X")
    canvas.put(2, 2, "AB")  # multi-char ignored
    canvas.draw_text(8, 1, "HELLO", main.C_BELL)

    plain = canvas.render_plain()
    assert len(plain) == 4
    assert all(len(row) == 10 for row in plain)
    assert plain[1][8:10] == "HE"
    assert plain[2][2] == " "


def test_snowflakes_wrap_within_bounds() -> None:
    flakes = main.make_snowflakes(seed=123)
    rng = random.Random(456)
    for tick in range(200):
        main.advance_snowflakes(flakes, tick, rng)
        for flake in flakes:
            assert 0.0 <= flake.x < main.WIDTH
            assert 0.0 <= flake.y < main.HEIGHT - 2


def test_render_frame_dimensions_and_bell_cycle() -> None:
    stars = main.make_stars()
    flakes = main.make_snowflakes()
    bell_lines: set[str] = set()
    chime_seen = False
    silent_seen = False

    for tick in range(16):
        canvas = main.render_frame(tick=tick, stars=stars, flakes=flakes)
        plain = canvas.render_plain()
        assert len(plain) == main.HEIGHT
        assert all(len(line) == main.WIDTH for line in plain)
        bell_lines.add(plain[5][24:36])
        if "D I N G !" in plain[16] or "D O N G !" in plain[16]:
            chime_seen = True
        if "Silent Snow" in plain[16]:
            silent_seen = True

    # Bell occupies distinct positions across left, center, and right swings
    assert len(bell_lines) >= 3
    assert chime_seen
    assert silent_seen


def test_once_cli_outputs_colored_60x18_picture() -> None:
    result = subprocess.run(
        [sys.executable, str(MAIN_PY), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert result.returncode == 0
    assert "\x1b[" in result.stdout

    lines = result.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert len(strip_ansi(line)) <= 60

    plain = "\n".join(strip_ansi(line) for line in lines)
    assert "16" in plain
    assert "D I N G !" in plain
