import importlib.util
from pathlib import Path
import re
import subprocess
import sys

PATH = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('winter_teapot', PATH)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
ANSI = re.compile(r'\x1b\[[0-9;]*m')


def test_frames_fit_and_change():
    frames = [module.frame(tick) for tick in range(6)]
    assert len(set(frames)) > 1
    for frame in frames:
        lines = ANSI.sub('', frame).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert '❄' in frame and '~' in frame


def test_once_finishes_with_colored_picture():
    result = subprocess.run([sys.executable, str(PATH), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[38;5;' in result.stdout
    assert 'A LITTLE WINTER MAGIC' in result.stdout
    assert len(ANSI.sub('', result.stdout).splitlines()) == 18
    assert not result.stderr
