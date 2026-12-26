"""Tests for the dancing cookies bakery window."""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import main


def test_frame_dimensions_and_colors() -> None:
    for frame in range(16):
        output = main.render_frame(frame)
        lines = output.splitlines()
        assert len(lines) == main.HEIGHT
        assert len(lines) <= 18
        for line in lines:
            assert main.visible_len(line) <= 60
            assert main.visible_len(line) == main.WIDTH
        assert "\x1b[" in output


def test_frames_animate_over_time() -> None:
    frames = {main.render_frame(i) for i in range(4)}
    assert len(frames) == 4


def test_canvas_clips_out_of_bounds() -> None:
    canvas = main.Canvas(10, 5)
    canvas.put(-1, 0, "X", main.RED)
    canvas.put(10, 0, "X", main.RED)
    canvas.put(0, -1, "X", main.RED)
    canvas.put(0, 5, "X", main.RED)
    canvas.draw_text(8, 2, "HELLO", main.GOLD)
    rendered = canvas.render().splitlines()
    assert len(rendered) == 5
    for line in rendered:
        assert main.visible_len(line) == 10
    assert main.ANSI_RE.sub("", rendered[2]).endswith("HE")


def test_once_cli_subprocess() -> None:
    script = Path(__file__).with_name("main.py")
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    elapsed = time.monotonic() - start
    assert proc.returncode == 0
    assert elapsed < 2.0
    lines = proc.stdout.rstrip("\n").splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert main.visible_len(line) <= 60
    assert "\x1b[" in proc.stdout


def test_run_animation_exits_cleanly_on_keyboard_interrupt() -> None:
    fake_stdout = mock.MagicMock()
    with (
        mock.patch.object(main.sys, "stdout", fake_stdout),
        mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        rc = main.run_animation(fps=10.0)
    assert rc == 0
    written = "".join(call.args[0] for call in fake_stdout.write.call_args_list)
    assert "\x1b[?25l" in written
    assert "\x1b[?25h" in written
    assert main.RESET in written
