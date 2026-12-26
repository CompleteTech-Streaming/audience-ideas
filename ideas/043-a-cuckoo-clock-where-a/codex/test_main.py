import importlib.util
from datetime import datetime
from pathlib import Path
import re
import subprocess
import sys

PATH = Path(__file__).with_name("main.py")
spec = importlib.util.spec_from_file_location("clock", PATH)
clock = importlib.util.module_from_spec(spec)
spec.loader.exec_module(clock)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_show_time_and_door():
    now = datetime(2026, 12, 25, 13, 5)
    for reindeer in (False, True):
        for sway in (False, True):
            frame = clock.picture(now, reindeer, sway)
            lines = ANSI.sub("", frame).splitlines()
            assert len(lines) <= 18
            assert all(len(line) <= 60 for line in lines)
            assert "13:05" in frame
            assert ("(o o)" in frame) == reindeer
    assert clock.picture(now, sway=True) != clock.picture(now, sway=False)


def test_once_exits_with_coloured_picture():
    result = subprocess.run([sys.executable, str(PATH), "--once"], capture_output=True, text=True, timeout=2, check=True)
    assert "\x1b[" in result.stdout
    assert "(o o)" in result.stdout
    assert len(ANSI.sub("", result.stdout).splitlines()) <= 18
