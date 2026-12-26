import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def plain(text):
    return ANSI.sub("", text)


def test_every_frame_fits_and_story_loops():
    for step in range(8):
        picture = main.frame(step)
        lines = plain(picture).splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert "\x1b[" in picture
        assert main.frame(step + 8) == picture
    assert "puddle" in plain(main.frame(4))
    assert "roll some snow" in plain(main.frame(5))
    assert "friend is back" in plain(main.frame(7))


def test_canvas_clips_at_edges():
    canvas = main.Canvas()
    canvas.put(-2, 0, "abcd")
    canvas.put(main.WIDTH - 1, 0, "XY")
    canvas.put(0, -1, "invisible")
    line = plain(canvas.render()).splitlines()[0]
    assert line.startswith("cd")
    assert line.endswith("X")
    assert len(line) == main.WIDTH


def test_once_finishes_with_colored_picture():
    result = subprocess.run([sys.executable, str(Path(main.__file__)), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert "\x1b[" in result.stdout
    assert "friend is back" in plain(result.stdout)
    assert len(plain(result.stdout).splitlines()) <= 18
    assert not result.stderr
