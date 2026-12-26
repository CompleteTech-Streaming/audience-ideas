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
    assert main.frame(2) == frames[0]
    for frame in frames:
        assert "\x1b[38;5;" in frame
        lines = ANSI.sub("", frame).splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert "TOY PARADE" in lines[0]


def test_once_exits_with_picture():
    result = subprocess.run([sys.executable, str(SCRIPT), "--once"], capture_output=True, text=True, timeout=2, check=True)
    assert result.stdout == main.frame() + "\n"
    assert not result.stderr


def test_interrupt_restores_cursor():
    proc = subprocess.Popen([sys.executable, str(SCRIPT)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        time.sleep(0.2)
        proc.send_signal(signal.SIGINT)
        out, err = proc.communicate(timeout=2)
        assert proc.returncode == 0
        assert "\x1b[?25h" in out
        assert not err
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.communicate()
