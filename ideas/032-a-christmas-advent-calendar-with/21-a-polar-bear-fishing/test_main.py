"""Tests for Day 21: A polar bear fishing for a star."""

from __future__ import annotations

import io
import pathlib
import re
import subprocess
import sys

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_canvas_ignores_out_of_bounds() -> None:
    canvas = main.Canvas(width=10, height=4)
    canvas.set(-1, 0, "X")
    canvas.set(4, 0, "X")
    canvas.set(0, -1, "X")
    canvas.set(0, 10, "X")
    canvas.set(1, 2, "★", main.BRIGHT_YELLOW)
    rendered = canvas.render()
    lines = strip_ansi(rendered).splitlines()
    assert len(lines) == 4
    assert all(len(line) == 10 for line in lines)
    assert lines[1][2] == "★"


def test_all_frames_fit_60_by_18_and_have_color() -> None:
    for frame in range(main.TOTAL_FRAMES):
        output = main.build_frame(frame)
        assert "\033[" in output
        plain_lines = strip_ansi(output).splitlines()
        assert len(plain_lines) == 18
        assert all(len(line) == 60 for line in plain_lines)


def test_star_row_cycle_stays_in_interior() -> None:
    rows = [main.star_row_for_frame(f) for f in range(main.TOTAL_FRAMES)]
    assert min(rows) < main.WATER_ROW
    assert max(rows) > main.WATER_ROW
    assert all(1 <= r <= main.HEIGHT - 2 for r in rows)


def test_run_animation_restores_cursor_on_ctrl_c(monkeypatch) -> None:
    buf = io.StringIO()
    calls = 0

    def fake_sleep(_seconds: float) -> None:
        nonlocal calls
        calls += 1
        if calls >= 2:
            raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", fake_sleep)
    main.run_animation(stream=buf, frame_delay=0.01)
    out = buf.getvalue()
    assert "\033[?25l" in out
    assert "\033[?25h" in out
    assert out.endswith("\033[0m\033[?25h\n")


def test_cli_once_subprocess() -> None:
    script = pathlib.Path(__file__).resolve().with_name("main.py")
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    assert "\033[" in proc.stdout
    plain_lines = strip_ansi(proc.stdout).splitlines()
    assert 1 <= len(plain_lines) <= 18
    assert all(len(line) <= 60 for line in plain_lines)
    joined = "\n".join(plain_lines)
    assert "★" in joined
    assert "21" in joined
