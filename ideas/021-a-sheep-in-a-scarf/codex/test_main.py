import re
import signal
import subprocess
import sys
from pathlib import Path

import main

SCRIPT = Path(__file__).with_name("main.py")
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_count_changes():
    for count in (1, 2, 3, 1000):
        frame = main.picture(count)
        lines = ANSI.sub("", frame).splitlines()
        assert len(lines) <= 18
        assert max(map(len, lines)) <= 60
        assert f"Counting snowflakes: {count}" in lines[-2]
        assert "\x1b[" in frame
    assert main.picture(1) != main.picture(2)


def test_once_finishes_with_coloured_picture():
    result = subprocess.run([sys.executable, str(SCRIPT), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert result.stderr == ""
    assert "Counting snowflakes: 1" in ANSI.sub("", result.stdout)
    assert "\x1b[38;5;" in result.stdout
    assert len(result.stdout.splitlines()) <= 18


def test_interrupt_restores_cursor():
    process = subprocess.Popen([sys.executable, "-u", str(SCRIPT)],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        # Wait for the first frame before sending the interrupt.
        assert process.stdout.readline()
        process.send_signal(signal.SIGINT)
        output, error = process.communicate(timeout=2)
        assert process.returncode == 0
        assert "\x1b[?25h" in output
        assert error == ""
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()
