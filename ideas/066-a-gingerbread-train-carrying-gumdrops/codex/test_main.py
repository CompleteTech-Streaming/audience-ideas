import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r'\x1b\[[0-9;]*m')
SCRIPT = Path(__file__).with_name('main.py')


def plain(picture):
    return ANSI.sub('', picture)


def test_frames_fit_and_contain_train():
    for tick in range(50):
        picture = main.frame(tick)
        lines = plain(picture).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert 'THE GUMDROP EXPRESS' in lines[1]
        assert '/__\\' in lines[9]
        assert '(O)' in lines[13]
        assert '\x1b[' in picture


def test_animation_changes():
    assert main.frame(0) != main.frame(5)


def test_once_exits_with_one_colored_picture():
    result = subprocess.run([sys.executable, str(SCRIPT), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert result.stderr == ''
    assert result.stdout == main.frame() + '\n'
