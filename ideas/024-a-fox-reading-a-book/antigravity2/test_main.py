"""Tests for the fox reading a book by a frozen waterfall terminal animation."""

from __future__ import annotations

import io
import random
import signal
import subprocess
import sys
import time
from pathlib import Path

import main

MAIN_PATH = Path(__file__).with_name("main.py")


def test_once_cli_output_bounds_and_color() -> None:
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    elapsed = time.monotonic() - start
    assert elapsed < 2.0
    assert "\x1b[" in proc.stdout

    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= main.HEIGHT
    for line in lines:
        assert len(main.strip_ansi(line)) <= main.WIDTH


def test_canvas_ignores_out_of_bounds_writes() -> None:
    canvas = main.Canvas(width=10, height=4)
    canvas.put(-1, 0, "X", main.C_FOX)
    canvas.put(10, 0, "X", main.C_FOX)
    canvas.put(0, -1, "X", main.C_FOX)
    canvas.put(0, 4, "X", main.C_FOX)
    canvas.draw_text(8, 2, "HELLO", main.C_SNOW)

    rendered = canvas.render()
    lines = rendered.splitlines()
    assert len(lines) == 4
    for line in lines:
        assert len(main.strip_ansi(line)) == 10
    assert main.strip_ansi(lines[2]).endswith("HE")


def test_snowflake_wraps_within_bounds() -> None:
    rng = random.Random(7)
    flake = main.SnowFlake(rng)
    flake.x = main.WIDTH - 0.1
    flake.y = main.HEIGHT - 2.1
    flake.speed = 0.5
    flake.drift = 0.5
    flake.step(tick=5)
    assert 0.0 <= flake.x < main.WIDTH
    assert 0.0 <= flake.y < main.HEIGHT - 2


def test_animation_ticks_change_eyes_and_book_pages() -> None:
    base = main.strip_ansi(main.render_frame(tick=0))
    blink = main.strip_ansi(main.render_frame(tick=28))
    turn = main.strip_ansi(main.render_frame(tick=36))

    assert base != blink
    assert base != turn
    assert "•" in base
    assert "-" in blink
    assert "╱" in turn


def test_run_animation_restores_cursor(monkeypatch) -> None:
    buf = io.StringIO()
    monkeypatch.setattr(sys, "stdout", buf)
    monkeypatch.setattr(time, "sleep", lambda _s: None)

    main.run_animation(fps=60.0, max_frames=2)
    output = buf.getvalue()
    assert main.HIDE_CURSOR in output
    assert main.SHOW_CURSOR in output
    assert output.endswith(main.RESET + main.SHOW_CURSOR + "\n")


def test_sigint_exits_cleanly() -> None:
    proc = subprocess.Popen(
        [sys.executable, str(MAIN_PATH)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        time.sleep(0.25)
        proc.send_signal(signal.SIGINT)
        stdout, stderr = proc.communicate(timeout=2)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()

    assert proc.returncode == 0
    assert stderr == ""
    assert main.SHOW_CURSOR in stdout
