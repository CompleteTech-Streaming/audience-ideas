import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import main

SCRIPT = Path(main.__file__)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_animate():
    frames = [main.frame(i) for i in range(2)]
    assert frames[0] != frames[1]
    for picture in frames:
        lines = ANSI.sub("", picture).splitlines()
        assert len(lines) <= 18
        assert max(map(len, lines)) <= 60
        assert lines[3].count("( o  o )") == 4
        assert "violin" in picture and "cello" in picture
        assert "\x1b[" in picture


def test_once_finishes_with_one_colored_picture():
    result = subprocess.run([sys.executable, str(SCRIPT), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert result.stdout == main.frame() + "\n"
    assert not result.stderr


def test_interrupt_restores_cursor():
    process = subprocess.Popen([sys.executable, str(SCRIPT)], stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, text=True)
    try:
        time.sleep(0.2)
        process.send_signal(signal.SIGINT)
        stdout, stderr = process.communicate(timeout=2)
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
    assert process.returncode == 0
    assert "\x1b[?25h" in stdout
    assert not stderr
