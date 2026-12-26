import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def plain(text):
    return ANSI.sub('', text)


def test_frames_fit_terminal_and_show_thaw():
    for tick in (-1, 0, 32, 70, 100, 101, 10000):
        picture = main.frame(tick)
        lines = plain(picture).splitlines()
        assert len(lines) == 18
        for line in lines:
            assert sum(2 if unicodedata.east_asian_width(c) in 'WF' else 1 for c in line) <= 60
        assert '\x1b[38;5;' in picture
    assert 'sleeps' in plain(main.frame(0))
    assert 'melting' in plain(main.frame(40))
    assert 'flows again' in plain(main.frame(100))
    assert main.frame(100) != main.frame(101)


def test_once_prints_finished_picture():
    result = subprocess.run(
        [sys.executable, str(Path(main.__file__)), '--once'],
        capture_output=True, text=True, timeout=2, check=True,
    )
    assert 'flows again' in plain(result.stdout)
    assert '\x1b[38;5;' in result.stdout
    assert len(plain(result.stdout).splitlines()) == 18
    assert result.stderr == ''
