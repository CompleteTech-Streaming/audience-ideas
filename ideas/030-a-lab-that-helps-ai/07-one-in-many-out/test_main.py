"""Tests for One in, many out."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import time

import pytest

import main as app

FOLDER = Path(__file__).resolve().parent


def test_step_state_work_math() -> None:
    state = app.step_state(24, total_frames=24, clip=1)
    assert state.old_decodes == 72
    assert state.new_decodes == 24
    assert state.new_scales == 72
    assert state.old_work == 7200
    assert state.new_work == 2880
    assert state.saved_work == 4320
    assert state.saved_pct == 60


def test_step_state_zero_frames() -> None:
    state = app.step_state(0, total_frames=24, clip=2)
    assert state.old_work == 0
    assert state.new_work == 0
    assert state.saved_work == 0
    assert state.saved_pct == 0


@pytest.mark.parametrize(
    ("frame", "total"),
    [
        (-1, 24),
        (25, 24),
        (0, 0),
        (0, -5),
    ],
)
def test_step_state_invalid_bounds(frame: int, total: int) -> None:
    with pytest.raises(ValueError):
        app.step_state(frame, total_frames=total)


def test_render_frame_dimensions_and_content() -> None:
    for frame in (0, 12, 24):
        state = app.step_state(frame, total_frames=24, clip=1)
        lines = app.render_frame(state, use_color=True)
        assert len(lines) <= 18
        for line in lines:
            assert app.visible_len(line) <= 60

    plain = "\n".join(app.render_frame(app.step_state(24), use_color=False))
    assert "ONE IN, MANY OUT" in plain
    assert "3x DECODE" in plain
    assert "1x DECODE + SPLIT" in plain
    assert "7,200 ops" in plain
    assert "2,880 ops" in plain


def test_cli_once_outputs_color_within_bounds_and_time() -> None:
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(FOLDER / "main.py"), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    elapsed = time.monotonic() - start

    assert proc.returncode == 0
    assert elapsed < 2.0
    assert "\x1b[" in proc.stdout

    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert app.visible_len(line) <= 60
