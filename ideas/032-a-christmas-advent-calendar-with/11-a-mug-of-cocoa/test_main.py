import importlib.util
import re
import subprocess
import sys
from pathlib import Path
from unittest import mock

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("cocoa", HERE / "main.py")
cocoa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cocoa)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_have_hearts():
    frames = [cocoa.picture(i) for i in range(3)]
    assert len(set(frames)) == 3
    for frame in frames:
        lines = ANSI.sub("", frame).splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert "♥" in "\n".join(lines[:5])
        assert "\x1b[" in frame


def test_once_prints_picture_and_exits():
    result = subprocess.run([sys.executable, str(HERE / "main.py"), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert result.stdout == cocoa.picture() + "\n"
    assert not result.stderr


def test_interrupt_restores_cursor(capsys):
    with mock.patch.object(cocoa.time, "sleep", side_effect=KeyboardInterrupt):
        cocoa.main([])
    output = capsys.readouterr().out
    assert "\033[?25l" in output
    assert output.endswith(cocoa.RESET + "\033[?25h\n")
