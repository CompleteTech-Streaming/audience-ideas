import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def plain(text):
    return ANSI.sub('', text)


def test_frames_fit_and_reveal_message():
    for tick in range(3):
        for count in (0, 1, len(main.MESSAGE), 100, -1):
            picture = main.frame(tick, count)
            lines = plain(picture).splitlines()
            assert len(lines) <= 18
            assert all(len(line) <= 60 for line in lines)
            assert '\x1b[' in picture
    assert main.MESSAGE in plain(main.frame(0, len(main.MESSAGE)))
    assert main.MESSAGE not in plain(main.frame(0, 1))
    assert plain(main.frame(0, -1)) == plain(main.frame(0, 0))
    assert plain(main.frame(0, 100)) == plain(main.frame(0, len(main.MESSAGE)))
    assert plain(main.frame(0, 0)) != plain(main.frame(1, 0))


def test_once_finishes_with_color_and_complete_message():
    result = subprocess.run(
        [sys.executable, str(Path(main.__file__)), '--once'],
        capture_output=True, text=True, timeout=2, check=True,
    )
    assert not result.stderr
    assert '\x1b[' in result.stdout
    assert main.MESSAGE in plain(result.stdout)
    lines = plain(result.stdout).splitlines()
    assert len(lines) <= 18
    assert all(len(line) <= 60 for line in lines)
