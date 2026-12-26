import importlib.util
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

spec = importlib.util.spec_from_file_location('parade', Path(__file__).with_name('main.py'))
parade = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parade)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def test_frames_fit_and_move():
    frames = [parade.frame(tick) for tick in range(30)]
    assert len(set(frames)) > 2
    for picture in frames:
        lines = ANSI.sub('', picture).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
    assert ANSI.sub('', frames[0]).count('│•ᴗ•│') == 4


def test_once_finishes_with_color():
    result = subprocess.run([sys.executable, parade.__file__, '--once'], capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[93m' in result.stdout
    assert 'THE NUTCRACKER PARADE' in result.stdout
    assert len(ANSI.sub('', result.stdout).splitlines()) == 18


def test_interrupt_restores_cursor():
    proc = subprocess.Popen([sys.executable, parade.__file__], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    time.sleep(0.3)
    proc.send_signal(signal.SIGINT)
    out, err = proc.communicate(timeout=2)
    assert proc.returncode == 0, err
    assert b'\x1b[?25h' in out
    assert b'Traceback' not in err
