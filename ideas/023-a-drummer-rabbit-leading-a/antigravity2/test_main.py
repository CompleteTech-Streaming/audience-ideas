"""Tests for the Drummer Rabbit Toy Parade terminal animation."""

from __future__ import annotations

import io
import re
import subprocess
import sys
from pathlib import Path
from unittest import mock

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
MAIN_PATH = Path(__file__).resolve().parent / "main.py"


def _strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_once_cli_outputs_colored_60x18_frame() -> None:
    result = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert result.returncode == 0
    assert "\033[" in result.stdout

    plain_lines = _strip_ansi(result.stdout).splitlines()
    assert len(plain_lines) == main.HEIGHT
    assert all(len(line) <= main.WIDTH for line in plain_lines)
    assert "Drummer Rabbit's Toy Parade" in "\n".join(plain_lines)


def test_build_frame_wraps_cleanly_across_full_cycle() -> None:
    for tick in range(0, 120):
        canvas = main.build_frame(tick)
        assert len(canvas) == main.HEIGHT
        assert all(len(row) == main.WIDTH for row in canvas)

        rendered = main.render_canvas(canvas)
        plain_lines = _strip_ansi(rendered).split("\n")
        assert len(plain_lines) == main.HEIGHT
        assert all(len(line) == main.WIDTH for line in plain_lines)


def test_put_char_and_draw_text_bounds_and_wrapping() -> None:
    canvas = main.make_canvas(10, 4)

    # Out-of-bounds writes without wrap_x should not raise or mutate
    main.put_char(canvas, -1, 0, "X", main.RED, wrap_x=False)
    main.put_char(canvas, 10, 0, "X", main.RED, wrap_x=False)
    main.put_char(canvas, 0, -1, "X", main.RED, wrap_x=False)
    main.put_char(canvas, 0, 4, "X", main.RED, wrap_x=False)
    assert all(ch == " " for row in canvas for ch, _ in row)

    # Wrapping horizontally
    main.put_char(canvas, 12, 1, "A", main.CYAN, wrap_x=True)
    main.put_char(canvas, -1, 1, "B", main.CYAN, wrap_x=True)
    assert canvas[1][2] == ("A", main.CYAN)
    assert canvas[1][9] == ("B", main.CYAN)

    # Transparent spaces preserve existing characters
    main.draw_text(canvas, 0, 2, "12345", main.WHITE)
    main.draw_text(canvas, 0, 2, "X   Y", main.YELLOW, transparent_space=True)
    assert "".join(ch for ch, _ in canvas[2][:5]) == "X234Y"


def test_parse_args() -> None:
    assert main.parse_args([]).once is False
    assert main.parse_args(["--once"]).once is True


def test_run_animation_restores_cursor_on_keyboard_interrupt() -> None:
    buf = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", buf),
        mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        exit_code = main.main([])

    output = buf.getvalue()
    assert exit_code == 0
    assert main.HIDE_CURSOR in output
    assert main.SHOW_CURSOR in output
    assert output.endswith(main.RESET + main.SHOW_CURSOR + "\n")
