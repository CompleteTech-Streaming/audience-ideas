"""Tests for the 60x18 Christmas Toy Parade terminal animation."""

from __future__ import annotations

import io
import signal
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import main as parade

MAIN_PY = Path(__file__).resolve().parent / "main.py"


def test_once_cli_outputs_valid_60x18_colored_picture() -> None:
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

    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= parade.HEIGHT
    for line in lines:
        visible = parade.strip_ansi(line)
        assert len(visible) <= parade.WIDTH


def test_render_frame_dimensions_and_motion_across_cycle() -> None:
    frames = [parade.render_frame(f, once=False) for f in range(80)]
    for rendered in frames:
        assert "\x1b[" in rendered
        lines = rendered.split("\n")
        assert len(lines) == parade.HEIGHT
        for line in lines:
            assert len(parade.strip_ansi(line)) <= parade.WIDTH

    # Animation must actually change over consecutive frames
    assert len(set(frames[:12])) > 1


def test_canvas_clips_out_of_bounds_writes() -> None:
    canvas = parade.Canvas(width=parade.WIDTH, height=parade.HEIGHT)
    canvas.set_cell(-5, -1, "X", parade.BRIGHT_RED)
    canvas.set_cell(parade.WIDTH + 10, parade.HEIGHT + 3, "Y", parade.BRIGHT_RED)
    canvas.draw_text(parade.WIDTH - 2, 0, "ABCDEFG", parade.BRIGHT_YELLOW)

    lines = canvas.render().split("\n")
    assert len(lines) == parade.HEIGHT
    for line in lines:
        assert len(parade.strip_ansi(line)) == parade.WIDTH
    assert parade.strip_ansi(lines[0]).endswith("AB")


def test_strip_ansi_handles_colors_and_resets() -> None:
    sample = f"{parade.BOLD_RED}Hello{parade.RESET} {parade.BRIGHT_CYAN}World{parade.RESET}"
    assert parade.strip_ansi(sample) == "Hello World"


def test_run_animation_restores_cursor_and_resets_color() -> None:
    buf = io.StringIO()
    with mock.patch("sys.stdout", buf), mock.patch("time.sleep", return_value=None):
        parade.run_animation(fps=10.0, max_frames=3)

    out = buf.getvalue()
    assert parade.HIDE_CURSOR in out
    assert parade.SHOW_CURSOR in out
    assert out.endswith(f"{parade.RESET}{parade.SHOW_CURSOR}\n")


def test_ctrl_c_exits_cleanly_without_traceback() -> None:
    proc = subprocess.Popen(
        [sys.executable, str(MAIN_PY)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        time.sleep(0.25)
        proc.send_signal(signal.SIGINT)
        stdout, stderr = proc.communicate(timeout=3)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()

    assert proc.returncode == 0
    assert "Traceback" not in stderr
    assert parade.SHOW_CURSOR in stdout
