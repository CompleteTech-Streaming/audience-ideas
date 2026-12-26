"""Tests for the candle maker dipping candles terminal scene."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_canvas_clips_out_of_bounds() -> None:
    canvas = main.Canvas(width=10, height=4)
    canvas.put(-1, 0, "X")
    canvas.put(10, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(0, 4, "X")
    canvas.put_text(8, 2, "HELLO")
    rendered = canvas.render(color=False).splitlines()
    assert len(rendered) == 4
    assert all(len(line) == 10 for line in rendered)
    assert rendered[2] == "        HE"


def test_render_frame_dimensions_and_color_across_cycle() -> None:
    flakes = main.make_snowflakes(seed=1, count=15)
    for tick in range(0, 80, 3):
        colored = main.render_frame(tick=tick, flakes=flakes, color=True)
        assert "\x1b[" in colored
        plain_lines = strip_ansi(colored).splitlines()
        assert len(plain_lines) == 18
        assert all(len(line) == 60 for line in plain_lines)
        main.step_snowflakes(flakes, tick)


def test_dip_animation_state_progression() -> None:
    # Dip 1 starts raised, dips into vat, lifts with thickness 1
    t0, off0, b0, sub0 = main.dip_animation_state(0)
    assert (t0, off0, b0, sub0) == (0, 0, 1, False)

    t_sub, off_sub, b_sub, sub_flag = main.dip_animation_state(8)
    assert off_sub == 2
    assert sub_flag is True
    assert t_sub == 1
    assert b_sub == 1

    # Batch increments after 64 ticks
    _, _, b2, _ = main.dip_animation_state(64)
    assert b2 == 2


def test_snowflakes_stay_within_bounds() -> None:
    flakes = main.make_snowflakes(seed=99, count=20)
    for tick in range(100):
        main.step_snowflakes(flakes, tick)
        for flake in flakes:
            assert 0.0 <= flake.x < main.WIDTH
            assert 0.0 <= flake.y < main.HEIGHT - 2


def test_once_cli_prints_valid_colored_scene_and_exits_fast() -> None:
    script = Path(__file__).with_name("main.py")
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=2.0,
        check=True,
    )
    assert "\x1b[" in proc.stdout
    plain_lines = strip_ansi(proc.stdout).splitlines()
    assert len(plain_lines) == 18
    assert all(len(line) <= 60 for line in plain_lines)
    assert "BEESWAX CANDLES" in "\n".join(plain_lines)


def test_keyboard_interrupt_exits_cleanly(monkeypatch) -> None:
    def raise_interrupt(_delay: float) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", raise_interrupt)
    rc = main.main([])
    assert rc == 0
