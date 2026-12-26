import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r"\x1b\[[0-9;]*m")
SCRIPT = Path(__file__).with_name("main.py")


def plain(text):
    return ANSI.sub("", text)


def test_frames_fit_and_animate():
    first, second = (plain(main.picture(i)) for i in range(2))
    for frame in (first, second):
        lines = frame.splitlines()
        assert len(lines) <= 18
        assert max(map(len, lines)) <= 60
        assert "THE LONGEST SCARF" in frame
        assert lines[10].index("╮") == lines[11].rindex("│") == lines[12].index("╯")
    assert first != second
    assert main.picture(0) == main.picture(2)


def test_once_prints_coloured_picture_and_exits():
    result = subprocess.run([sys.executable, str(SCRIPT), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert result.stdout == main.picture(0) + "\n"
    assert "\x1b[" in result.stdout
    assert not result.stderr
