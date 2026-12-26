from datetime import datetime
import importlib.util
from pathlib import Path
import re
import subprocess
import sys

PATH = Path(__file__).with_name("main.py")
spec = importlib.util.spec_from_file_location("clock", PATH)
clock = importlib.util.module_from_spec(spec)
spec.loader.exec_module(clock)


def test_countdown_rounds_up_and_rolls_over():
    assert clock.hours_until_christmas_eve(datetime(2026, 12, 23, 22, 59)) == 2
    assert clock.hours_until_christmas_eve(datetime(2026, 12, 23, 23)) == 1
    assert clock.hours_until_christmas_eve(datetime(2026, 12, 24)) == 365 * 24
    assert clock.hours_until_christmas_eve(datetime(2027, 12, 25)) == 365 * 24


def test_once_is_coloured_and_fits():
    result = subprocess.run([sys.executable, str(PATH), "--once"], capture_output=True, text=True, timeout=2, check=True)
    assert "\x1b[" in result.stdout
    lines = re.sub(r"\x1b\[[0-9;]*m", "", result.stdout).splitlines()
    assert len(lines) <= 18
    assert all(len(line) <= 60 for line in lines)
    assert "HOURS" in result.stdout
