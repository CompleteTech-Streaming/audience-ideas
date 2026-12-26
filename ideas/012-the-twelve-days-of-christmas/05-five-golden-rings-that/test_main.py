import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import main

SCRIPT = Path(__file__).with_name('main.py')
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def plain(value):
    return ANSI.sub('', value)


def test_frames_fit_and_show_five_rings():
    for tick in range(80):
        picture = plain(main.frame(tick))
        lines = picture.splitlines()
        assert len(lines) <= 18
        assert max(map(len, lines)) <= 60
        assert picture.count('╭') + picture.count('✦') >= 5
        assert picture.count('╰') == 5
    assert main.frame(0) != main.frame(5)


def test_once_is_coloured_and_finishes():
    result = subprocess.run([sys.executable, str(SCRIPT), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert 'F I V E' in plain(result.stdout)
    assert result.stderr == ''


def test_interrupt_restores_cursor():
    process = subprocess.Popen([sys.executable, str(SCRIPT)], stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, text=True)
    time.sleep(0.25)
    process.send_signal(signal.SIGINT)
    out, err = process.communicate(timeout=2)
    assert process.returncode == 0
    assert '\x1b[?25h' in out
    assert 'Traceback' not in err
