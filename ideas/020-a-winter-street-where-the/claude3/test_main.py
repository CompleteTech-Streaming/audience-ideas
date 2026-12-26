import importlib.util
import io
import re
import subprocess
import sys
from pathlib import Path

import pytest


spec = importlib.util.spec_from_file_location(
    "lamp_street", Path(__file__).with_name("main.py"))
street = importlib.util.module_from_spec(spec)
spec.loader.exec_module(street)

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
OFF = [0.0] * len(street.LAMPS)
ON = [1.0] * len(street.LAMPS)


def test_street_starts_dark_and_ends_lit():
    assert street.levels_at(0) == OFF
    assert street.levels_at(street.CYCLE - street.HOLD / 2) == ON


def test_lamps_switch_on_left_to_right():
    for i in range(len(street.LAMPS)):
        levels = street.levels_at(street.FIRST + i * street.STEP + 0.6)
        assert levels[:i + 1] == ON[:i + 1]
        assert levels[i + 1:] == OFF[i + 1:]


def test_levels_stay_in_range_and_repeat():
    for n in range(400):
        t = n * 0.07
        assert all(0 <= v <= 1 for v in street.levels_at(t))
    assert street.levels_at(1.5) == pytest.approx(
        street.levels_at(1.5 + street.CYCLE))


@pytest.mark.parametrize("t", [0, 0.3, 5.5, 13.9, 1000.0])
def test_picture_size_and_colours(t):
    grid = street.scene(street.levels_at(t), t)
    assert len(grid) == street.HEIGHT
    for row in grid:
        assert len(row) == street.WIDTH
        for char, colour, back in row:
            assert len(char) == 1
            assert all(0 <= v <= 255 for v in colour + back)


def test_lamp_light_brightens_the_snow():
    dark, bright = street.scene(OFF), street.scene(ON)
    x = street.LAMPS[2] + 3
    assert sum(bright[15][x][2]) > sum(dark[15][x][2])


def test_ctrl_c_restores_the_terminal(monkeypatch):
    def stop(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(street.time, "sleep", stop)
    out = io.StringIO()
    street.animate(out)
    assert out.getvalue().endswith("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")


def test_once_prints_one_picture():
    run = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("main.py")), "--once"],
        capture_output=True, text=True, encoding="utf-8", timeout=2)
    assert run.returncode == 0
    lines = run.stdout.rstrip("\n").split("\n")
    assert len(lines) == street.HEIGHT
    assert all(len(ANSI.sub("", line)) == street.WIDTH for line in lines)
    assert "\x1b[38;2;" in run.stdout
