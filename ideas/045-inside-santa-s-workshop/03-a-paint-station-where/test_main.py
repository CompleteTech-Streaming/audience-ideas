import importlib.util
from pathlib import Path
import re
import subprocess
import sys

PATH = Path(__file__).with_name("main.py")
spec = importlib.util.spec_from_file_location("paint_station", PATH)
station = importlib.util.module_from_spec(spec)
spec.loader.exec_module(station)
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def test_frames_fit_and_cycle_colours():
    for step in range(16):
        picture = station.frame(step)
        lines = ANSI.sub("", picture).splitlines()
        assert len(lines) <= 18
        assert max(map(len, lines)) <= 60
        name, code = station.COLORS[step // 4]
        assert name in picture
        assert f"\x1b[{code}m" in picture
    assert station.frame(0) == station.frame(16)


def test_once_prints_picture_and_exits():
    result = subprocess.run([sys.executable, str(PATH), "--once"], capture_output=True, text=True, timeout=2, check=True)
    assert result.stdout == station.frame() + "\n"
    assert not result.stderr
