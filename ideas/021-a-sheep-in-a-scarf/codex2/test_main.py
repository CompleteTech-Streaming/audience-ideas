import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import main

SCRIPT = Path(main.__file__)
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def plain(text):
    return ANSI.sub('', text)


def test_frames_fit_and_count_changes():
    for tick in (0, 1, 5, 997, 1001):
        picture = main.frame(tick)
        lines = plain(picture).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert 'snowflakes:' in lines[6]
        assert 'sheepy wool' in picture
        assert '\x1b[38;5;' in picture
    assert main.frame(0) != main.frame(1)


def test_once_is_a_finished_coloured_picture():
    result = subprocess.run([sys.executable, str(SCRIPT), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert result.stderr == ''
    assert result.stdout == main.frame() + '\n'
    assert len(plain(result.stdout).splitlines()) == 18


def test_interrupt_restores_cursor():
    process = subprocess.Popen([sys.executable, str(SCRIPT)], stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE)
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
            process.communicate()
