import contextlib
import io
import re
import subprocess
import sys
from pathlib import Path
from unittest import mock

import main

ANSI = re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]')


def test_frames_fit_and_sway():
    frames = [main.frame(t) for t in (0, 1, 2, 3, 4, 5)]
    assert len(set(frames)) > 1
    for frame in frames:
        lines = ANSI.sub('', frame).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert 'THE CANDY CANE FOREST' in lines[-1]
        assert '\x1b[38;5;' in frame


def test_once_exits_with_colored_picture():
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
    assert output.getvalue().endswith(main.RESET + '\x1b[?25h\n')
