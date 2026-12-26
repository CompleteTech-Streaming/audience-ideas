import importlib.util
import re
import subprocess
import sys
from pathlib import Path

MAIN = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('scene', MAIN)
scene = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scene)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def plain(text):
    return ANSI.sub('', text)


def test_frames_fit_and_animate():
    frames = [scene.frame(tick) for tick in range(14)]
    for image in frames:
        lines = plain(image).splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert '( -.- )' in image
        assert '╔' in image and '╚' in image
    assert len(set(frames)) > 1
    assert frames[0] == scene.frame(0)


def test_once_prints_colour_and_exits():
    result = subprocess.run([sys.executable, str(MAIN), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert result.stderr == ''
    assert '\x1b[' in result.stdout
    assert result.stdout == scene.frame(0) + '\n'
