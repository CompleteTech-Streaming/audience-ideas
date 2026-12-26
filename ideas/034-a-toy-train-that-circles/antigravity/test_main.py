"""Tests for the toy train circling a Christmas tree."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
MAIN_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_cli_once_dimensions_and_color() -> None:
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0
    assert "\x1b[" in proc.stdout, "Expected ANSI color codes in --once output"

    lines = proc.stdout.rstrip("\n").split("\n")
    assert 1 <= len(lines) <= 18
    for line in lines:
        visible = strip_ansi(line)
        assert len(visible) <= 60


def test_canvas_clipping_and_dimensions() -> None:
    canvas = main.Canvas(width=60, height=18)
    canvas.put(-5, 0, "X")
    canvas.put(60, 17, "Y")
    canvas.put(0, 18, "Z")
    canvas.put_str(58, 0, "ABCD", main.FG_RED)

    rendered = canvas.render()
    lines = rendered.split("\n")
    assert len(lines) == 18
    for line in lines:
        assert len(strip_ansi(line)) == 60
    assert strip_ansi(lines[0]).endswith("AB")


def test_sample_track_wraps_and_stays_in_bounds() -> None:
    p0 = main.sample_track(0.0)
    p1 = main.sample_track(1.0)
    p_neg = main.sample_track(-0.25)
    p_pos = main.sample_track(0.75)

    for a, b in zip(p0, p1):
        assert abs(a - b) < 1e-6
    for a, b in zip(p_neg, p_pos):
        assert abs(a - b) < 1e-6

    for i in range(100):
        x, y, dx, dy = main.sample_track(i / 100.0)
        assert 1 <= x <= main.WIDTH - 2
        assert 1 <= y <= main.HEIGHT - 2
        assert (dx * dx + dy * dy) > 0.0


def test_render_frame_all_quadrants() -> None:
    snowflakes, rng = main.init_snow(count=10, seed=1)
    puffs: list[main.SmokePuff] = []
    for pos in (0.0, 0.25, 0.5, 0.75):
        main.update_snow(snowflakes, 1, rng)
        frame = main.render_frame(
            frame=5,
            train_pos=pos,
            snowflakes=snowflakes,
            puffs=puffs,
            update_particles=True,
        )
        lines = frame.split("\n")
        assert len(lines) == 18
        assert all(len(strip_ansi(line)) == 60 for line in lines)


def test_smoke_puff_lifecycle() -> None:
    puffs: list[main.SmokePuff] = []
    main.update_smoke(puffs, (10.0, 10.0), frame=0)
    assert len(puffs) == 1
    for f in range(1, 15):
        main.update_smoke(puffs, None, frame=f)
    assert len(puffs) == 0


def test_snow_stays_within_bounds() -> None:
    flakes, rng = main.init_snow(count=15, seed=7)
    for frame in range(60):
        main.update_snow(flakes, frame, rng)
        for flake in flakes:
            assert 0.0 <= flake.x < main.WIDTH
            assert 0.0 <= flake.y < main.HEIGHT - 1


def test_parse_args_and_main_once(capsys: object) -> None:
    args_default = main.parse_args([])
    assert args_default.once is False

    args_once = main.parse_args(["--once"])
    assert args_once.once is True

    rc = main.main(["--once"])
    assert rc == 0
