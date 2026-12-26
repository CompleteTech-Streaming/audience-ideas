import os
import re
import signal
import subprocess
import sys
import time

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')
SCRIPT = os.path.join(os.path.dirname(__file__), 'main.py')


def test_frames_fit_and_move():
    frames = [main.frame(tick) for tick in range(12)]
    assert len(set(frames)) > 1
    for frame in frames:
        lines = ANSI.sub('', frame).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert 'BELL STALL' in lines[1]
        assert frame.count('(__)') == 3


def test_once_is_coloured_and_finishes():
    result = subprocess.run([sys.executable, SCRIPT, '--once'], capture_output=True,
                            text=True, timeout=2, check=True)
    assert '\x1b[' in result.stdout
    assert len(ANSI.sub('', result.stdout).splitlines()) == 18
    assert not result.stderr


def test_interrupt_restores_cursor():
    process = subprocess.Popen([sys.executable, SCRIPT], stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE)
    try:
        time.sleep(0.15)
        process.send_signal(signal.SIGINT)
        stdout, stderr = process.communicate(timeout=2)
        assert process.returncode == 0
        assert b'\x1b[?25h' in stdout
        assert not stderr
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
