"""Tests for the wrapping paper rocket animation."""

from __future__ import annotations

import importlib.util
import io
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

import pytest

SCRIPT_PATH = Path(__file__).with_name("main.py")
_SPEC = importlib.util.spec_from_file_location("rocket_main", SCRIPT_PATH)
assert _SPEC is not None and _SPEC.loader is not None
rocket_main = importlib.util.module_from_spec(_SPEC)
sys.modules["rocket_main"] = rocket_main
_SPEC.loader.exec_module(rocket_main)


def test_once_cli_outputs_valid_colored_frame() -> None:
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=True,
    )
    elapsed = time.monotonic() - start
    assert elapsed < 2.0

    # Strip only the single trailing newline from print()
    output = proc.stdout.rstrip("\n")
    lines = output.split("\n")
    assert 1 <= len(lines) <= rocket_main.HEIGHT
    assert "\x1b[" in proc.stdout  # ANSI color codes present

    for line in lines:
        assert rocket_main.visible_len(line) <= rocket_main.WIDTH


def test_all_animation_frames_fit_within_bounds() -> None:
    for frame in range(128):
        lines = rocket_main.render_frame(frame)
        assert len(lines) == rocket_main.HEIGHT
        for line in lines:
            assert rocket_main.visible_len(line) <= rocket_main.WIDTH


def test_put_char_clips_out_of_bounds_and_skips_spaces() -> None:
    canvas = rocket_main.make_canvas(10, 5)
    rocket_main.put_char(canvas, -1, 0, "X", rocket_main.RED)
    rocket_main.put_char(canvas, 10, 0, "X", rocket_main.RED)
    rocket_main.put_char(canvas, 0, -1, "X", rocket_main.RED)
    rocket_main.put_char(canvas, 0, 5, "X", rocket_main.RED)
    rocket_main.put_char(canvas, 2, 2, "A", rocket_main.RED)
    rocket_main.put_char(canvas, 2, 2, " ", rocket_main.GREEN)

    assert canvas[2][2] == ("A", rocket_main.RED)
    for y in range(5):
        for x in range(10):
            if (x, y) != (2, 2):
                assert canvas[y][x] == (" ", "")


def test_parse_args_once_and_invalid() -> None:
    assert rocket_main.parse_args([]).once is False
    assert rocket_main.parse_args(["--once"]).once is True
    with pytest.raises(SystemExit):
        rocket_main.parse_args(["--unknown-flag"])


def test_run_animation_exits_cleanly_on_keyboard_interrupt() -> None:
    buf = io.StringIO()
    with (
        patch.object(sys, "stdout", buf),
        patch.object(rocket_main.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        rocket_main.run_animation(fps=60.0)

    rendered = buf.getvalue()
    assert "\x1b[2J\x1b[?25l" in rendered
    assert "\x1b[0m\x1b[?25h" in rendered
