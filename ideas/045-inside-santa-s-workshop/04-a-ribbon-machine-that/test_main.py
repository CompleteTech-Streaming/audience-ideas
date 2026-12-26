"""Tests for Santa's Workshop: Bow-O-Matic 3000."""

from __future__ import annotations

import io
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import main

HERE = Path(__file__).resolve().parent


def test_visible_len_ignores_ansi() -> None:
    colored = f"{main.BRIGHT_RED}HELLO{main.RESET} {main.CYAN}WORLD{main.RESET}"
    assert main.visible_len(colored) == 11


def test_pad_row_pads_and_truncates() -> None:
    padded = main.pad_row("abc", width=6)
    assert main.visible_len(padded) == 6
    assert padded == "abc   "

    truncated = main.pad_row(f"{main.RED}abcdefghij{main.RESET}", width=5)
    assert main.visible_len(truncated) == 5
    assert truncated == "abcde"


def test_all_cycle_frames_fit_60_by_18() -> None:
    """Every phase and ribbon style must render exactly 60x18 with ANSI colors."""
    for style_idx in range(len(main.RIBBON_STYLES)):
        for tick in range(32):
            frame = main.render_frame(tick=tick, bows_done=tick, style_idx=style_idx)
            assert len(frame) == main.HEIGHT
            for row in frame:
                assert main.visible_len(row) == main.WIDTH
            joined = "\n".join(frame)
            assert "\033[" in joined


def test_main_once_cli() -> None:
    """Running main.py --once prints one colored 60x18 picture within 2 seconds."""
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(HERE / "main.py"), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    elapsed = time.monotonic() - start
    assert proc.returncode == 0
    assert elapsed < 2.0
    assert "\033[" in proc.stdout

    lines = proc.stdout.splitlines()
    assert len(lines) == main.HEIGHT
    for line in lines:
        assert main.visible_len(line) <= main.WIDTH
        assert main.visible_len(line) == main.WIDTH


def test_run_animation_exits_cleanly_on_interrupt() -> None:
    """Simulated Ctrl+C restores cursor and resets terminal colors."""
    buf = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", buf),
        mock.patch("time.sleep", side_effect=KeyboardInterrupt),
    ):
        main.run_animation(fps=10.0)

    output = buf.getvalue()
    assert main.HIDE_CURSOR in output
    assert output.endswith(main.RESET + main.SHOW_CURSOR + "\n")
