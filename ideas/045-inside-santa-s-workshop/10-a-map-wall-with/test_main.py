"""Tests for Santa's Workshop map wall."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
SCRIPT_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_once_cli_outputs_valid_coloured_frame() -> None:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    assert proc.returncode == 0
    assert "\033[" in proc.stdout

    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= main.HEIGHT
    for line in lines:
        assert len(strip_ansi(line)) <= main.WIDTH


@pytest.mark.parametrize("active_stop", range(len(main.STOPS)))
@pytest.mark.parametrize("tick", [0, 1, 2])
def test_render_frame_dimensions_for_all_stops(active_stop: int, tick: int) -> None:
    frame = main.render_frame(tick=tick, active_stop=active_stop)
    lines = frame.splitlines()
    assert len(lines) == main.HEIGHT
    for line in lines:
        assert len(strip_ansi(line)) == main.WIDTH


def test_blinking_changes_between_ticks() -> None:
    frame_a = main.render_frame(tick=0, active_stop=2)
    frame_b = main.render_frame(tick=1, active_stop=2)
    assert frame_a != frame_b


def test_active_stop_cycles_with_tick() -> None:
    frame_start = strip_ansi(main.render_frame(tick=0))
    frame_next = strip_ansi(main.render_frame(tick=4))
    assert main.STOPS[0].name in frame_start
    assert main.STOPS[1].name in frame_next


def test_invalid_active_stop_raises() -> None:
    with pytest.raises(ValueError):
        main.render_frame(tick=0, active_stop=-1)
    with pytest.raises(ValueError):
        main.render_frame(tick=0, active_stop=len(main.STOPS))


def test_stops_and_routes_within_bounds() -> None:
    for stop in main.STOPS:
        assert 0 <= stop.x < main.INNER_WIDTH
        assert 0 <= stop.y < main.MAP_HEIGHT
    for segment in main.ROUTE_PATHS:
        for px, py in segment:
            assert 0 <= px < main.INNER_WIDTH
            assert 0 <= py < main.MAP_HEIGHT


def test_run_animation_handles_keyboard_interrupt_cleanly() -> None:
    with mock.patch("main.time.sleep", side_effect=KeyboardInterrupt):
        with mock.patch("sys.stdout.write") as mock_write:
            main.run_animation(interval=0.01)
    written = "".join(call.args[0] for call in mock_write.call_args_list)
    assert "\033[?25l" in written
    assert "\033[?25h" in written
