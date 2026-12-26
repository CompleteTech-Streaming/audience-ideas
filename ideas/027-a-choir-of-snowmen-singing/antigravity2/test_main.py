"""Tests for the choir of snowmen terminal program."""

from __future__ import annotations

from pathlib import Path
import re
import subprocess
import sys
import time

import pytest

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
MAIN_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_once_cli_dimensions_color_and_speed() -> None:
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    elapsed = time.monotonic() - start

    assert proc.returncode == 0
    assert elapsed < 2.0
    assert "\x1b[" in proc.stdout

    lines = proc.stdout.rstrip("\n").splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert len(strip_ansi(line)) <= 60


@pytest.mark.parametrize("tick", [0, 1, 7, 10, 16, 31])
def test_render_frame_exact_bounds_and_reset(tick: int) -> None:
    frame = main.render_frame(tick=tick, once=False)
    lines = frame.splitlines()
    assert len(lines) == main.HEIGHT == 18
    for line in lines:
        assert line.endswith(main.RESET)
        assert len(strip_ansi(line)) == main.WIDTH == 60


def test_animation_frames_evolve_over_time() -> None:
    frames = {main.render_frame(tick=t, once=False) for t in range(12)}
    assert len(frames) > 4


def test_canvas_ignores_out_of_bounds_and_long_char() -> None:
    canvas = main.Canvas(width=10, height=4)
    canvas.put(-1, 0, "X")
    canvas.put(10, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(0, 4, "X")
    canvas.put(2, 2, "AB")  # ignored because len != 1
    canvas.text(-2, 1, "HELLO")

    lines = [strip_ansi(line) for line in canvas.render().splitlines()]
    assert len(lines) == 4
    assert all(len(line) == 10 for line in lines)
    assert lines[1].startswith("LLO")


def test_run_animation_exits_cleanly_on_keyboard_interrupt(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def raise_interrupt(_seconds: float) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", raise_interrupt)
    rc = main.run_animation(frame_delay=0.01)

    captured = capsys.readouterr()
    assert rc == 0
    assert main.HIDE_CURSOR in captured.out
    assert main.SHOW_CURSOR in captured.out
    assert main.RESET in captured.out


def test_unknown_flag_exits_nonzero() -> None:
    with pytest.raises(SystemExit) as exc:
        main.parse_args(["--not-a-valid-flag"])
    assert exc.value.code != 0
