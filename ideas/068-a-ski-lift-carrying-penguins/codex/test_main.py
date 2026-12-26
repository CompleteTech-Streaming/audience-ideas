import importlib.util
from pathlib import Path
import re
import subprocess
import sys

PATH = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('lift', PATH)
lift = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lift)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def plain(text):
    return ANSI.sub('', text)


def test_frames_fit_and_chairs_loop():
    for tick in range(96):
        picture = lift.frame(tick)
        lines = plain(picture).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert picture.count('└───┘') == 3
        assert picture.count('(•') == 3
    assert lift.frame(0) == lift.frame(48)
    assert lift.frame(0) != lift.frame(1)


def test_once_command():
    result = subprocess.run([sys.executable, str(PATH), '--once'], capture_output=True,
                            text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert 'P E N G U I N' in result.stdout
    assert len(plain(result.stdout).splitlines()) == 18
    assert result.stderr == ''
