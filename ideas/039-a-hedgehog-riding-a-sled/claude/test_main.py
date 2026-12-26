import io
import re
import subprocess
import sys

import pytest

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
HOG_COLOURS = {main.INK[key] for key in "pfkn"}


def test_sprite_rows_are_the_same_width():
    assert len({len(row) for row in main.SPRITE}) == 1
    assert set("".join(main.SPRITE)) <= set(main.INK) | {"."}


@pytest.mark.parametrize("tick", [0, 1, 7, 95, 1000, 10**7])
def test_every_frame_is_full_size(tick):
    pixels = main.scene(tick)
    assert len(pixels) == main.HEIGHT
    assert all(len(row) == main.WIDTH for row in pixels)
    lines = main.render(pixels)
    assert len(lines) == main.ROWS
    assert [len(ANSI.sub("", line)) for line in lines] == [main.WIDTH] * main.ROWS


@pytest.mark.parametrize("tick", range(0, 120, 7))
def test_hedgehog_stays_on_screen_and_on_the_sled(tick):
    pixels = main.scene(tick)
    hog_pixels = [
        pixels[y][x]
        for y in range(main.HEIGHT)
        for x in range(main.WIDTH)
        if pixels[y][x] in HOG_COLOURS
    ]
    assert len(hog_pixels) > 40
    # The sled runners sit just above the snow under the sled.
    runner_row = main.near_y(main.HOG_CX, tick) - 1
    assert 0 <= runner_row < main.HEIGHT
    assert main.INK["S"] in pixels[runner_row]


def test_stamp_skips_what_is_off_the_canvas():
    pixels = [[0] * main.WIDTH for _ in range(main.HEIGHT)]
    main.stamp(pixels, ("ww", "ww"), -1, main.HEIGHT - 1)
    assert sum(row.count(main.INK["w"]) for row in pixels) == 1


def test_the_slope_stays_inside_the_canvas():
    for tick in range(0, 400, 13):
        for x in range(main.WIDTH):
            assert 0 <= main.near_y(x, tick) < main.HEIGHT


def test_the_picture_moves():
    assert main.scene(0) != main.scene(1)


def test_animation_runs_bounded_frames_and_restores_the_terminal():
    out = io.StringIO()
    main.animate(out, sleep=lambda _: None, frames=3)
    text = out.getvalue()
    assert text.count("\x1b[H") == 3
    assert text.endswith("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")


def test_ctrl_c_restores_the_terminal():
    calls = []

    def interrupt(_):
        calls.append(1)
        if len(calls) == 2:
            raise KeyboardInterrupt

    out = io.StringIO()
    main.animate(out, sleep=interrupt)
    assert len(calls) == 2
    assert out.getvalue().endswith("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")


def test_once_prints_one_colour_picture_quickly():
    done = subprocess.run(
        [sys.executable, "-X", "utf8", main.__file__, "--once"],
        capture_output=True, encoding="utf-8", timeout=2,
    )
    assert done.returncode == 0 and not done.stderr
    lines = done.stdout.splitlines()
    assert len(lines) == main.ROWS
    assert all(len(ANSI.sub("", line)) == main.WIDTH for line in lines)
    assert "\x1b[38;5;" in done.stdout and "\x1b[48;5;" in done.stdout
