import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import main

SCRIPT = Path(__file__).with_name("main.py")
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_have_twelve_synchronized_drummers():
    for beat in range(4):
        picture = ANSI.sub("", main.frame(beat))
        lines = picture.splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert picture.count("[<>]") == 12
        assert picture.count("(oo)") == 12
    assert main.frame(0) == main.frame(2)
    assert main.frame(0) != main.frame(1)


def test_once_prints_colour_and_exits():
    result = subprocess.run([sys.executable, str(SCRIPT), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert "\x1b[" in result.stdout
    assert ANSI.sub("", result.stdout).count("[<>]") == 12
    assert not result.stderr


def test_interrupt_restores_cursor():
    process = subprocess.Popen([sys.executable, str(SCRIPT)], stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE)
    try:
        time.sleep(0.2)
        process.send_signal(signal.SIGINT)
        out, err = process.communicate(timeout=2)
        assert process.returncode == 0
        assert b"\x1b[?25h" in out
        assert not err
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()
