import importlib.util
import re
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).with_name('main.py')
spec = importlib.util.spec_from_file_location('sled', SCRIPT)
sled = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sled)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def test_frames_fit_and_move():
    frames = [sled.frame(tick) for tick in (0, 1, 71, 72)]
    for picture in frames:
        lines = ANSI.sub('', picture).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert '•ᴥ•' in picture
    assert frames[0] != frames[1]
    assert frames[0] == frames[3]


def test_once_prints_color_picture_promptly():
    result = subprocess.run([sys.executable, str(SCRIPT), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert len(ANSI.sub('', result.stdout).splitlines()) == 18
    assert result.stderr == ''
