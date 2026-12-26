"""Tests for the gingerbread house terminal animation."""

from __future__ import annotations

import io
import random
import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest

import main as app


def test_once_output_dimensions_and_color(capsys: pytest.CaptureFixture[str]) -> None:
    rc = app.main(["--once"])
    assert rc == 0
    captured = capsys.readouterr().out
    assert "\x1b[" in captured

    lines = captured.rstrip("\n").split("\n")
    assert len(lines) <= app.HEIGHT
    assert len(lines) == app.HEIGHT
    for line in lines:
        assert app.visible_len(line) <= app.WIDTH
        assert app.visible_len(line) == app.WIDTH

    plain = app.ANSI_RE.sub("", captured)
    assert "Ready for Christmas!" in plain


def test_once_cli_subprocess_fast() -> None:
    script = Path(__file__).with_name("main.py")
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    lines = proc.stdout.rstrip("\n").split("\n")
    assert len(lines) == app.HEIGHT
    assert all(app.visible_len(line) <= app.WIDTH for line in lines)


def test_stages_progress_piece_by_piece() -> None:
    flakes = [(5, 1, "*"), (20, 2, "·")]
    rendered_stages = [
        app.ANSI_RE.sub("", app.build_frame(idx, tick=0, flakes=flakes, sub_frame=99))
        for idx in range(len(app.STAGES))
    ]
    for idx in range(1, len(rendered_stages)):
        assert rendered_stages[idx] != rendered_stages[idx - 1]
    for frame in rendered_stages:
        lines = frame.split("\n")
        assert len(lines) == app.HEIGHT
        assert all(len(line) == app.WIDTH for line in lines)


def test_canvas_clips_out_of_bounds() -> None:
    canvas = app.Canvas(10, 5)
    canvas.set_cell(-1, 0, "X")
    canvas.set_cell(10, 0, "X")
    canvas.set_cell(0, -1, "X")
    canvas.set_cell(0, 5, "X")
    canvas.draw_text(8, 2, "HELLO")
    rendered = app.ANSI_RE.sub("", canvas.render())
    lines = rendered.split("\n")
    assert len(lines) == 5
    assert all(len(line) == 10 for line in lines)
    assert lines[2].endswith("HE")


def test_step_flakes_stays_in_bounds() -> None:
    rng = random.Random(42)
    flakes = app.init_flakes(rng, count=25)
    for _ in range(30):
        flakes = app.step_flakes(flakes, rng)
        for x, y, ch in flakes:
            assert 0 <= x < app.WIDTH
            assert 0 <= y < app.HEIGHT - 2
            assert len(ch) == 1


def test_animation_exits_cleanly_on_keyboard_interrupt() -> None:
    buf = io.StringIO()
    with (
        mock.patch.object(sys, "stdout", buf),
        mock.patch.object(app.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        rc = app.main([])
    assert rc == 0
    out = buf.getvalue()
    assert app.SHOW_CURSOR in out
    assert app.RESET in out


def test_invalid_flag_exits_nonzero() -> None:
    with pytest.raises(SystemExit) as exc:
        app.parse_args(["--unknown-flag"])
    assert exc.value.code != 0
