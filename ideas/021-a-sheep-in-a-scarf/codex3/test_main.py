import contextlib
import io
import re
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def plain(text):
    return ANSI.sub('', text)


def test_frames_fit_and_counter_advances():
    for tick in list(range(30)) + [10**12]:
        lines = plain(main.frame(tick)).split('\n')
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
    assert '0 flakes' in plain(main.frame(0))
    assert '10 flakes' in plain(main.frame(10))
    assert main.frame(-1) == main.frame(0)


def test_once_is_coloured_and_finishes():
    result = subprocess.run([sys.executable, str(Path(main.__file__)), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert 'count the snowflakes' in plain(result.stdout)
    assert all(len(line) <= 60 for line in plain(result.stdout).splitlines())
    assert len(result.stdout.splitlines()) <= 18
    assert result.stderr == ''


def test_interrupt_restores_cursor():
    output = io.StringIO()
    with contextlib.redirect_stdout(output), patch.object(main.time, 'sleep', side_effect=KeyboardInterrupt):
        main.main([])
    assert '\033[?25l' in output.getvalue()
    assert '\033[?25h' in output.getvalue()
