import importlib.util
from pathlib import Path
import re
import subprocess
import sys

import pytest

PATH = Path(__file__).with_name("main.py")
spec = importlib.util.spec_from_file_location("winter_scene", PATH)
scene = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scene)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_glint_changes():
    frames = [scene.picture(i) for i in range(4)]
    assert len(set(frames)) > 1
    for frame in frames:
        rows = ANSI.sub("", frame).splitlines()
        assert len(rows) <= 18
        assert max(map(len, rows)) <= 60
        assert "frozen pool" in frame
        assert "\x1b[38;5;" in frame


def test_once_prints_picture_and_exits():
    result = subprocess.run([sys.executable, str(PATH), "--once"], capture_output=True, text=True, timeout=2, check=True)
    assert result.stdout == scene.picture() + "\n"
    assert not result.stderr


def test_interrupt_restores_cursor(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", [str(PATH)])
    def interrupt(_):
        raise KeyboardInterrupt
    monkeypatch.setattr(scene.time, "sleep", interrupt)
    scene.main()
    output = capsys.readouterr().out
    assert "\033[?25l" in output
    assert output.endswith("\033[0m\033[?25h\n")
