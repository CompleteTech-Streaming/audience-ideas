"""Tests for the owl in a Santa hat under the northern lights."""

from __future__ import annotations

import io
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import pytest

import main as owl_main


def test_render_frame_dimensions_and_bounds() -> None:
    for idx in (-5, 0, 3, 12, 23, 100):
        lines = owl_main.render_frame(idx, use_color=True)
        assert len(lines) == owl_main.HEIGHT
        for line in lines:
            visible = owl_main.strip_ansi(line)
            assert len(visible) <= owl_main.WIDTH


def test_render_frame_color_toggle() -> None:
    colored = "\n".join(owl_main.render_frame(12, use_color=True))
    plain = "\n".join(owl_main.render_frame(12, use_color=False))
    assert "\x1b[" in colored
    assert "\x1b[" not in plain


def test_owl_hoot_and_blink_cycles() -> None:
    hoot_frame = owl_main.strip_ansi("\n".join(owl_main.render_frame(12)))
    blink_frame = owl_main.strip_ansi("\n".join(owl_main.render_frame(3)))
    quiet_frame = owl_main.strip_ansi("\n".join(owl_main.render_frame(0)))

    assert "Hoo" in hoot_frame
    assert "(O) (O)" in hoot_frame
    assert "(-) (-)" in blink_frame
    assert "(o) (o)" in quiet_frame
    assert "Hoo" not in quiet_frame


def test_frames_animate_over_time() -> None:
    f0 = owl_main.render_frame(0)
    f5 = owl_main.render_frame(5)
    f12 = owl_main.render_frame(12)
    assert f0 != f5
    assert f5 != f12


def test_main_once_in_process(capsys: pytest.CaptureFixture[str]) -> None:
    rc = owl_main.main(["--once"])
    assert rc == 0
    captured = capsys.readouterr()
    lines = captured.out.splitlines()
    assert len(lines) == owl_main.HEIGHT
    assert "\x1b[" in captured.out
    for line in lines:
        assert len(owl_main.strip_ansi(line)) <= owl_main.WIDTH


def test_main_once_subprocess() -> None:
    script = Path(__file__).with_name("main.py")
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    elapsed = time.monotonic() - start
    assert proc.returncode == 0
    assert elapsed < 2.0
    lines = proc.stdout.splitlines()
    assert len(lines) == owl_main.HEIGHT
    assert "\x1b[" in proc.stdout
    for line in lines:
        assert len(owl_main.strip_ansi(line)) <= owl_main.WIDTH


def test_keyboard_interrupt_cleans_up_terminal() -> None:
    buf = io.StringIO()
    with mock.patch.object(sys, "stdout", buf):
        with mock.patch.object(owl_main.time, "sleep", side_effect=KeyboardInterrupt):
            rc = owl_main.run_animation(frames=None, fps=10.0)
    assert rc == 0
    out = buf.getvalue()
    assert owl_main.HIDE_CURSOR in out
    assert owl_main.SHOW_CURSOR in out
    assert owl_main.RESET in out


def test_invalid_cli_argument_exits_nonzero() -> None:
    with pytest.raises(SystemExit) as exc_info:
        owl_main.main(["--not-a-real-flag"])
    assert exc_info.value.code != 0
