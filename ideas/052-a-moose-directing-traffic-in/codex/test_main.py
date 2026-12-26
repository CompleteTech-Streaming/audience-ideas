import importlib.util
from pathlib import Path
import re
import subprocess
import sys

PATH = Path(__file__).with_name("main.py")
spec = importlib.util.spec_from_file_location("snow_crossing", PATH)
main = importlib.util.module_from_spec(spec)
spec.loader.exec_module(main)
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def plain(frame):
    return ANSI.sub("", frame)


def test_frames_fit_and_keep_scene_intact():
    for frame in range(80):
        picture = main.render(frame)
        lines = plain(picture).splitlines()
        assert len(lines) == 17
        assert all(len(line) <= 59 for line in lines)
        assert "[STOP]" in lines[8]
        assert "(o  o)" in lines[5]
        assert "|__o___o__|" in lines[12]
        assert "\x1b[" in picture


def test_animation_changes_but_is_repeatable():
    assert main.render(0) == main.render(0)
    assert main.render(0) != main.render(1)


def test_once_exits_with_colored_picture():
    result = subprocess.run([sys.executable, str(PATH), "--once"], capture_output=True, text=True, timeout=2, check=True)
    assert result.stdout.rstrip("\n") == main.render(0)
    assert result.stderr == ""
