import importlib.util
from pathlib import Path
import re
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("parade", HERE / "main.py")
parade = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parade)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_animate():
    frames = [parade.frame(i) for i in range(2)]
    assert frames[0] != frames[1]
    for picture in frames:
        lines = ANSI.sub("", picture).splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert "TOY PARADE" in picture
        assert "\x1b[" in picture


def test_once_exits_with_colored_picture():
    result = subprocess.run([sys.executable, str(HERE / "main.py"), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert result.stdout.rstrip("\n") == parade.frame()
    assert result.stderr == ""


def test_interrupt_restores_cursor(capsys):
    with patch.object(parade.time, "sleep", side_effect=KeyboardInterrupt):
        parade.main([])
    assert capsys.readouterr().out.endswith("\x1b[0m\x1b[?25h\n")
