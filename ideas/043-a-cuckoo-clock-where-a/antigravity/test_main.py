"""Tests for the reindeer cuckoo clock."""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import main

SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def test_visible_len_and_pad_line() -> None:
    colored = main.color("HOOF", main.BRIGHT_RED)
    assert main.visible_len(colored) == 4
    padded = main.pad_line(colored, 10)
    assert main.visible_len(padded) == 10


def test_clock_hands_all_positions() -> None:
    for hour in (3, 6, 9, 12):
        _, mid = main.clock_hands(0, hour)
        assert len(mid) == 11
    for minute in (5, 15, 30, 45):
        _, mid = main.clock_hands(minute, 12)
        assert len(mid) == 11


def test_render_frame_bounds_and_states() -> None:
    for pop_out in (False, True):
        for hour in (1, 3, 6, 9, 12):
            for minute in (0, 20, 40):
                for tick in range(8):
                    lines = main.render_frame(
                        hour=hour, minute=minute, tick=tick, pop_out=pop_out
                    )
                    assert len(lines) == main.HEIGHT
                    assert len(lines) <= 18
                    for line in lines:
                        assert main.visible_len(line) <= 60


def test_render_frame_pop_out_content() -> None:
    closed = "\n".join(main.render_frame(hour=11, minute=55, tick=0, pop_out=False))
    assert "░░░" in closed
    assert "Time: 11:55" in closed
    assert "HOOF!" not in closed

    opened = "\n".join(main.render_frame(hour=12, minute=0, tick=0, pop_out=True))
    assert "\\_/\\_/" in opened
    assert "HOOF! 12:00" in opened
    assert "░░░" not in opened


def test_main_once_direct(capsys) -> None:
    rc = main.main(["--once"])
    assert rc == 0
    captured = capsys.readouterr()
    assert "\033[" in captured.out
    lines = captured.out.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert main.visible_len(line) <= 60


def test_once_cli_subprocess() -> None:
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    elapsed = time.monotonic() - start
    assert proc.returncode == 0
    assert elapsed < 2.0
    assert "\033[" in proc.stdout
    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert main.visible_len(line) <= 60
