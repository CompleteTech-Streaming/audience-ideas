import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def plain(scene):
    return ANSI.sub("", scene)


def test_frames_fit_and_preserve_all_baubles():
    for frame in range(len(main.BAUBLES) * main.FRAMES_PER_DROP + 12):
        rows = plain(main.picture(frame)).splitlines()
        assert len(rows) == 18
        assert all(len(row) <= 60 for row in rows)
        assert sum(row.count("●") for row in rows) == len(main.BAUBLES)


def test_each_bauble_eventually_reaches_the_floor():
    rows = plain(main.picture(len(main.BAUBLES) * main.FRAMES_PER_DROP)).splitlines()
    assert rows[15].count("●") == len(main.BAUBLES)
    assert "●" not in "\n".join(rows[:15])


def test_once_command():
    result = subprocess.run([sys.executable, str(Path(main.__file__)), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert "\x1b[" in result.stdout
    assert "THE GREAT BAUBLE HEIST" in result.stdout
    assert len(plain(result.stdout).splitlines()) == 18
    assert not result.stderr
