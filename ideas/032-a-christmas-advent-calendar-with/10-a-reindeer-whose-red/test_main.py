import contextlib
import importlib.util
import io
import re
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

PATH = Path(__file__).with_name("main.py")
spec = importlib.util.spec_from_file_location("reindeer", PATH)
scene = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scene)
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def test_frames_fit_and_blink():
    bright, dim = scene.frame(0), scene.frame(1)
    for picture in (bright, dim):
        lines = ANSI.sub("", picture).splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert "●" in picture
    assert "\x1b[1;91m●" in bright
    assert "\x1b[31m●" in dim
    assert bright != dim


def test_once_is_colored_and_exits():
    result = subprocess.run([sys.executable, str(PATH), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert "\x1b[" in result.stdout
    assert "●" in result.stdout
    assert len(ANSI.sub("", result.stdout).splitlines()) <= 18
    assert result.stderr == ""


def test_interrupt_restores_cursor():
    output = io.StringIO()
    with patch.object(sys, "argv", [str(PATH)]), \
         patch.object(scene.time, "sleep", side_effect=KeyboardInterrupt), \
         contextlib.redirect_stdout(output):
        scene.main()
    assert scene.HIDE in output.getvalue()
    assert output.getvalue().endswith(scene.RESET + scene.SHOW + "\n")
