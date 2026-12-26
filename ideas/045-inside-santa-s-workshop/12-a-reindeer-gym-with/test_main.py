import importlib.util
from pathlib import Path
import re
import subprocess
import sys

PATH = Path(__file__).with_name("main.py")
spec = importlib.util.spec_from_file_location("gym", PATH)
gym = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gym)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_animate():
    frames = [gym.frame(i) for i in range(2)]
    assert frames[0] != frames[1]
    for frame in frames:
        lines = ANSI.sub("", frame).splitlines()
        assert len(lines) <= 18
        assert max(map(len, lines)) <= 60
        assert "REINDEER FITNESS CLUB" in lines[0]
        assert "\x1b[" in frame


def test_once_exits_with_one_picture():
    result = subprocess.run([sys.executable, str(PATH), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert result.stdout.rstrip("\n") == gym.frame(0)
    assert not result.stderr


def test_interrupt_restores_cursor(monkeypatch, capsys):
    def interrupt(_):
        raise KeyboardInterrupt
    monkeypatch.setattr(gym.time, "sleep", interrupt)
    gym.main([])
    assert "\x1b[?25h" in capsys.readouterr().out
