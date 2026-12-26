import os
import re
import signal
import subprocess
import sys
import time

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def test_frames_fit_and_car_moves():
    frames = [main.render_frame(p) for p in (0, 0.5, 1, -1, 2)]
    for frame in frames:
        lines = ANSI.sub('', frame).splitlines()
        assert len(lines) == 18
        assert all(len(line) == 60 for line in lines)
        assert sum(line.count('●') for line in lines) == 1
        assert '╭─────╮' in frame
    assert frames[0] == frames[3]
    assert frames[2] == frames[4]
    assert frames[0] != frames[2]


def test_once():
    result = subprocess.run([sys.executable, main.__file__, '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[38;5;' in result.stdout
    assert len(ANSI.sub('', result.stdout).splitlines()) == 18
    assert not result.stderr


def test_ctrl_c_restores_cursor():
    process = subprocess.Popen([sys.executable, main.__file__], stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE)
    try:
        time.sleep(0.3)
        process.send_signal(signal.SIGINT)
        stdout, stderr = process.communicate(timeout=2)
        assert process.returncode == 0
        assert b'\x1b[?25h' in stdout
        assert b'Traceback' not in stderr
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()
