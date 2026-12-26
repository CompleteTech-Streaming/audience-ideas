import importlib.util
from pathlib import Path
import re
import subprocess
import sys

PATH = Path(__file__).with_name("main.py")
spec = importlib.util.spec_from_file_location("otter_slide", PATH)
main = importlib.util.module_from_spec(spec)
spec.loader.exec_module(main)
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def test_frames_fit_and_move():
    pictures = [main.frame(step) for step in (0, 1, 29, 30, -1)]
    for picture in pictures:
        lines = ANSI.sub("", picture).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert "THE GREAT OTTER SLIDE" in lines[1]
        assert "(o" in lines[12]
    assert pictures[0] != pictures[1]
    assert pictures[0] == pictures[3]


def test_once_prints_coloured_picture_and_exits():
    result = subprocess.run(
        [sys.executable, str(PATH), "--once"],
        capture_output=True, text=True, timeout=2, check=True,
    )
    assert "\x1b[" in result.stdout
    assert "THE GREAT OTTER SLIDE" in result.stdout
    assert len(ANSI.sub("", result.stdout).splitlines()) == 18
    assert not result.stderr
