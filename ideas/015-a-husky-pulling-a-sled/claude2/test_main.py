import io
import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def test_scene_is_the_right_size_with_valid_colours():
    for frame in (0, 1, 2, 3, 59, 5000):
        img = main.scene(frame)
        assert len(img) == main.HEIGHT
        assert all(len(row) == main.WIDTH for row in img)
        assert all(0 <= c <= 255 for row in img for pixel in row for c in pixel)


def test_sprites_use_known_colours_and_even_rows():
    for sprite in [main.HUSKY, main.SLED, *main.LEGS]:
        assert len({len(row) for row in sprite}) == 1
        assert set("".join(sprite)) <= set(main.COLOURS) | {"."}


def test_put_ignores_points_off_screen():
    img = [[None] * main.WIDTH for _ in range(main.HEIGHT)]
    for x, y in ((-1, 0), (0, -1), (main.WIDTH, 0), (0, main.HEIGHT)):
        main.put(img, x, y, (1, 2, 3))
    assert all(pixel is None for row in img for pixel in row)


def test_picture_moves():
    assert main.scene(0) != main.scene(1)


def test_once_prints_a_colour_picture():
    script = Path(__file__).with_name("main.py")
    done = subprocess.run([sys.executable, str(script), "--once"],
                          capture_output=True, text=True, timeout=2)
    assert done.returncode == 0
    assert "\x1b[38;2;" in done.stdout
    lines = done.stdout.rstrip("\n").split("\n")
    assert len(lines) == main.ROWS
    assert all(len(ANSI.sub("", line)) == main.WIDTH for line in lines)


def test_ctrl_c_restores_the_terminal():
    def stop(_):
        raise KeyboardInterrupt

    out = io.StringIO()
    main.animate(out, stop)
    assert out.getvalue().endswith("\x1b[0m\x1b[?25h\x1b[?1049l")
