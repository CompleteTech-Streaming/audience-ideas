import importlib.util
from pathlib import Path
import re
import subprocess
import sys

PATH = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('rocket', PATH)
rocket = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rocket)
ANSI = re.compile(r'\x1b\[[0-9;]*m')


def test_frames_fit_and_change():
    frames = [rocket.frame(tick) for tick in range(36)]
    assert frames[0] != frames[1]
    for frame in frames:
        lines = ANSI.sub('', frame).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert 'MOON' in frame


def test_once_prints_color_and_exits():
    result = subprocess.run([sys.executable, str(PATH), '--once'], capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert 'WRAPPED WITH WONDER' in ANSI.sub('', result.stdout)
    assert len(ANSI.sub('', result.stdout).splitlines()) == 18
    assert result.stderr == ''


def test_clipping_rocket_does_not_overwrite_caption():
    for tick in range(18):
        assert 'WRAPPED WITH WONDER' in ANSI.sub('', rocket.frame(tick))
