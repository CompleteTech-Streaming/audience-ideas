"""Unit tests for the toy shop window animation."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from unittest import mock

import main

ANSI_RE = re.compile(r"\033\[[0-9;?]*[A-Za-z]")
MAIN_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_canvas_clipping_preserves_inner_border() -> None:
    """clip_inner=True must never overwrite columns 0 or WIDTH - 1."""
    canvas = main.Canvas()
    canvas.put(0, 5, "║")
    canvas.put(main.WIDTH - 1, 5, "║")
    canvas.draw_text(-2, 5, "XXXXXX", clip_inner=True)
    canvas.draw_text(main.WIDTH - 4, 5, "XXXXXX", clip_inner=True)

    lines = strip_ansi(canvas.render()).splitlines()
    assert lines[5][0] == "║"
    assert lines[5][-1] == "║"
    assert lines[5][1:4] == "XXX"
    assert lines[5][-4:-1] == "XXX"


def test_render_frame_dimensions_across_full_cycle() -> None:
    """Every frame in a full train cycle must be exactly 60x18 visible chars."""
    for frame in range(0, 105, 3):
        rendered = main.render_frame(frame)
        assert "\033[" in rendered
        plain_lines = strip_ansi(rendered).splitlines()
        assert len(plain_lines) == main.HEIGHT
        for row_idx, line in enumerate(plain_lines):
            assert len(line) == main.WIDTH, (
                f"frame={frame} row={row_idx} width={len(line)} != {main.WIDTH}"
            )
        # Window side borders remain intact on interior rows
        for row_idx in range(1, main.HEIGHT - 1):
            assert plain_lines[row_idx][0] in {"║", "╠", "╟"}
            assert plain_lines[row_idx][-1] in {"║", "╣", "╢"}


def test_animation_changes_between_frames() -> None:
    """Train, steam, lights, and spinning tops should animate across frames."""
    frame_a = strip_ansi(main.render_frame(10))
    frame_b = strip_ansi(main.render_frame(11))
    assert frame_a != frame_b


def test_run_animation_handles_ctrl_c_cleanly(capsys: object) -> None:
    """KeyboardInterrupt should exit run_animation cleanly and restore the cursor."""
    with mock.patch("main.time.sleep", side_effect=[None, KeyboardInterrupt]):
        main.run_animation(delay=0.0)

    captured = capsys.readouterr()  # type: ignore[attr-defined]
    assert "\033[?25l" in captured.out
    assert "\033[?25h" in captured.out
    assert captured.out.endswith("\n")


def test_cli_once_outputs_valid_color_frame() -> None:
    """Running main.py --once via CLI exits 0 within 2s and prints 60x18 color output."""
    result = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert result.returncode == 0
    assert "\033[" in result.stdout
    plain_lines = strip_ansi(result.stdout.rstrip("\n")).splitlines()
    assert len(plain_lines) == main.HEIGHT
    assert all(len(line) == main.WIDTH for line in plain_lines)
