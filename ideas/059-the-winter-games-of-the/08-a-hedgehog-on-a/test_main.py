"""Tests for the hedgehog on a snowboard. The endless animation is never run here."""
import io
import re
import subprocess
import sys
from pathlib import Path

import pytest

import main

HERE = Path(__file__).resolve().parent
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def visible(text):
    return ANSI.sub("", text)


def test_render_fills_exactly_60_by_18():
    canvas = main.render(2.0)
    assert len(canvas.cells) == main.HEIGHT == 18
    assert all(len(row) == main.WIDTH == 60 for row in canvas.cells)


def test_text_is_18_lines_of_at_most_60_columns():
    lines = main.to_text(main.render(2.0)).split("\n")
    assert len(lines) == 18
    assert all(len(visible(line)) == 60 for line in lines)


def test_every_cell_has_a_background():
    canvas = main.render(7.3)
    assert all(cell[2] is not None for row in canvas.cells for cell in row)


def test_same_time_gives_same_picture():
    assert main.to_text(main.render(3.25)) == main.to_text(main.render(3.25))


def test_the_picture_changes_over_time():
    assert main.to_text(main.render(1.0)) != main.to_text(main.render(1.5))


def test_sprite_frames_have_the_same_shape():
    for frame in main.SPRITE_FRAMES:
        assert len(frame) == main.SPRITE_TOP_TO_BOARD + 1
        assert all(len(row) == main.SPRITE_WIDTH for row in frame)
        assert set("".join(frame)) <= set(main.SPRITE_KEYS) | {" "}


def test_hedgehog_stays_on_screen_at_every_frame():
    for step in range(0, 600):
        t = step / 12
        canvas = main.render(t)
        text = visible(main.to_text(canvas))
        assert "•" in text and "▬" in text, f"hedgehog missing at t={t}"


def test_surface_stays_inside_the_screen():
    for wx in range(-200, 2000):
        assert 0 < main.surface(wx) < main.HEIGHT - 1
        assert 0 <= main.mountain_top(wx) < main.surface(wx)


def test_noise_is_repeatable_and_between_0_and_1():
    values = [main.noise(i, 3) for i in range(200)]
    assert values == [main.noise(i, 3) for i in range(200)]
    assert all(0 <= v <= 1 for v in values)


def test_canvas_ignores_writes_outside_the_screen():
    canvas = main.Canvas()
    canvas.put(-1, 0, "x")
    canvas.put(main.WIDTH, 0, "x")
    canvas.put(0, main.HEIGHT, "x")
    canvas.paint(-5, -5, (1, 2, 3))
    assert visible(main.to_text(canvas)).count("x") == 0


def test_once_prints_one_coloured_picture_in_time():
    result = subprocess.run(
        [sys.executable, str(HERE / "main.py"), "--once"],
        capture_output=True, text=True, timeout=20,
    )
    assert result.returncode == 0
    lines = result.stdout.rstrip("\n").split("\n")
    assert len(lines) <= 18
    assert all(len(visible(line)) <= 60 for line in lines)
    assert "\x1b[38;2;" in result.stdout


def test_ctrl_c_ends_the_animation_cleanly(monkeypatch, capsys):
    def interrupt(_seconds):
        raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", interrupt)
    assert main.main([]) == 0
    out = capsys.readouterr().out
    assert out.endswith(main.RESET + main.SHOW + main.ALT_OFF)
    assert out.startswith(main.ALT_ON + main.HIDE)


def test_animation_frames_are_written_until_interrupted(monkeypatch, capsys):
    calls = []

    def stop_after_three(_seconds):
        calls.append(1)
        if len(calls) == 3:
            raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", stop_after_three)
    main.main([])
    out = capsys.readouterr().out
    assert out.count(main.HOME) == 3
