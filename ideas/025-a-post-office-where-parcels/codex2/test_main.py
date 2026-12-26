import re
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')
SCRIPT = Path(__file__).with_name('main.py')


def plain(frame):
    return ANSI.sub('', frame)


def test_frames_fit_and_keep_border_at_wraparound():
    for tick in range(100):
        lines = plain(main.picture(tick)).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert all(lines[y][1] == '│' and lines[y][58] == '│' for y in range(2, 16))
        assert '╔' in lines[12] and '╝' in lines[14]


def test_belt_moves_and_repeats():
    assert plain(main.picture(0)) != plain(main.picture(1))
    assert plain(main.picture(0)) == plain(main.picture(294))


def test_once_command():
    result = subprocess.run([sys.executable, str(SCRIPT), '--once'], capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert 'THE PARCEL POST' in result.stdout
    assert len(plain(result.stdout).splitlines()) == 18
    assert not result.stderr


def test_interrupt_restores_cursor(capsys):
    with patch.object(sys, 'argv', ['main.py']), patch.object(main.time, 'sleep', side_effect=KeyboardInterrupt):
        main.main()
    assert '\x1b[?25h' in capsys.readouterr().out
