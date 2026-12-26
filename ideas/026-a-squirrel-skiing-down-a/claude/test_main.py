import io
import re
import subprocess
import sys
from pathlib import Path

import pytest

import importlib.util

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("squirrel_main", HERE / "main.py")
main = importlib.util.module_from_spec(spec)
spec.loader.exec_module(main)


def test_every_frame_is_the_right_size():
    for tick in range(main.CYCLE * 2):
        grid = main.render(tick)
        assert len(grid) == main.HEIGHT
        assert all(len(row) == main.WIDTH for row in grid)
        assert all(len(ch) == 1 for row in grid for ch, _ in row)


def test_squirrel_stays_in_the_picture_and_on_the_roof():
    for tick in range(main.CYCLE):
        x, y, phase = main.squirrel_position(tick)
        assert 0 <= x < main.WIDTH and 0 <= y < main.HEIGHT
        if phase == "ride":
            assert y == main.surface(x) - 1


def test_ride_only_goes_downhill_then_flies_and_lands():
    spots = [main.squirrel_position(t) for t in range(main.CYCLE)]
    ride = [(x, y) for x, y, phase in spots if phase == "ride"]
    assert ride == sorted(ride)
    assert [p for p in dict.fromkeys(s[2] for s in spots)] == ["ride", "fly", "rest"]


def test_put_clips_at_the_edges():
    grid = [[(" ", 0)] * main.WIDTH for _ in range(main.HEIGHT)]
    main.put(grid, -2, 0, "abcd", 1)
    main.put(grid, 0, main.HEIGHT, "x", 1)
    main.put(grid, main.WIDTH - 1, 1, "yz", 1)
    assert "".join(c for c, _ in grid[0]).rstrip() == "cd"
    assert grid[1][-1][0] == "y"


def test_ctrl_c_restores_the_terminal(monkeypatch):
    def stop(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", stop)
    out = io.StringIO()
    main.animate(out)
    assert out.getvalue().endswith("\x1b[0m\x1b[?25h\n")


@pytest.mark.parametrize("flag", ["--once"])
def test_once_prints_one_colour_picture(flag):
    done = subprocess.run([sys.executable, str(HERE / "main.py"), flag],
                          capture_output=True, encoding="utf-8", timeout=2)
    assert done.returncode == 0
    assert "\x1b[38;5;" in done.stdout
    lines = re.sub(r"\x1b\[[0-9;]*m", "", done.stdout).splitlines()
    assert len(lines) == 18
    assert max(map(len, lines)) <= 60
