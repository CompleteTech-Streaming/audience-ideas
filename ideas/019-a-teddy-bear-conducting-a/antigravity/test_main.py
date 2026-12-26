"""Tests for Teddy's Toy Brass Band terminal animation."""

from __future__ import annotations

import io
import re
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")
MAIN_PATH = Path(__file__).resolve().parent / "main.py"


def _strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_frame_dimensions_and_color_all_beats() -> None:
    """Every frame across beats and bars must fit within 60x18."""
    for tick in range(20):
        colored = main.render_frame(tick=tick, use_color=True)
        plain = main.render_frame(tick=tick, use_color=False)

        assert len(colored) == 18
        assert len(plain) == 18

        joined_colored = "\n".join(colored)
        joined_plain = "\n".join(plain)
        assert "\033[" in joined_colored
        assert "\033[" not in joined_plain

        for row in colored:
            visible = _strip_ansi(row)
            assert len(visible) == 60
        for row in plain:
            assert len(row) == 60


def test_animation_changes_across_beats() -> None:
    """Beats 0..3 should produce distinct conducting frames and bar updates."""
    beat_frames = ["\n".join(main.render_frame(tick=t, use_color=False)) for t in range(4)]
    assert len(set(beat_frames)) == 4

    bar1 = _strip_ansi(main.render_frame(tick=0, use_color=False)[-1])
    bar2 = _strip_ansi(main.render_frame(tick=4, use_color=False)[-1])
    assert "Bar 01 · Beat 1/4" in bar1
    assert "Bar 02 · Beat 1/4" in bar2


def test_canvas_clips_out_of_bounds_safely() -> None:
    """Writing outside canvas bounds must clip without raising or resizing."""
    canvas = main.Canvas(width=10, height=4)
    canvas.put(-2, 0, "HELLO", main.BRIGHT_YELLOW)
    canvas.put(8, 1, "WORLD", main.RED)
    canvas.put(0, -1, "ABOVE", main.GREEN)
    canvas.put(0, 10, "BELOW", main.BLUE)
    canvas.put_sprite(3, -1, ["ABCD", "EFGH"], main.CYAN)

    assert len(canvas.chars) == 4
    assert all(len(row) == 10 for row in canvas.chars)
    assert canvas.render_row(0, use_color=False) == "LLOEFGH   "
    assert canvas.render_row(1, use_color=False) == " " * 8 + "WO"


def test_cli_once_outputs_valid_colored_frame() -> None:
    """Running main.py --once must print one <=60x18 colored picture quickly."""
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0
    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    assert "\033[" in proc.stdout
    for line in lines:
        assert len(_strip_ansi(line)) <= 60


def test_keyboard_interrupt_exits_cleanly() -> None:
    """Ctrl+C during the animation loop must restore the cursor and exit 0."""
    buf = io.StringIO()
    with (
        patch.object(sys, "stdout", buf),
        patch.object(main.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        rc = main.main([])

    assert rc == 0
    output = buf.getvalue()
    assert main.HIDE_CURSOR in output
    assert main.SHOW_CURSOR in output
    assert output.endswith(main.RESET + main.SHOW_CURSOR + "\n")
