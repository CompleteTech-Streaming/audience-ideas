import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')
SCRIPT = Path(__file__).with_name('main.py')


def test_frames_fit_and_car_moves():
    pictures = []
    for step in range(34):
        picture = ANSI.sub('', main.frame(step))
        lines = picture.splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert '╭─────╮' in picture
        assert '╰─────╯' in picture
        pictures.append(picture)
    assert len(set(pictures)) == 34
    assert main.frame(0) == main.frame(34)


def test_once_runs_in_colour():
    result = subprocess.run([sys.executable, str(SCRIPT), '--once'], capture_output=True,
                            text=True, timeout=2, check=True)
    assert '\x1b[38;5;' in result.stdout
    lines = ANSI.sub('', result.stdout).splitlines()
    assert len(lines) == 18
    assert all(len(line) <= 60 for line in lines)
    assert 'D U S K   E X P R E S S' in result.stdout


def test_interrupt_restores_cursor():
    process = subprocess.Popen([sys.executable, str(SCRIPT)], stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE)
    try:
        time.sleep(0.35)
        process.send_signal(signal.SIGINT)
        out, err = process.communicate(timeout=2)
        assert process.returncode == 0
        assert b'\x1b[?25h' in out
        assert not err
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()
