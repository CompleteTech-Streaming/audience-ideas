import importlib.util
from pathlib import Path
import re
import subprocess
import sys
from unittest.mock import patch

PATH = Path(__file__).with_name("main.py")
spec = importlib.util.spec_from_file_location("mice_scene", PATH)
scene = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scene)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_animate():
    frames = [scene.frame(i) for i in range(8)]
    assert frames[0] != frames[1]
    assert frames[0] == frames[4]
    for frame in frames:
        lines = ANSI.sub("", frame).splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert frame.count("(•ᴥ•)") == 4


def test_once_exits_with_a_coloured_picture():
    result = subprocess.run([sys.executable, str(PATH), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert "\x1b[" in result.stdout
    assert "TEAM MOUSE" in result.stdout
    assert len(ANSI.sub("", result.stdout).splitlines()) <= 18
    assert result.stderr == ""


def test_interrupt_restores_cursor(capsys):
    with patch.object(sys, "argv", [str(PATH)]), patch.object(scene.time, "sleep", side_effect=KeyboardInterrupt):
        scene.main()
    output = capsys.readouterr().out
    assert "\033[?25l" in output
    assert output.endswith("\033[0m\033[?25h\n")
