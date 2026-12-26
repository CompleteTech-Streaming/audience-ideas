import io
import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import main  # noqa: E402

ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def test_mix_clamps():
    assert main.mix((0, 0, 0), (100, 200, 50), -1) == (0, 0, 0)
    assert main.mix((0, 0, 0), (100, 200, 50), 2) == (100, 200, 50)


def test_lantern_stays_in_the_sky():
    half = max(main.SHAPE)
    for step in range(5000):
        x, top = main.lantern_position(step * 0.1)
        assert half <= x < main.WIDTH - half
        assert top - 1 >= 0 and top + len(main.SHAPE) < main.HORIZON


@pytest.mark.parametrize("t", [0, 1.2, 7.7, 100.3])
def test_picture_size_and_colours(t):
    pixels = main.picture(t)
    assert len(pixels) == main.HEIGHT
    assert all(len(row) == main.WIDTH for row in pixels)
    assert all(0 <= c <= 255 for row in pixels for p in row for c in p)


def test_lake_reflects_the_lantern():
    x, _ = main.lantern_position(1.2)
    lake = main.picture(1.2)[main.HORIZON:]
    warmest = max(red - blue for row in lake for red, _, blue in row[x - 7:x + 8])
    assert warmest > 60


def test_scene_moves():
    assert main.picture(0) != main.picture(1)


@pytest.mark.parametrize("stop", [False, True])
def test_animation_tidies_up(stop):
    def sleep(_):
        if stop:
            raise KeyboardInterrupt

    out = io.StringIO()
    main.animate(out, sleep=sleep, frames=2)
    assert out.getvalue().endswith("\x1b[0m\x1b[?25h\x1b[?1049l")


def test_once_prints_one_picture():
    script = Path(__file__).with_name("main.py")
    done = subprocess.run([sys.executable, str(script), "--once"],
                          capture_output=True, encoding="utf-8", timeout=2)
    assert done.returncode == 0
    assert "\x1b[38;2;" in done.stdout
    lines = ANSI.sub("", done.stdout).splitlines()
    assert len(lines) == 18
    assert all(len(line) == 60 for line in lines)
