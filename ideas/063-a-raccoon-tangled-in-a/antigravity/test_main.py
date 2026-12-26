"""Tests for the 60x18 tangled raccoon terminal animation."""

from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_canvas_clips_out_of_bounds() -> None:
    canvas = main.Canvas(width=10, height=4)
    canvas.set_cell(-1, 0, "X")
    canvas.set_cell(10, 0, "X")
    canvas.set_cell(0, -1, "X")
    canvas.set_cell(0, 4, "X")
    canvas.set_cell(0, 0, "")
    canvas.draw_text(8, 1, "HELLO", main.C_TEXT)

    plain = canvas.render(use_color=False).splitlines()
    assert len(plain) == 4
    assert all(len(line) == 10 for line in plain)
    assert plain[1].endswith("HE")


def test_frames_fit_60_by_18_and_animate() -> None:
    rendered_frames: list[str] = []
    for frame in (0, 1, 5, 9, 12, 20):
        colored = main.render_once(frame=frame, use_color=True)
        plain = main.render_once(frame=frame, use_color=False)

        assert "\x1b[" in colored
        assert "\x1b[" not in plain

        colored_lines = colored.splitlines()
        plain_lines = plain.splitlines()
        assert len(colored_lines) <= main.HEIGHT
        assert len(plain_lines) == main.HEIGHT

        for line in colored_lines:
            assert len(strip_ansi(line)) <= main.WIDTH
        for line in plain_lines:
            assert len(line) == main.WIDTH

        rendered_frames.append(plain)

    assert len(set(rendered_frames)) > 1


def test_run_animation_bounded_restores_cursor(capsys: object) -> None:
    rc = main.run_animation(max_frames=2)
    assert rc == 0
    captured = capsys.readouterr()  # type: ignore[attr-defined]
    assert main.HIDE_CURSOR in captured.out
    assert main.SHOW_CURSOR in captured.out
    assert main.RESET in captured.out


def test_cli_once_outputs_color_frame_quickly() -> None:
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
    assert "\x1b[" in proc.stdout

    lines = proc.stdout.rstrip("\n").splitlines()
    assert 1 <= len(lines) <= main.HEIGHT
    for line in lines:
        assert len(strip_ansi(line)) <= main.WIDTH
