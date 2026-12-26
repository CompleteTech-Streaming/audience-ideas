"""Tests for the husky pulling a sled animation."""

from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

import pytest

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_canvas_bounds_and_dimensions() -> None:
    canvas = main.Canvas()
    # Out-of-bounds writes must be ignored without raising
    canvas.put(-1, 0, "X", main.C_SNOW)
    canvas.put(main.WIDTH, 0, "X", main.C_SNOW)
    canvas.put(0, -1, "X", main.C_SNOW)
    canvas.put(0, main.HEIGHT, "X", main.C_SNOW)
    canvas.put_text(main.WIDTH - 2, 0, "HELLO", main.C_SNOW)

    lines = canvas.render_lines()
    assert len(lines) == main.HEIGHT == 18
    for line in lines:
        assert len(strip_ansi(line)) == main.WIDTH == 60


@pytest.mark.parametrize("frame", [0, 1, 2, 3, 12, 71, 72, 150])
def test_render_frame_size_and_ansi(frame: int) -> None:
    output = main.render_frame(frame)
    assert "\x1b[" in output
    lines = output.splitlines()
    assert len(lines) == 18
    for line in lines:
        visible = strip_ansi(line)
        assert len(visible) <= 60


def test_once_cli_subprocess() -> None:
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
    lines = proc.stdout.splitlines()
    assert len(lines) == 18
    for line in lines:
        assert len(strip_ansi(line)) <= 60


def test_parse_args_invalid_exits() -> None:
    with pytest.raises(SystemExit):
        main.parse_args(["--unknown-flag"])


def test_run_animation_handles_ctrl_c_cleanly(capsys: pytest.CaptureFixture[str]) -> None:
    with patch.object(main.time, "sleep", side_effect=KeyboardInterrupt):
        code = main.run_animation(fps=10.0)
    assert code == 0
    captured = capsys.readouterr().out
    assert "\x1b[?25l" in captured
    assert "\x1b[?25h" in captured
    assert main.RESET in captured
