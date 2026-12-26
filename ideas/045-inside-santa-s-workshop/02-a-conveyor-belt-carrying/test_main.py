import importlib.util
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("workshop", HERE / "main.py")
workshop = importlib.util.module_from_spec(spec)
spec.loader.exec_module(workshop)
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def plain(text):
    return ANSI.sub("", text)


def test_frames_fit_and_move():
    for tick in range(40):
        lines = plain(workshop.frame(tick)).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert "Teddy bear express" in lines[4]
        assert "╭" in lines[11]
    assert workshop.frame(0) != workshop.frame(1)
    assert workshop.frame(0) == workshop.frame(114)  # bears and belt repeat


def test_once_is_colored_finished_picture():
    result = subprocess.run([sys.executable, str(HERE / "main.py"), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert "\x1b[" in result.stdout
    assert "\x1b[?25" not in result.stdout
    lines = plain(result.stdout).splitlines()
    assert len(lines) == 18
    assert all(len(line) <= 60 for line in lines)
    assert lines[8].count("ʕ •ᴥ• ʔ") == 3
    assert not result.stderr
