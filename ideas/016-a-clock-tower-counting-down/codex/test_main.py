import datetime as dt
import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def test_countdown_at_midnight_and_end_of_day():
    assert main.time_left(dt.datetime(2025, 12, 31, 0, 0)) == 86400
    assert main.time_left(dt.datetime(2025, 12, 31, 23, 59, 59, 500000)) == 1
    assert main.countdown(3661) == '01:01:01'


def test_picture_fits_and_shows_time():
    picture = main.picture(dt.datetime(2025, 12, 31, 23, 59, 58), 3)
    lines = ANSI.sub('', picture).splitlines()
    assert len(lines) == 18
    assert all(len(line) <= 60 for line in lines)
    assert '00:00:02 until midnight' in picture
    assert '23:59' in picture
    assert main.picture(dt.datetime(2025, 12, 31, 23, 59, 58), 3) == picture
    assert main.picture(dt.datetime(2025, 12, 31, 23, 59, 58), 5) != picture


def test_once_exits_with_coloured_picture():
    result = subprocess.run([sys.executable, str(Path(main.__file__)), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[38;5;' in result.stdout
    lines = ANSI.sub('', result.stdout).splitlines()
    assert len(lines) == 18
    assert all(len(line) <= 60 for line in lines)
    assert 'until midnight' in result.stdout
    assert not result.stderr
