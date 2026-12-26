import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r'\x1b\[[0-9;]*m')


def test_frames_fit_and_have_skier():
    for step in range(50):
        picture = main.frame(step)
        lines = [ANSI.sub('', line) for line in picture.splitlines()]
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert '(•>' in picture
        assert '╲══════╲' in picture
        assert '\x1b[' in picture
    assert main.frame(0) != main.frame(1)


def test_once_finishes_with_a_coloured_picture():
    result = subprocess.run([sys.executable, str(Path(main.__file__)), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    lines = [ANSI.sub('', line) for line in result.stdout.splitlines()]
    assert len(lines) == 18
    assert all(len(line) <= 60 for line in lines)
    assert '\x1b[' in result.stdout
    assert '(•>' in result.stdout
