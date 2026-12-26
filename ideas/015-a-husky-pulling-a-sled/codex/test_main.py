import os
import re
import signal
import subprocess
import sys
import time

import main


def test_frames_fit_and_forest_moves():
    for tick in range(30):
        lines = main.frame(tick, color=False).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert 'o.o' in lines[10]
    assert main.frame(0) != main.frame(1)
    assert main.frame(0) == main.frame(15)


def test_once_is_colored_and_finishes():
    result = subprocess.run([sys.executable, main.__file__, '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[38;5;' in result.stdout
    lines = re.sub(r'\x1b\[[0-9;]*m', '', result.stdout).splitlines()
    assert len(lines) == 18
    assert all(len(line) <= 60 for line in lines)
    assert 'o.o' in result.stdout
    assert not result.stderr


def test_interrupt_restores_cursor():
    process = subprocess.Popen([sys.executable, '-u', main.__file__],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    time.sleep(0.3)
    process.send_signal(signal.SIGINT)
    out, err = process.communicate(timeout=2)
    assert process.returncode == 0
    assert b'\x1b[?25h' in out
    assert not err
