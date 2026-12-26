"""Tests for A hare in the slalom."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
MAIN_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def assert_valid_frame(frame: str) -> None:
    """Assert that a rendered frame is colored and fits 60x18."""
    assert "\x1b[" in frame, "Expected ANSI colour codes in output"
    plain_lines = strip_ansi(frame).splitlines()
    assert len(plain_lines) == main.HEIGHT
    for idx, line in enumerate(plain_lines):
        assert len(line) == main.WIDTH, f"Line {idx} width {len(line)} != {main.WIDTH}"


def test_once_cli_subprocess() -> None:
    """Running main.py --once prints one coloured 60x18 frame and exits fast."""
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0
    assert_valid_frame(proc.stdout)


def test_main_once_entrypoint(capsys: object) -> None:
    """Calling main(['--once']) returns 0 and prints a valid frame."""
    rc = main.main(["--once"])
    captured = capsys.readouterr()  # type: ignore[attr-defined]
    assert rc == 0
    assert_valid_frame(captured.out)


def test_canvas_bounds_and_clipping() -> None:
    """Canvas ignores out-of-bounds writes and clips long text cleanly."""
    canvas = main.Canvas(width=10, height=4)
    canvas.put(-1, 0, "X", main.STYLE_HARE)
    canvas.put(10, 0, "X", main.STYLE_HARE)
    canvas.put(0, -1, "X", main.STYLE_HARE)
    canvas.put(0, 4, "X", main.STYLE_HARE)
    canvas.draw_text(7, 2, "ABCDEF", main.STYLE_SNOW)

    lines = strip_ansi(canvas.render()).splitlines()
    assert len(lines) == 4
    assert all(len(line) == 10 for line in lines)
    assert lines[2] == "       ABC"


def test_render_frame_across_course() -> None:
    """All frames along the slalom course fit 60x18, including finish banner."""
    for step in range(0, 140, 5):
        frame = main.render_frame(distance=step * 0.5, tick=step, run_num=2)
        assert_valid_frame(frame)

    # Near the end of the course, the finish banner should appear
    finish_frame = strip_ansi(main.render_frame(distance=main.COURSE_LENGTH - 3.0, tick=10))
    assert "FINISH" in finish_frame


def test_hare_and_gates_stay_inside_slope() -> None:
    """Hare path and slalom gates stay within the playable slope columns."""
    for d in range(0, 100):
        x = main.hare_course_x(d * 0.5)
        assert 4 <= x <= main.WIDTH - 5

    colors = []
    for idx in range(main.NUM_GATES):
        _dist, gx, is_red = main.gate_position(idx)
        assert 5 <= gx <= main.WIDTH - 6
        colors.append(is_red)
    assert colors == [idx % 2 == 0 for idx in range(main.NUM_GATES)]
