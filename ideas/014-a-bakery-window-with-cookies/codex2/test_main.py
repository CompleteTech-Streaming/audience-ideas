import os
import re
import signal
import subprocess
import sys
import time

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_keep_window_aligned():
    for frame in range(4):
        lines = [ANSI.sub("", line) for line in main.picture(frame).splitlines()]
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert all(line[7] == "|" and line[50] == "|" for line in lines[1:12])
    assert main.picture(0) != main.picture(1)
    assert main.picture(0) == main.picture(2)


def test_once_prints_color_and_finishes():
    result = subprocess.run([sys.executable, main.__file__, "--once"], capture_output=True, text=True, timeout=2, check=True)
    assert "\x1b[" in result.stdout
    assert "THE COOKIE WINDOW" in result.stdout
    assert result.stderr == ""
    assert result.stdout == main.picture() + "\n"


def test_interrupt_restores_cursor():
    process = subprocess.Popen([sys.executable, main.__file__], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        time.sleep(0.2)
        process.send_signal(signal.SIGINT)
        stdout, stderr = process.communicate(timeout=2)
        assert process.returncode == 0
        assert b"\x1b[?25h" in stdout
        assert b"Traceback" not in stderr
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
