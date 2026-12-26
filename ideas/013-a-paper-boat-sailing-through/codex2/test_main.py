import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def plain(picture):
    return ANSI.sub('', picture)


def test_frames_fit_and_have_boat():
    for frame in (0, 1, 10, 100, 10000):
        lines = plain(main.render(frame)).splitlines()
        assert len(lines) == 18
        assert all(len(line) == 60 for line in lines)
        assert any('╲____________╱' in line for line in lines)
        assert all(line[0] in '╭│╰' and line[-1] in '╮│╯' for line in lines)


def test_animation_changes():
    assert main.render(0) != main.render(12)


def test_once_runs_and_prints_color():
    result = subprocess.run([sys.executable, str(Path(main.__file__)), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[38;5;' in result.stdout
    assert len(plain(result.stdout).splitlines()) == 18
    assert result.stderr == ''
