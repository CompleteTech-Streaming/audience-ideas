"""Tests for the geese-pulling-a-tiny-sleigh terminal animation."""

from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path
from unittest import mock

import main

HERE = Path(__file__).resolve().parent
MAIN_PY = HERE / "main.py"


def test_strip_ansi_removes_escape_codes() -> None:
    sample = "\033[91mHello\033[0m \033[93mWorld\033[0m"
    assert main.strip_ansi(sample) == "Hello World"


def test_put_char_and_put_text_clip_safely() -> None:
    canvas = main.make_canvas(10, 5)
    main.put_char(canvas, -1, 0, "X", main.C_GOLD)
    main.put_char(canvas, 10, 0, "X", main.C_GOLD)
    main.put_char(canvas, 0, -1, "X", main.C_GOLD)
    main.put_char(canvas, 0, 5, "X", main.C_GOLD)
    main.put_text(canvas, 8, 2, "ABCD", main.C_SNOW)

    assert canvas[2][8] == ("A", main.C_SNOW)
    assert canvas[2][9] == ("B", main.C_SNOW)
    # Spaces should not overwrite existing characters
    main.put_text(canvas, 8, 2, " Z", main.C_GOLD)
    assert canvas[2][8] == ("A", main.C_SNOW)
    assert canvas[2][9] == ("Z", main.C_GOLD)


def test_render_frame_dimensions_and_content() -> None:
    for frame in (0, 1, 2, 15, 42, 99):
        output = main.render_frame(frame)
        lines = output.splitlines()
        assert len(lines) == main.HEIGHT
        for line in lines:
            visible = main.strip_ansi(line)
            assert len(visible) <= main.WIDTH
        # Must include ANSI colour codes
        assert "\033[" in output
        plain = main.strip_ansi(output)
        assert "╰═╦════╦═╯" in plain
        assert "╭o>" in plain


def test_run_animation_exits_cleanly_on_keyboard_interrupt() -> None:
    buf = io.StringIO()
    calls = 0

    def fake_sleep(_delay: float) -> None:
        nonlocal calls
        calls += 1
        if calls >= 2:
            raise KeyboardInterrupt

    with mock.patch.object(main.sys, "stdout", buf), mock.patch.object(
        main.time, "sleep", side_effect=fake_sleep
    ):
        main.run_animation(fps=60.0)

    written = buf.getvalue()
    assert main.HIDE_CURSOR in written
    assert written.endswith(main.RESET + main.SHOW_CURSOR + "\n")


def test_cli_once_prints_coloured_60x18_picture() -> None:
    proc = subprocess.run(
        [sys.executable, str(MAIN_PY), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=True,
    )
    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert len(main.strip_ansi(line)) <= 60
    assert "\033[" in proc.stdout
