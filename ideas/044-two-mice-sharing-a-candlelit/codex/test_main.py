import importlib.util
from pathlib import Path
import re
import subprocess
import sys

PATH = Path(__file__).with_name("main.py")
spec = importlib.util.spec_from_file_location("dinner", PATH)
dinner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dinner)
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def test_frames_fit_and_flicker():
    frames = [dinner.picture(i) for i in range(6)]
    assert len(set(frames)) > 1
    for frame in frames:
        lines = ANSI.sub("", frame).splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert "┌─┐" in frame
        assert "\x1b[" in frame


def test_once_exits_with_a_colored_picture():
    result = subprocess.run([sys.executable, str(PATH), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert result.stdout == dinner.picture() + "\n"
    assert not result.stderr
