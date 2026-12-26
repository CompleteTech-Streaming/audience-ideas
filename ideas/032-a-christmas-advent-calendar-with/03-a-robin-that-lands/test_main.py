import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r'\x1b\[[0-9;]*m')


def plain(frame):
    return ANSI.sub('', frame)


def test_frames_fit_and_landing_is_visible():
    for frame in range(30):
        image = main.picture(frame, landed=frame >= 13)
        lines = plain(image).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert '\x1b[' in image
    finished = plain(main.picture())
    assert '♥♥' in finished
    assert 'a quiet place to rest' in finished
    assert plain(main.picture(0, landed=False)) != finished


def test_once_command():
    result = subprocess.run(
        [sys.executable, str(Path(main.__file__)), '--once'],
        capture_output=True, text=True, timeout=2, check=True,
    )
    assert result.stdout == main.picture() + '\n'
    assert not result.stderr
