"""Tests for Eleven Pipers Piping (60x18 terminal scene)."""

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
SCRIPT_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_once_cli_dimensions_color_and_speed() -> None:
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

    lines = proc.stdout.rstrip("\n").split("\n")
    assert len(lines) <= 18
    assert len(lines) == 18
    for line in lines:
        plain = strip_ansi(line)
        assert len(plain) <= 60
        assert len(plain) == 60


def test_render_frame_invariants_across_frames() -> None:
    for frame in (0, 1, 7, 14, 99):
        output = main.render_frame(frame)
        lines = output.split("\n")
        assert len(lines) == main.HEIGHT
        plain_lines = [strip_ansi(line) for line in lines]
        assert all(len(line) == main.WIDTH for line in plain_lines)

        # All 11 pipers are numbered on row 15
        plinth = plain_lines[15]
        for num in range(1, 12):
            assert str(num) in plinth

        # Musical notes appear in the sky (rows 1..8)
        sky = "\n".join(plain_lines[1:9])
        assert any(ch in sky for ch in main.NOTE_CHARS)


def test_canvas_out_of_bounds_is_safe() -> None:
    canvas = main.Canvas(width=10, height=4)
    canvas.put(-1, 0, "X")
    canvas.put(10, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(0, 4, "X")
    canvas.put(2, 2, "")
    canvas.put_text(8, 1, "HELLO", main.BOLD_RED)
    rendered = canvas.render().split("\n")
    assert len(rendered) == 4
    plain = [strip_ansi(r) for r in rendered]
    assert all(len(r) == 10 for r in plain)
    assert plain[1].endswith("HE")


def test_build_notes_deterministic_and_bounded() -> None:
    notes_a = main.build_notes(14)
    notes_b = main.build_notes(14)
    assert notes_a == notes_b
    assert len(notes_a) > 0
    for note in notes_a:
        assert 0 <= note.piper_idx < main.NUM_PIPERS
        assert 0 <= 14 - note.start_frame <= 13


def test_run_animation_restores_cursor_on_sigint() -> None:
    buf = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", buf),
        mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        rc = main.run_animation(fps_delay=0.01)
    assert rc == 0
    out = buf.getvalue()
    assert main.HIDE_CURSOR in out
    assert main.SHOW_CURSOR in out
    assert main.RESET in out


def test_run_animation_max_frames() -> None:
    buf = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", buf),
        mock.patch.object(main.time, "sleep"),
    ):
        rc = main.run_animation(fps_delay=0.0, max_frames=2)
    assert rc == 0
    out = buf.getvalue()
    assert main.SHOW_CURSOR in out
