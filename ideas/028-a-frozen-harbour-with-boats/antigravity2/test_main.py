"""Tests for the frozen harbour terminal animation."""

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
MAIN_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_once_cli_outputs_colour_frame_within_bounds() -> None:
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
    assert "\x1b[38;5;" in proc.stdout

    lines = proc.stdout.splitlines()
    assert len(lines) == main.ROWS
    for line in lines:
        visible = strip_ansi(line)
        assert len(visible) <= main.COLS
        assert len(visible) == main.COLS


def test_render_frame_across_ticks() -> None:
    frame0 = main.render_frame(tick=0)
    frame3 = main.render_frame(tick=3)

    assert len(frame0) == main.ROWS
    assert len(frame3) == main.ROWS
    assert frame0 != frame3

    for line in frame0 + frame3:
        assert len(strip_ansi(line)) == main.COLS
        if "\x1b[" in line:
            assert line.rfind(main.RESET) > line.rfind("\x1b[38;")


def test_canvas_ignores_out_of_bounds_and_multichar() -> None:
    canvas = main.Canvas(cols=10, rows=4)
    canvas.put(-1, 0, "X", main.FG_SNOW)
    canvas.put(0, -1, "X", main.FG_SNOW)
    canvas.put(10, 0, "X", main.FG_SNOW)
    canvas.put(0, 4, "X", main.FG_SNOW)
    canvas.put(2, 2, "AB", main.FG_SNOW)
    canvas.put(1, 1, "*", main.FG_SNOW)

    lines = canvas.render()
    assert len(lines) == 4
    assert [strip_ansi(line) for line in lines] == [
        "          ",
        " *        ",
        "          ",
        "          ",
    ]
    assert main.RESET in lines[1]
    assert lines[1].rfind(main.RESET) > lines[1].rfind("\x1b[38;")


def test_parse_args_and_main_once(capsys: object) -> None:
    assert main.parse_args([]).once is False
    assert main.parse_args(["--once"]).once is True
    assert main.main(["--once"]) == 0


def test_run_animation_exits_cleanly_on_keyboard_interrupt() -> None:
    fake_stdout = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", fake_stdout),
        mock.patch("main.time.sleep", side_effect=KeyboardInterrupt),
    ):
        code = main.run_animation()

    assert code == 0
    output = fake_stdout.getvalue()
    assert main.HIDE_CURSOR in output
    assert output.endswith(main.RESET + main.SHOW_CURSOR + "\n")
