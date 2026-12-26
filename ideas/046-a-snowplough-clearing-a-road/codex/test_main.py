import re
import subprocess
import sys
from pathlib import Path

from main import HEIGHT, WIDTH, Scene

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')
SCRIPT = Path(__file__).with_name('main.py')


def test_once_is_coloured_and_fits():
    result = subprocess.run([sys.executable, str(SCRIPT), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    lines = ANSI.sub('', result.stdout).splitlines()
    assert len(lines) == HEIGHT
    assert all(len(line) <= WIDTH for line in lines)
    assert 'SNOW DUTY' in lines[0]
    assert 'O      O' in lines[14]


def test_falling_snow_accumulates_and_plough_clears():
    scene = Scene(seed=1)
    scene.plough = 20
    scene.flakes = [(50, 13), (5, 13)]
    scene.snow = [0] * WIDTH
    scene.snow[15] = 3
    scene.step()
    assert scene.plough == 21
    assert scene.snow[15] == 0
    assert scene.snow[50] == 1
    assert scene.snow[5] == 1
    assert len(scene.flakes) == 4


def test_plough_wraps_and_render_stays_in_bounds():
    scene = Scene(seed=2)
    scene.plough = WIDTH + 15
    scene.step()
    assert scene.plough == 0
    for _ in range(100):
        scene.step()
        lines = ANSI.sub('', scene.render()).splitlines()
        assert len(lines) == HEIGHT
        assert all(len(line) <= WIDTH for line in lines)
        assert all(0 <= x < WIDTH and 2 <= y < 14 for x, y in scene.flakes)
        assert all(0 <= depth <= 3 for depth in scene.snow)
