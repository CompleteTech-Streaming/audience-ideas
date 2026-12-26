import os
import re
import signal
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

import main

SCRIPT = Path(main.__file__)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def test_frames_fit_and_change():
    frames = [main.picture(i) for i in range(2)]
    assert frames[0] != frames[1]
    for frame in frames:
        lines = ANSI.sub('', frame).splitlines()
        assert len(lines) <= 18
        assert all(sum(2 if unicodedata.east_asian_width(c) in 'WF' else 1
                       for c in line) <= 60 for line in lines)
        assert all(name in frame for name in ('violin', 'viola', 'cello'))
        assert frame.count(main.RESET) == len(lines)


def test_once_prints_color_and_exits():
    result = subprocess.run([sys.executable, str(SCRIPT), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert 'THE WINTER QUARTET' in result.stdout
    assert not result.stderr


def test_interrupt_restores_cursor():
    process = subprocess.Popen([sys.executable, '-u', str(SCRIPT)],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        time.sleep(0.2)
        process.send_signal(signal.SIGINT)
        out, err = process.communicate(timeout=2)
        assert process.returncode == 0
        assert b'\x1b[?25h' in out
        assert not err
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
