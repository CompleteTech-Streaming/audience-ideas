"""Tests for A string quartet of foxes in winter coats."""

from __future__ import annotations

import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_render_frame_dimensions_and_color() -> None:
    for tick in (0, 1, 2, 10, 25, 50):
        colored = main.render_frame(tick=tick, once=False, use_color=True)
        assert "\x1b[38;5;" in colored
        plain = strip_ansi(colored)
        lines = plain.splitlines()
        assert len(lines) <= main.HEIGHT
        assert len(lines) == main.HEIGHT
        for line in lines:
            assert len(line) <= main.WIDTH
            assert len(line) == main.WIDTH


def test_render_frame_once_no_color() -> None:
    out = main.render_frame(tick=2, once=True, use_color=False)
    assert "\x1b[" not in out
    lines = out.splitlines()
    assert len(lines) == main.HEIGHT
    assert all(len(line) == main.WIDTH for line in lines)
    assert "Fox String Quartet" in out


def test_animation_changes_across_ticks() -> None:
    f0 = strip_ansi(main.render_frame(tick=0, once=False, use_color=False))
    f2 = strip_ansi(main.render_frame(tick=2, once=False, use_color=False))
    assert f0 != f2


def test_canvas_ignores_out_of_bounds() -> None:
    canvas = main.Canvas(10, 5)
    canvas.put(-1, 0, "X", 196)
    canvas.put(10, 0, "X", 196)
    canvas.put(0, -1, "X", 196)
    canvas.put(0, 5, "X", 196)
    canvas.text(8, 0, "HELLO", 220)
    lines = canvas.render_lines(use_color=False)
    assert len(lines) == 5
    assert all(len(line) == 10 for line in lines)
    assert lines[0].endswith("HE")


def test_cli_once_subprocess() -> None:
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    elapsed = time.monotonic() - start
    assert proc.returncode == 0
    assert elapsed < 2.0
    assert "\x1b[38;5;" in proc.stdout
    plain_lines = strip_ansi(proc.stdout).splitlines()
    assert len(plain_lines) <= main.HEIGHT
    assert all(len(line) <= main.WIDTH for line in plain_lines)


def test_cli_once_respects_no_color() -> None:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once", "--no-color"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0
    assert "\x1b[" not in proc.stdout


def test_animation_exits_cleanly_on_sigint() -> None:
    proc = subprocess.Popen(
        [sys.executable, str(SCRIPT_PATH)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        time.sleep(0.35)
        proc.send_signal(signal.SIGINT)
        stdout, stderr = proc.communicate(timeout=2)
    except Exception:
        proc.kill()
        raise
    assert proc.returncode == 0
    assert stderr == ""
    assert stdout.endswith(main.RESET)
