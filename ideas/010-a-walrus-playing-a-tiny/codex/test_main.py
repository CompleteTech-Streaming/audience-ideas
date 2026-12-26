import importlib.util
import re
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

PATH = Path(__file__).with_name("main.py")
spec = importlib.util.spec_from_file_location("recital", PATH)
recital = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recital)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_change():
    frames = [recital.picture(i) for i in range(3)]
    assert len(set(frames)) == 3
    for frame in frames:
        lines = ANSI.sub("", frame).splitlines()
        assert len(lines) <= 18
        assert max(map(len, lines)) <= 60
        assert "ICE FLOE RECITAL" in frame


def test_once_exits_with_colored_picture():
    result = subprocess.run([sys.executable, str(PATH), "--once"], capture_output=True, text=True, timeout=2, check=True)
    assert "\x1b[" in result.stdout
    assert "ICE FLOE RECITAL" in result.stdout
    assert len(ANSI.sub("", result.stdout).splitlines()) <= 18
    assert result.stderr == ""


def test_interrupt_restores_cursor(capsys):
    with patch.object(recital.time, "sleep", side_effect=KeyboardInterrupt):
        recital.main([])
    assert "\x1b[?25h" in capsys.readouterr().out
