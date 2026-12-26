"""Tests for A rabbit knitting the longest scarf in the world."""

from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
MAIN_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_render_scene_dimensions_and_color() -> None:
    for frame in (0, 7, 15, 24, 99):
        output = main.render_scene(frame=frame)
        assert "\x1b[" in output
        lines = output.splitlines()
        assert len(lines) == main.HEIGHT == 18
        for line in lines:
            visible = strip_ansi(line)
            assert len(visible) == main.WIDTH == 60


def test_canvas_clips_out_of_bounds() -> None:
    canvas = main.Canvas(10, 5)
    canvas.put(-1, 0, "X", "red")
    canvas.put(10, 0, "X", "red")
    canvas.put(0, -1, "X", "red")
    canvas.put(0, 5, "X", "red")
    canvas.text(8, 2, "HELLO", "green")
    rendered = strip_ansi(canvas.render()).splitlines()
    assert len(rendered) == 5
    assert all(len(row) == 10 for row in rendered)
    assert rendered[2].endswith("HE")


def test_scarf_length_grows_with_frames() -> None:
    lengths = [main.scarf_length_meters(f) for f in range(5)]
    assert lengths == sorted(lengths)
    assert lengths[-1] > lengths[0]


def test_once_cli_in_subprocess() -> None:
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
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
    assert len(lines) <= 18
    assert all(len(strip_ansi(line)) <= 60 for line in lines)
    plain = strip_ansi(proc.stdout)
    assert "WORLD" in plain
    assert "RECORD!" in plain


def test_animation_exits_cleanly_on_ctrl_c(capsys: object) -> None:
    with mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt):
        code = main.run_animation(fps=10.0)
    assert code == 0
    captured = capsys.readouterr()  # type: ignore[attr-defined]
    assert main.HIDE_CURSOR in captured.out
    assert main.SHOW_CURSOR in captured.out
    assert main.RESET in captured.out
