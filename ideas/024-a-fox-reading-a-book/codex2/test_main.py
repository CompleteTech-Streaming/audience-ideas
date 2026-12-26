import re
import signal
import subprocess
import sys
from pathlib import Path

import main

SCRIPT = Path(main.__file__)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_change():
    frames = [main.picture(i) for i in range(4)]
    assert len(set(frames)) > 1
    for frame in frames:
        lines = ANSI.sub("", frame).splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert "╭──┬──╮" in frame


def test_once_finishes_with_color():
    result = subprocess.run([sys.executable, str(SCRIPT), "--once"], capture_output=True, text=True, timeout=2, check=True)
    assert "\x1b[38;5;" in result.stdout
    assert len(ANSI.sub("", result.stdout).splitlines()) <= 18
    assert result.stderr == ""


def test_interrupt_restores_cursor():
    process = subprocess.Popen([sys.executable, str(SCRIPT)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        # The first frame is flushed before the sleep, so it is safe to interrupt.
        assert process.stdout.read(6) == b"\x1b[?25l"
        process.send_signal(signal.SIGINT)
        stdout, stderr = process.communicate(timeout=2)
        assert process.returncode == 0
        assert b"\x1b[?25h" in stdout
        assert not stderr
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()
