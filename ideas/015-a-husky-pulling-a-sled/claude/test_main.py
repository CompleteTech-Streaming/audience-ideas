import io
import re
import subprocess
import sys

import pytest

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_sprites_fit_the_canvas():
    for legs in main.LEGS:
        rows = main.HUSKY + legs
        assert len({len(row) for row in rows}) == 1
    for row in main.HUSKY + main.SLED + sum(main.LEGS, ()):
        assert set(row) <= set(main.INK) | {"."}


@pytest.mark.parametrize("tick", [0, 1, 7, 95, 1000, 10**7])
def test_every_frame_is_full_size(tick):
    pixels = main.scene(tick)
    assert len(pixels) == main.HEIGHT
    assert all(len(row) == main.WIDTH for row in pixels)
    lines = main.render(pixels)
    assert [len(ANSI.sub("", line)) for line in lines] == [60] * 18


def test_stamp_skips_what_is_off_the_canvas():
    pixels = [[0] * main.WIDTH for _ in range(main.HEIGHT)]
    main.stamp(pixels, ("ww", "ww"), -1, main.HEIGHT - 1)
    assert sum(row.count(255) for row in pixels) == 1


@pytest.mark.parametrize("width,rows", [(20, 5), (0, 0), (200, 90), (-3, -3)])
def test_render_crops_to_the_terminal(width, rows):
    lines = main.render(main.scene(), width, rows)
    assert len(lines) == max(0, min(rows, 18))
    for line in lines:
        assert len(ANSI.sub("", line)) == max(0, min(width, 60))


def test_the_picture_moves():
    assert main.scene(0) != main.scene(2)


def test_ctrl_c_restores_the_terminal():
    def interrupt(_):
        raise KeyboardInterrupt

    out = io.StringIO()
    main.animate(out, interrupt)
    assert out.getvalue().endswith("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")


def test_once_prints_one_colour_picture_quickly():
    done = subprocess.run(
        [sys.executable, "-X", "utf8", main.__file__, "--once"],
        capture_output=True, encoding="utf-8", timeout=2,
    )
    assert done.returncode == 0 and not done.stderr
    lines = done.stdout.splitlines()
    assert len(lines) == 18
    assert all(len(ANSI.sub("", line)) == 60 for line in lines)
    assert "\x1b[38;5;" in done.stdout
