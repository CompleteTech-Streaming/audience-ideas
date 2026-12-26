import importlib.util
from pathlib import Path
import re
import subprocess
import sys

PATH = Path(__file__).with_name("main.py")
spec = importlib.util.spec_from_file_location("candle", PATH)
candle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(candle)
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def plain(picture):
    return ANSI.sub("", picture)


def test_every_frame_fits_and_cycle_restarts():
    for step in range(48):
        rows = plain(candle.frame(step)).splitlines()
        assert len(rows) <= 18
        assert all(len(row) <= 60 for row in rows)
    assert candle.frame(48) == candle.frame(0)


def test_burns_down_and_relights():
    assert plain(candle.frame(0)).count("│") > plain(candle.frame(44)).count("│")
    assert "( )" in plain(candle.frame(0))
    assert "( )" not in plain(candle.frame(45))
    assert "( )" in plain(candle.frame(48))


def test_once_prints_colored_picture_and_exits():
    result = subprocess.run([sys.executable, str(PATH), "--once"], capture_output=True, text=True, timeout=2, check=True)
    assert "\x1b[" in result.stdout
    assert "A LITTLE LIGHT" in result.stdout
    assert len(plain(result.stdout).splitlines()) <= 18
    assert result.stderr == ""
