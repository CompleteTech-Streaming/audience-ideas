"""Tests for the badger baking star-shaped cookies terminal program."""

from __future__ import annotations

import io
import subprocess
import sys
import time
from pathlib import Path

import main

HERE = Path(__file__).resolve().parent
MAIN_PY = HERE / "main.py"


def test_visible_len_strips_ansi() -> None:
    colored = main.colour("★ cookie", main.YELLOW)
    assert main.visible_len(colored) == len("★ cookie")


def test_fit_col_pads_and_truncates_ansi() -> None:
    short = main.colour("hi", main.CYAN)
    padded = main.fit_col(short, 6)
    assert main.visible_len(padded) == 6

    long = main.colour("abcdefghij", main.RED)
    truncated = main.fit_col(long, 5)
    assert main.visible_len(truncated) == 5
    assert main.ANSI_RE.sub("", truncated) == "abcde"


def test_all_animation_frames_fit_60x18() -> None:
    for tick in range(32):
        frame = main.render_frame(tick=tick, once=False)
        assert len(frame) <= main.HEIGHT, f"tick {tick} exceeded {main.HEIGHT} rows"
        for row_idx, line in enumerate(frame):
            vlen = main.visible_len(line)
            assert vlen <= main.WIDTH, (
                f"tick {tick} row {row_idx} width {vlen} > {main.WIDTH}"
            )


def test_once_frame_has_colour_and_stars() -> None:
    frame = main.render_frame(tick=0, once=True)
    assert len(frame) <= main.HEIGHT
    for line in frame:
        assert main.visible_len(line) <= main.WIDTH
    joined = "\n".join(frame)
    assert "\033[" in joined
    assert "★" in joined
    assert "OVEN" in main.ANSI_RE.sub("", joined)


def test_cli_once_subprocess() -> None:
    proc = subprocess.run(
        [sys.executable, str(MAIN_PY), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    assert proc.returncode == 0
    assert "\033[" in proc.stdout
    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= main.HEIGHT
    for idx, line in enumerate(lines):
        assert main.visible_len(line) <= main.WIDTH, f"line {idx} too wide"


def test_cli_help_exits_zero() -> None:
    proc = subprocess.run(
        [sys.executable, str(MAIN_PY), "--help"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    assert proc.returncode == 0
    assert "--once" in proc.stdout


def test_animation_handles_ctrl_c_cleanly(monkeypatch) -> None:
    buf = io.StringIO()
    monkeypatch.setattr(sys, "stdout", buf)

    def interrupt(_delay: float) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(time, "sleep", interrupt)
    rc = main.main([])
    output = buf.getvalue()
    assert rc == 0
    assert "\033[?25l" in output
    assert "\033[?25h" in output
    assert main.RESET in output
