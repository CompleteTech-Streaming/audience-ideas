import importlib.util
import pathlib
import re
import subprocess
import sys
from unittest import mock

PATH = pathlib.Path(__file__).with_name("main.py")
spec = importlib.util.spec_from_file_location("cocoa_stall", PATH)
scene = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scene)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_move():
    frames = [scene.picture(i) for i in range(4)]
    assert len(set(frames)) == 4
    for frame in frames:
        lines = ANSI.sub("", frame).splitlines()
        assert len(lines) <= 18
        assert max(map(len, lines)) <= 60
        assert "H O T   C O C O A" in frame


def test_once_exits_with_coloured_picture():
    result = subprocess.run([sys.executable, str(PATH), "--once"], capture_output=True, text=True, timeout=2, check=True)
    assert "\x1b[38;5;" in result.stdout
    assert len(ANSI.sub("", result.stdout).splitlines()) <= 18
    assert not result.stderr


def test_interrupt_restores_cursor(capsys):
    with mock.patch.object(scene.time, "sleep", side_effect=KeyboardInterrupt):
        scene.main([])
    output = capsys.readouterr().out
    assert "\x1b[?25l" in output
    assert "\x1b[?25h" in output
