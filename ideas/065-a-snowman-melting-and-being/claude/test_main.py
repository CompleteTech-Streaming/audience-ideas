import io
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

import main

HERE = Path(__file__).resolve().parent
MAIN = HERE / "main.py"
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def visible(text):
    return ANSI.sub("", text)


def snow_cells(pose):
    text = visible(main.render(pose, 0))
    return sum(text.count(ch) for ch in "█▒")


def test_every_frame_fits_a_60_by_18_screen():
    for t, pose in enumerate(main.one_cycle()):
        lines = main.render(pose, t).split("\n")
        assert len(lines) == main.HEIGHT, f"frame {t} has {len(lines)} rows"
        for line in lines:
            assert len(visible(line)) == main.WIDTH, f"frame {t} is not 60 wide"


def test_every_caption_fits_on_one_line():
    for pose in main.one_cycle():
        assert len(pose.caption) <= main.WIDTH


def test_snowman_balls_stack_on_the_ground_and_leave_room_for_the_hat():
    balls = main.ball_positions(main.FULL)
    bottom_cy, bottom_ry = balls[0]
    assert bottom_cy + bottom_ry == pytest.approx(main.GROUND)
    for cy, ry in balls:
        assert cy - ry >= 0
    head_cy, head_ry = balls[2]
    assert head_cy - head_ry >= 1.5  # room for the hat above the head


def test_melting_makes_the_snowman_smaller():
    full = snow_cells(main.Pose(face=False, arms=False, flakes=False))
    half = snow_cells(main.Pose(scales=(0.5, 0.5, 0.5), face=False, arms=False, flakes=False))
    none = snow_cells(main.Pose(scales=main.NOTHING, face=False, arms=False, flakes=False))
    assert full > half > 0
    assert none == 0


def test_a_puddle_is_left_after_melting():
    text = visible(main.render(main.Pose(scales=main.NOTHING, puddle=1.0, flakes=False), 0))
    assert "~" in text
    assert "█" not in text


def test_hat_sits_above_the_head():
    lines = main.render(main.Pose(hat=0, flakes=False), 0).split("\n")
    assert main.HAT in lines[0]
    assert main.HAT in lines[1]
    assert main.HAT not in lines[2]


def test_kids_are_drawn_inside_the_screen_when_they_are_on_it():
    pose = main.Pose(kids=((18, False), (42, True)), flakes=False)
    lines = main.render(pose, 0).split("\n")
    assert "o" in visible(lines[14])
    assert "o" in visible(lines[13])  # the hopping kid


def test_canvas_ignores_points_outside_the_screen():
    canvas = main.Canvas()
    canvas.put(-1, 0, "x")
    canvas.put(main.WIDTH, 0, "x")
    canvas.put(0, main.HEIGHT, "x")
    assert "x" not in canvas.render()


def test_ctrl_c_ends_the_animation_cleanly(monkeypatch):
    def interrupt(_seconds):
        raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", interrupt)
    out = io.StringIO()
    assert main.main([], out) == 0
    text = out.getvalue()
    assert text.endswith(main.RESET + main.SHOW_CURSOR + "\n")


def test_once_prints_one_coloured_picture_quickly():
    start = time.monotonic()
    result = subprocess.run(
        [sys.executable, str(MAIN), "--once"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=10,
    )
    elapsed = time.monotonic() - start
    assert result.returncode == 0
    assert elapsed < 2
    lines = result.stdout.rstrip("\n").split("\n")
    assert 1 <= len(lines) <= main.HEIGHT
    assert "\x1b[" in result.stdout
    for line in lines:
        assert len(visible(line)) <= main.WIDTH
