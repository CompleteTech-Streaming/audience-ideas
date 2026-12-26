import re
import subprocess
import sys
from pathlib import Path

import pytest

import importlib.util

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("clock_tower_main", HERE / "main.py")
main = importlib.util.module_from_spec(spec)
spec.loader.exec_module(main)


def text(grid):
    return "\n".join("".join(ch for ch, _ in row) for row in grid)


@pytest.mark.parametrize("t, left", [
    (0, main.START), (0.5, main.START), (main.START - 0.01, 1), (main.START, 0),
    (main.START + main.PARTY - 0.01, 0), (main.START + main.PARTY, main.START),
])
def test_countdown_edges(t, left):
    assert main.seconds_left(t) == left


def test_every_frame_fits():
    for step in range((main.START + main.PARTY) * 10 * 3):
        grid = main.render(step / 10)
        assert len(grid) == main.HEIGHT
        assert all(len(row) == main.WIDTH for row in grid)
        assert all(len(ch) == 1 for row in grid for ch, _ in row)


def test_captions():
    assert "1 second to midnight" in text(main.render(main.START - 0.5))
    assert "MIDNIGHT!" in text(main.render(main.START + 1))


def test_red_light_reaches_the_top_and_stops_at_midnight():
    last = main.render(main.START - 0.5)
    assert any(colour == main.SWEEP and ch == "◆" for row in last for ch, colour in row)
    assert "◆" not in text(main.render(main.START))


def test_put_clips():
    grid = [[(" ", 0)] * main.WIDTH for _ in range(main.HEIGHT)]
    main.put(grid, -2, 0, "abcd", 1)
    main.put(grid, main.WIDTH - 1, 1, "xy", 1)
    main.put(grid, 0, main.HEIGHT, "no", 1)
    assert text(grid).split("\n")[0].rstrip() == "cd"
    assert text(grid).split("\n")[1] == " " * (main.WIDTH - 1) + "x"


def test_once_prints_one_colour_picture():
    done = subprocess.run([sys.executable, str(HERE / "main.py"), "--once"],
                          capture_output=True, text=True, timeout=2, check=True)
    assert "\033[38;5;" in done.stdout
    lines = re.sub(r"\033\[[0-9;]*m", "", done.stdout).splitlines()
    assert len(lines) == main.HEIGHT
    assert all(len(line) == main.WIDTH for line in lines)
    assert "seconds to midnight" in lines[-1]
