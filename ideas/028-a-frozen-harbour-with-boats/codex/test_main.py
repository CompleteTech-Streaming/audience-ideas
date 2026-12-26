import importlib.util
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("harbour", HERE / "main.py")
harbour = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harbour)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def plain(picture):
    return ANSI.sub("", picture)


def test_frames_fit_and_keep_the_same_scene():
    frames = [harbour.render(i) for i in range(4)]
    assert frames[0] != frames[1]
    assert all(plain(frame) == plain(frames[0]) for frame in frames)
    lines = plain(frames[0]).splitlines()
    assert len(lines) <= 18
    assert all(len(line) <= 60 for line in lines)
    assert sum(line.count("o") for line in lines) >= 20


def test_once_prints_colour_and_exits():
    result = subprocess.run(
        [sys.executable, str(HERE / "main.py"), "--once"],
        capture_output=True, text=True, timeout=2, check=True,
    )
    assert "\x1b[" in result.stdout
    assert plain(result.stdout).rstrip("\n") == plain(harbour.render())
    assert result.stderr == ""
