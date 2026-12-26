"""Tests for the Santa's Workshop wrapping robot."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from unittest import mock

import main

HERE = Path(__file__).resolve().parent
MAIN_PY = HERE / "main.py"


def test_canvas_clips_out_of_bounds() -> None:
    canvas = main.Canvas(width=10, height=3)
    canvas.put(-2, 0, "HELLO", main.BRIGHT_RED)
    canvas.put(8, 1, "WORLD", main.BRIGHT_GREEN)
    canvas.put(0, -1, "IGNORED")
    canvas.put(0, 5, "IGNORED")

    rendered = canvas.render()
    lines = rendered.splitlines()
    assert len(lines) == 3
    assert main.strip_ansi(lines[0]) == "LLO       "
    assert main.strip_ansi(lines[1]) == "        WO"
    assert main.strip_ansi(lines[2]) == "          "


def test_all_phases_and_themes_fit_60x18() -> None:
    for theme_idx in range(len(main.THEMES)):
        for phase_idx in range(len(main.PHASES)):
            for tick in (0, 1, 3):
                frame = main.build_frame(
                    phase_idx=phase_idx,
                    tick=tick,
                    wrapped_count=phase_idx,
                    theme_idx=theme_idx,
                ).render()
                assert "\033[" in frame
                lines = frame.splitlines()
                assert len(lines) <= 18
                for line in lines:
                    assert len(main.strip_ansi(line)) <= 60


def test_render_once_contains_finished_scene() -> None:
    output = main.render_once()
    assert "\033[" in output
    lines = output.splitlines()
    assert len(lines) <= 18
    for line in lines:
        assert len(main.strip_ansi(line)) <= 60

    plain = main.strip_ansi(output)
    assert "SANTA'S WORKSHOP" in plain
    assert "DONE" in plain
    assert "BOW" not in plain  # badge should be DONE, not BOW!
    assert "⋈" in plain


def test_main_once_cli_subprocess() -> None:
    result = subprocess.run(
        [sys.executable, str(MAIN_PY), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert result.returncode == 0
    assert "\033[" in result.stdout
    lines = result.stdout.rstrip("\n").splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert len(main.strip_ansi(line)) <= 60


def test_run_animation_handles_ctrl_c_cleanly(capsys) -> None:
    with mock.patch("main.time.sleep", side_effect=KeyboardInterrupt):
        main.run_animation(frame_delay=0.01)

    captured = capsys.readouterr()
    # Cursor hidden at start, restored and reset at exit
    assert "\033[?25l" in captured.out
    assert "\033[?25h" in captured.out
    assert captured.out.endswith(f"{main.RESET}\n")
