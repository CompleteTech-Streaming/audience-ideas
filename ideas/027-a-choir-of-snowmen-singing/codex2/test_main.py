import contextlib
import io
import re
import subprocess
import sys
from pathlib import Path
from unittest import mock

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def test_frames_fit_and_animate():
    frames = [main.frame(i) for i in range(4)]
    assert frames[0] != frames[1]
    for picture in frames:
        lines = ANSI.sub('', picture).split('\n')
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert 'THE SNOWFALL CHOIR' in picture
        assert '\x1b[93m' in picture


def test_once_is_a_finished_coloured_picture():
    result = subprocess.run([sys.executable, str(Path(main.__file__)), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert result.stdout == main.frame() + '\n'
    assert result.stderr == ''


def test_interrupt_restores_cursor():
    output = io.StringIO()
    with mock.patch.object(sys, 'argv', ['main.py']), \
         mock.patch.object(main.time, 'sleep', side_effect=KeyboardInterrupt), \
         contextlib.redirect_stdout(output):
        main.main()
    assert '\x1b[?25l' in output.getvalue()
    assert output.getvalue().endswith('\x1b[0m\x1b[?25h\n')
