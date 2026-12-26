"""Tests for Advent Door 06: A stocking that wiggles, then a kitten peeks out."""

from __future__ import annotations

import io
import re
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_once_cli_output_and_dimensions() -> None:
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
    assert "\x1b[" in proc.stdout, "Expected ANSI color codes in --once output"

    plain_lines = strip_ansi(proc.stdout).splitlines()
    assert 1 <= len(plain_lines) <= main.HEIGHT
    for line in plain_lines:
        assert len(line) <= main.WIDTH

    joined = "\n".join(plain_lines)
    assert "Door 06" in joined
    assert "Mew!" in joined


def test_all_animation_frames_fit_60x18() -> None:
    for frame_idx in range(36):
        rendered = main.build_frame(frame_idx)
        plain_lines = strip_ansi(rendered).splitlines()
        assert len(plain_lines) <= main.HEIGHT, f"Frame {frame_idx} too tall"
        for row_idx, line in enumerate(plain_lines):
            assert len(line) <= main.WIDTH, (
                f"Frame {frame_idx} row {row_idx} too wide: {len(line)}"
            )


def test_animation_phases_wiggle_then_kitten() -> None:
    still_plain = strip_ansi(main.build_frame(0))
    wiggle_plain = strip_ansi(main.build_frame(12))
    peek_plain = strip_ansi(main.build_frame(22))

    assert "o ᴥ o" not in still_plain
    assert "*wiggle*" in wiggle_plain
    assert "((" in wiggle_plain or "))" in wiggle_plain
    assert "o ᴥ o" in peek_plain
    assert "Mew!" in peek_plain


def test_canvas_ignores_out_of_bounds() -> None:
    canvas = main.Canvas(width=10, height=5)
    canvas.put(-1, 0, "X")
    canvas.put(10, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(0, 5, "X")
    canvas.text(8, 0, "HELLO")
    lines = strip_ansi(canvas.render()).splitlines()
    assert len(lines) == 5
    assert all(len(line) == 10 for line in lines)
    assert lines[0].endswith("HE")


def test_run_animation_handles_ctrl_c_cleanly() -> None:
    buf = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", buf),
        mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        main.run_animation(fps=60.0)

    output = buf.getvalue()
    assert main.HIDE_CURSOR in output
    assert main.SHOW_CURSOR in output
    assert output.endswith(main.RESET + main.SHOW_CURSOR + "\n")
