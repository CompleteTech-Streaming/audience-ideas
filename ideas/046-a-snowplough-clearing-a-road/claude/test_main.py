import io
import re
import subprocess
import sys
from pathlib import Path

import pytest

import main

HERE = Path(__file__).resolve().parent
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def plain(line):
    return ANSI.sub("", line)


def test_plough_sprite_is_a_rectangle():
    assert len(main.PLOUGH) == main.PLOUGH_H
    assert all(len(row) == main.PLOUGH_W for row in main.PLOUGH)


def test_plough_clears_the_snow_under_it():
    scene = main.Scene()
    scene.snow = [4] * main.WIDTH
    scene.plough_x = 10
    scene._clear_under_plough()
    assert scene.snow[9] == 4
    assert all(scene.snow[x] == 0 for x in range(10, 10 + main.PLOUGH_W))
    assert scene.snow[10 + main.PLOUGH_W] == 4


def test_plough_clearing_is_clipped_at_the_screen_edges():
    scene = main.Scene()
    scene.plough_x = -5
    scene._clear_under_plough()
    scene.plough_x = main.WIDTH - 3
    scene._clear_under_plough()
    assert scene.snow[0] == 0 and scene.snow[-1] == 0


def test_a_falling_flake_adds_snow_where_it_lands():
    scene = main.Scene()
    scene.snow = [0] * main.WIDTH
    scene.flakes = [[5.0, main.ROAD_TOP - 1.0, 0.5, 0.0]]
    scene._fall_snow()
    assert scene.snow[5] == 1


def test_snow_depth_stays_within_limits_for_a_long_run():
    scene = main.Scene()
    for _ in range(600):
        scene.step()
        assert all(0 <= depth <= main.MAX_SNOW for depth in scene.snow)


def test_the_plough_wraps_back_to_the_start():
    scene = main.Scene()
    scene.plough_x = main.WIDTH + 1
    scene.frame = main.PLOUGH_EVERY - 1
    scene.step()
    assert scene.plough_x == -main.PLOUGH_W


def test_picture_is_60_by_18_and_has_colour():
    lines = main.picture()
    assert len(lines) == main.HEIGHT
    assert all(len(plain(line)) == main.WIDTH for line in lines)
    assert any("\x1b[38;2;" in line for line in lines)


def test_once_prints_one_picture_quickly():
    result = subprocess.run(
        [sys.executable, str(HERE / "main.py"), "--once"],
        capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 0
    lines = result.stdout.rstrip("\n").split("\n")
    assert len(lines) == main.HEIGHT
    assert all(len(plain(line)) <= main.WIDTH for line in lines)
    assert "\x1b[38;2;" in result.stdout


def test_animate_draws_a_few_frames_and_restores_the_cursor():
    out = io.StringIO()
    main.animate(out, frames=3, sleep=lambda seconds: None)
    text = out.getvalue()
    assert text.count(main.HOME) == 3
    assert text.endswith(main.SHOW_CURSOR + "\n")


def test_ctrl_c_still_restores_the_cursor():
    out = io.StringIO()

    def interrupt(seconds):
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        main.animate(out, frames=5, sleep=interrupt)
    assert out.getvalue().endswith(main.SHOW_CURSOR + "\n")
