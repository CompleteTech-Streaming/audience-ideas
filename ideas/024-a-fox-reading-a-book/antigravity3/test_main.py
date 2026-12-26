"""Tests for the fox reading a book by a frozen waterfall."""

from __future__ import annotations

import io
import re
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import pytest

DIR = Path(__file__).resolve().parent
MAIN_PY = DIR / "main.py"
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")

sys.path.insert(0, str(DIR))
import main as app  # noqa: E402


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_cli_once_dimensions_color_and_speed() -> None:
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(MAIN_PY), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    elapsed = time.monotonic() - start
    assert proc.returncode == 0
    assert elapsed < 2.0
    assert "\x1b[" in proc.stdout

    plain = strip_ansi(proc.stdout)
    lines = plain.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert len(line) <= 60


def test_canvas_bounds_and_no_color_render() -> None:
    canvas = app.Canvas(width=10, height=4)
    # Out-of-bounds writes must be ignored safely
    canvas.put(-1, 0, "X", app.C_SNOW)
    canvas.put(10, 0, "X", app.C_SNOW)
    canvas.put(0, -1, "X", app.C_SNOW)
    canvas.put(0, 4, "X", app.C_SNOW)
    canvas.put(2, 1, "", app.C_SNOW)

    canvas.put_str(0, 0, "Hello", app.C_FOX_ORANGE)
    canvas.put_str(0, 0, "  !", app.C_SNOW, skip_spaces=True)
    rendered = canvas.render(use_color=False)
    assert "\x1b[" not in rendered
    rows = rendered.splitlines()
    assert len(rows) == 4
    assert all(len(r) == 10 for r in rows)
    assert rows[0].startswith("He!lo")


def test_build_frame_dimensions_across_animation_states() -> None:
    flakes = app.make_snowflakes(seed=7, count=20)
    # Cover blink (19), ear twitch (22), page turn (28), and steam/lantern cycles
    for frame in (0, 4, 19, 22, 28, 29):
        canvas = app.build_frame(frame, flakes)
        plain = strip_ansi(canvas.render(use_color=True))
        lines = plain.splitlines()
        assert len(lines) == app.HEIGHT
        assert all(len(line) == app.WIDTH for line in lines)
        app.advance_snowflakes(flakes, frame)


def test_advance_snowflakes_wraps_within_canvas() -> None:
    flakes = [
        app.Snowflake(x=59.9, y=15.9, speed=0.5, drift=0.5, glyph="*"),
        app.Snowflake(x=0.1, y=2.0, speed=0.2, drift=-0.8, glyph="·"),
    ]
    app.advance_snowflakes(flakes, frame=1)
    for flake in flakes:
        assert 0.0 <= flake.x < app.WIDTH
        assert 0.0 <= flake.y < app.HEIGHT


def test_run_animation_restores_terminal_on_exit() -> None:
    buf = io.StringIO()
    with mock.patch.object(sys, "stdout", buf):
        rc = app.run_animation(fps=120.0, max_frames=3)
    output = buf.getvalue()
    assert rc == 0
    assert app.HIDE_CURSOR in output
    assert app.SHOW_CURSOR in output
    assert output.endswith(app.RESET + app.SHOW_CURSOR + "\n")


def test_parse_args() -> None:
    assert app.parse_args([]).once is False
    assert app.parse_args(["--once"]).once is True
    with pytest.raises(SystemExit):
        app.parse_args(["--unknown-flag"])
