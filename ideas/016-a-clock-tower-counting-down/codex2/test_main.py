import datetime as dt
import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def test_countdown_rolls_over_at_midnight():
    assert main.until_midnight(dt.datetime(2025, 12, 31, 23, 59, 59)).total_seconds() == 1
    assert main.until_midnight(dt.datetime(2026, 1, 1)).total_seconds() == 86400


def test_picture_size_and_clock():
    picture = main.render(dt.datetime(2025, 12, 24, 23, 59, 50), 4)
    lines = ANSI.sub('', picture).splitlines()
    assert len(lines) == 18
    assert all(len(line) <= 60 for line in lines)
    assert '23:59' in picture
    assert '00:00:10' in picture
    assert '\x1b[38;5;' in picture


def test_snow_changes_between_frames():
    now = dt.datetime(2025, 12, 24, 12)
    assert main.render(now, 0) != main.render(now, 6)


def test_once_exits_and_prints_a_picture():
    result = subprocess.run([sys.executable, str(Path(main.__file__)), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    lines = ANSI.sub('', result.stdout).splitlines()
    assert len(lines) == 18
    assert all(len(line) <= 60 for line in lines)
    assert 'MIDNIGHT IN' in result.stdout
    assert '\x1b[' in result.stdout
