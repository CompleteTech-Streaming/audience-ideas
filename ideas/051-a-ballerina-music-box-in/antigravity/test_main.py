"""Tests for the ballerina music box in a snowy window."""

from __future__ import annotations

import io
import re
import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
MAIN_PATH = Path(__file__).with_name("main.py")


def _strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_once_cli_outputs_colored_60x18_picture() -> None:
    """Running main.py --once prints a coloured <=60x18 frame within 2 seconds."""
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2.0,
        check=False,
    )
    assert proc.returncode == 0
    assert "\x1b[" in proc.stdout, "Expected ANSI colour codes in --once output"

    lines = proc.stdout.rstrip("\n").splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        visible = _strip_ansi(line)
        assert len(visible) <= 60


@pytest.mark.parametrize("tick", [0, 1, 4, 7, 19])
def test_render_frame_exact_dimensions_plain(tick: int) -> None:
    """render_frame with use_color=False produces exact 60x18 text with no ANSI."""
    frame = main.render_frame(tick=tick, use_color=False)
    assert "\x1b[" not in frame
    lines = frame.splitlines()
    assert len(lines) == 18
    for line in lines:
        assert len(line) == 60


def test_animation_frames_advance() -> None:
    """Consecutive ticks produce distinct frames (ballerina, snow, key, notes)."""
    frames = [main.render_frame(tick=t, use_color=False) for t in range(8)]
    assert len(set(frames)) == 8


def test_canvas_ignores_out_of_bounds_writes() -> None:
    """Writing outside the 60x18 canvas bounds does not raise or resize."""
    canvas = main.Canvas(width=60, height=18)
    canvas.put(-5, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(60, 0, "X")
    canvas.put(0, 18, "X")
    canvas.text(58, 17, "ABCDEF", skip_space=False)

    rendered = canvas.render(use_color=False)
    lines = rendered.splitlines()
    assert len(lines) == 18
    assert all(len(line) == 60 for line in lines)
    assert lines[17].endswith("AB")


def test_invalid_cli_argument_exits_nonzero() -> None:
    """Unknown CLI arguments fail cleanly."""
    with pytest.raises(SystemExit) as exc_info:
        main.parse_args(["--not-a-valid-flag"])
    assert exc_info.value.code != 0


def test_run_animation_restores_cursor_on_keyboard_interrupt() -> None:
    """Interrupting the animation loop exits 0 and emits RESET + SHOW_CURSOR."""
    buf = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", buf),
        mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        rc = main.run_animation(fps=10.0)

    output = buf.getvalue()
    assert rc == 0
    assert main.HIDE_CURSOR in output
    assert output.endswith(main.RESET + main.SHOW_CURSOR + "\n")
