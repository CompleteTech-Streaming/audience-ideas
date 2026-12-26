import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r"\x1b\[[0-9;]*m")


def plain(frame):
    return ANSI.sub("", frame)


def test_frames_fit_and_accumulate():
    for tick in (0, 1, 15, 1000):
        lines = plain(main.frame(tick)).splitlines()
        assert len(lines) == 18
        assert all(len(line) == 60 for line in lines)
        assert "cub" in lines[13]
    assert plain(main.frame(0)).splitlines()[11].count("❄") == 0
    assert plain(main.frame(15)).splitlines()[11].count("❄") == 1
    assert main.frame(0) != main.frame(1)


def test_once_exits_with_colored_picture():
    result = subprocess.run([sys.executable, str(Path(main.__file__)), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert "\x1b[" in result.stdout
    assert "sleep tight" in plain(result.stdout)
    assert len(plain(result.stdout).splitlines()) == 18
    assert result.stderr == ""
