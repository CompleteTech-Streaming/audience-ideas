import importlib.util
from pathlib import Path
import re
import subprocess
import sys

PATH = Path(__file__).with_name("main.py")
spec = importlib.util.spec_from_file_location("curling", PATH)
curling = importlib.util.module_from_spec(spec)
spec.loader.exec_module(curling)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_clamp():
    for x in (-100, 25, 44, 100):
        frame = curling.picture(x)
        lines = ANSI.sub("", frame).splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert "(____)" in frame
    assert curling.picture(-100) == curling.picture(2)
    assert curling.picture(100) == curling.picture(49)
    assert curling.picture(25) != curling.picture(44)


def test_once_is_coloured_and_finishes():
    result = subprocess.run([sys.executable, str(PATH), "--once"], capture_output=True, text=True, timeout=2, check=True)
    assert result.stdout == curling.picture() + "\n"
    assert "\x1b[" in result.stdout
    assert not result.stderr
