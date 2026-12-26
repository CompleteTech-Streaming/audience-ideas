import importlib.util
from pathlib import Path
import re
import subprocess
import sys

PATH = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('winter_scene', PATH)
scene = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scene)
ANSI = re.compile(r'\x1b\[[0-9;]*m')


def plain(text):
    return ANSI.sub('', text)


def test_frames_fit_and_animate():
    frames = [scene.frame(tick) for tick in range(12)]
    for picture in frames:
        lines = plain(picture).splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert 'o.o' in picture
        assert '\x1b[' in picture
    assert frames[0] != frames[4]


def test_once_command():
    result = subprocess.run([sys.executable, str(PATH), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert 'winter night' in plain(result.stdout)
    assert len(plain(result.stdout).splitlines()) <= 18
    assert '\x1b[' in result.stdout
    assert result.stderr == ''
