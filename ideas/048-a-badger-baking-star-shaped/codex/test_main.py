import re
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import main

ANSI = re.compile(r"\x1b\[[0-9;]*m")
SCRIPT = Path(__file__).with_name("main.py")


def test_frames_fit_and_animate():
    frames = [main.picture(i) for i in range(4)]
    assert len(set(frames)) > 1
    for frame in frames:
        rows = ANSI.sub("", frame).splitlines()
        assert len(rows) == 18
        assert all(len(row) <= 60 for row in rows)
        assert "★" in frame


def test_once_is_coloured_and_finishes():
    result = subprocess.run([sys.executable, str(SCRIPT), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert result.stdout == main.picture() + "\n"
    assert "\x1b[" in result.stdout
    assert not result.stderr


def test_interrupt_restores_cursor():
    class Terminal:
        def __init__(self):
            self.output = ""
        def isatty(self):
            return True
        def write(self, text):
            self.output += text
        def flush(self):
            pass

    terminal = Terminal()
    with patch.object(main.sys, "stdout", terminal), patch.object(main.time, "sleep", side_effect=KeyboardInterrupt):
        main.main([])
    assert "\x1b[?25l" in terminal.output
    assert terminal.output.endswith(main.RESET + "\x1b[?25h\n")
