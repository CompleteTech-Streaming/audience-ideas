"""Tests for the Winter Animal Games medal ceremony."""

from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

import main as ceremony

MAIN_PY = Path(__file__).with_name("main.py")


def test_once_cli_dimensions_color_and_speed() -> None:
    """`main.py --once` prints a color 60x18 picture and exits within 2 seconds."""
    proc = subprocess.run(
        [sys.executable, str(MAIN_PY), "--once"],
        capture_output=True,
        text=True,
        timeout=2.0,
        check=False,
    )
    assert proc.returncode == 0
    assert "\x1b[" in proc.stdout, "Expected ANSI colour escapes in --once output"

    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for idx, line in enumerate(lines):
        assert ceremony.visible_len(line) <= 60, f"Line {idx} exceeds 60 columns"

    plain = ceremony.ANSI_RE.sub("", proc.stdout)
    for expected in ("WINTER ANIMAL GAMES", "FROGGY", "GOAT", "PIG", "GOLD", "SILVER", "BRONZE"):
        assert expected in plain


def test_render_frame_animates_within_bounds() -> None:
    """Multiple animation ticks stay within 60x18 and produce distinct frames."""
    frames = [ceremony.render_frame(tick=t, once=False) for t in range(12)]
    for frame in frames:
        assert len(frame) == ceremony.HEIGHT
        for line in frame:
            assert ceremony.visible_len(line) <= ceremony.WIDTH
            if "\x1b[" in line:
                assert line.rstrip(" ").endswith(ceremony.RESET)

    assert frames[0] != frames[1]
    assert frames[0] != frames[4]


def test_visible_len_strips_ansi() -> None:
    """visible_len ignores ANSI colour sequences."""
    assert ceremony.visible_len("") == 0
    assert ceremony.visible_len("hello") == 5
    colored = f"{ceremony.BOLD}{ceremony.GOLD}1st{ceremony.RESET}"
    assert ceremony.visible_len(colored) == 3


def test_put_text_clips_out_of_bounds() -> None:
    """Drawing outside the 60x18 canvas clips safely without errors."""
    chars, colors = ceremony._new_canvas()
    ceremony._put_text(chars, colors, -1, 0, "HIDDEN", ceremony.RED)
    ceremony._put_text(chars, colors, ceremony.HEIGHT, 0, "HIDDEN", ceremony.RED)
    ceremony._put_text(chars, colors, 0, ceremony.WIDTH - 2, "ABCDE", ceremony.GREEN)
    assert chars[0][ceremony.WIDTH - 2] == "A"
    assert chars[0][ceremony.WIDTH - 1] == "B"


def test_run_animation_exits_cleanly_on_ctrl_c() -> None:
    """KeyboardInterrupt restores cursor and exits cleanly."""
    buf = io.StringIO()
    with patch.object(sys, "stdout", buf), patch("time.sleep", side_effect=KeyboardInterrupt):
        ceremony.run_animation(frame_delay=0.01)

    output = buf.getvalue()
    assert "\x1b[?25l" in output
    assert "\x1b[?25h" in output
    assert output.endswith(ceremony.RESET + "\n")


def test_unknown_flag_exits_nonzero() -> None:
    """Invalid CLI flags fail cleanly via argparse."""
    with pytest.raises(SystemExit) as exc_info:
        ceremony.parse_args(["--not-a-valid-flag"])
    assert exc_info.value.code != 0
