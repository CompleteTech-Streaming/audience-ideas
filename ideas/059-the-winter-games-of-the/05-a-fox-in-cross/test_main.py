import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_animate():
    frames = [main.frame(i) for i in range(2)]
    assert frames[0] != frames[1]
    for picture in frames:
        lines = ANSI.sub("", picture).splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert "cross-country" in picture
        assert "\x1b[" in picture


def test_once_exits_with_coloured_picture():
    result = subprocess.run(
        [sys.executable, str(Path(main.__file__)), "--once"],
        capture_output=True, text=True, timeout=2, check=True,
    )
    assert result.stdout.rstrip("\n") == main.frame(0)
    assert not result.stderr
