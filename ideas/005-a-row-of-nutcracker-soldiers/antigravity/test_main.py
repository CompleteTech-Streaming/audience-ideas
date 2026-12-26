"""Tests for the nutcracker parade terminal animation."""

from __future__ import annotations

import io
import subprocess
import sys
import time
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import main

HERE = Path(__file__).resolve().parent


def test_once_flag_dimensions_and_color(capsys) -> None:
    """--once prints a single 60x18 colored picture and returns 0."""
    rc = main.main(["--once"])
    assert rc == 0

    out = capsys.readouterr().out
    assert "\x1b[" in out
    assert "\x1b[0m" in out

    lines = out.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        visible = main.strip_ansi(line)
        assert len(visible) <= 60


def test_once_subprocess_completes_quickly() -> None:
    """Running main.py --once as a script finishes well within 2 seconds."""
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(HERE / "main.py"), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    elapsed = time.monotonic() - start
    assert proc.returncode == 0
    assert elapsed < 2.0
    lines = proc.stdout.splitlines()
    assert len(lines) == 18
    assert all(len(main.strip_ansi(line)) == 60 for line in lines)


def test_all_stride_phases_and_wrap_bounds() -> None:
    """Frames across all 4 stride phases and wrap boundary stay 60x18."""
    frames = [main.render_frame(f) for f in (0, 1, 2, 3, 64, 65)]
    for rendered in frames:
        lines = rendered.splitlines()
        assert len(lines) == main.HEIGHT
        for line in lines:
            assert len(main.strip_ansi(line)) == main.WIDTH

    # Adjacent frames should differ as soldiers march and clack
    assert main.strip_ansi(frames[0]) != main.strip_ansi(frames[1])
    assert main.strip_ansi(frames[1]) != main.strip_ansi(frames[2])


def test_canvas_clipping_out_of_bounds() -> None:
    """Drawing outside canvas bounds does not raise or resize the canvas."""
    canvas = main.make_canvas(10, 5)
    main.put_char(canvas, -5, 0, "X", fg=196)
    main.put_char(canvas, 15, 0, "X", fg=196)
    main.put_char(canvas, 0, -2, "X", fg=196)
    main.put_char(canvas, 0, 10, "X", fg=196)
    main.put_text(canvas, -3, 2, "ABCDEF", fg=220)
    assert len(canvas) == 5
    assert all(len(row) == 10 for row in canvas)
    assert "".join(c.ch for c in canvas[2][:3]) == "DEF"


def test_keyboard_interrupt_restores_cursor() -> None:
    """Ctrl+C during animation exits cleanly and restores the terminal cursor."""
    buf = io.StringIO()
    with redirect_stdout(buf):
        with mock.patch.object(main.time, "sleep", side_effect=KeyboardInterrupt):
            main.run_animation()
    output = buf.getvalue()
    assert "\x1b[?25l" in output
    assert "\x1b[?25h" in output
    assert "\x1b[0m" in output


def test_run_animation_max_frames() -> None:
    """run_animation(max_frames=2) renders two frames and exits cleanly."""
    buf = io.StringIO()
    with redirect_stdout(buf):
        with mock.patch.object(main.time, "sleep"):
            main.run_animation(max_frames=2)
    output = buf.getvalue()
    assert output.count("\x1b[H") == 2
    assert "\x1b[?25h" in output
